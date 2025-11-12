"""
Document processing models
"""
from django.db import models
from core.models import TimeStampedModel
import os


class KnowledgeBase(TimeStampedModel):
    """Represents a department or knowledge base"""
    
    name = models.CharField(
        max_length=100, 
        unique=True, 
        help_text="Internal name (e.g., Cardiology)"
    )
    display_name = models.CharField(
        max_length=200, 
        help_text="User-friendly display name"
    )
    code = models.CharField(
        max_length=20, 
        unique=True, 
        help_text="Short code (e.g., CARDIO)"
    )
    description = models.TextField(
        blank=True, 
        help_text="Description of what this KB contains"
    )
    
    # Visual settings for UI
    icon = models.CharField(
        max_length=100, 
        blank=True, 
        help_text="Icon emoji or name"
    )
    color = models.CharField(
        max_length=7, 
        default="#4A90E2", 
        help_text="Hex color code for UI"
    )
 
    # source = models.CharField(max_length=255, blank=True, null=True)  # new
    
    # Status
    is_active = models.BooleanField(
        default=True, 
        help_text="Is this KB currently active?"
    )
    # SOURCE_CHOICES = [
    #     ('upload', 'Uploaded'),
    #     ('api', 'API import'),
    #     ('generated', 'Generated'),
    # ]
    # source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='upload')
    # Statistics (auto-updated)
    total_documents = models.IntegerField(default=0)
    total_chunks = models.IntegerField(default=0)
    total_images = models.IntegerField(default=0)
    last_updated_at = models.DateTimeField(null=True, blank=True)
    @classmethod
    def get_by_code(cls, code):
        """
        Get KB by code (e.g., 'CARDIO')
        
        Args:
            code: KB code (case-insensitive)
            
        Returns:
            KnowledgeBase instance or None
        """
        try:
            return cls.objects.get(code=code.upper(), is_active=True)
        except cls.DoesNotExist:
            return None
    
    @classmethod
    def get_code_from_folder(cls, folder_name):
        """
        Get KB code from folder name using settings mapping
        
        Args:
            folder_name: Folder name (e.g., 'cardiology')
            
        Returns:
            KB code (e.g., 'CARDIO') or None
        """
        from django.conf import settings
        return settings.DEPARTMENT_FOLDER_MAPPING.get(folder_name.lower())
    
    # Configuration (flexible JSON settings)
    config = models.JSONField(default=dict, blank=True)
    
    class Meta:
        verbose_name = "Knowledge Base"
        verbose_name_plural = "Knowledge Bases"
        ordering = ['display_name']
    
    def __str__(self):
        return self.display_name


class Document(TimeStampedModel):
    """Uploaded document for processing"""
    
    STATUS_CHOICES = [
        ('uploading', 'Uploading'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    # Which KB this belongs to
    knowledge_base = models.ForeignKey(
        KnowledgeBase,
        on_delete=models.CASCADE,
        related_name='documents',
        help_text="Department/KB this document belongs to"
    )
    
    # File information
    filename = models.CharField(max_length=255)
    file = models.FileField(upload_to='documents/%Y/%m/%d/')
    file_type = models.CharField(
        max_length=10, 
        help_text="File extension: pdf, docx, or pptx"
    )
    file_size = models.BigIntegerField(help_text="Size in bytes")
    
    # Processing status
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='uploading'
    )

    source = models.CharField(
        max_length=20,
        choices=[
            ('upload', 'Upload'),
            ('data_folder', 'Data Folder'),
        ],
        default='upload',
        help_text="Where this document came from"
    )

    
    # Processing results
    total_pages = models.IntegerField(null=True, blank=True)
    total_chunks = models.IntegerField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    # Error information
    error_message = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "Document"
        verbose_name_plural = "Documents"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['knowledge_base', 'status']),
            models.Index(fields=['status']),
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        return f"{self.filename} ({self.knowledge_base.code})"
    
    @property
    def file_extension(self):
        """Get clean file extension"""
        return os.path.splitext(self.filename)[1].lower().replace('.', '')


class ExtractedImage(TimeStampedModel):
    """Images extracted from documents"""
    
    # Relationships
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='images'
    )
    knowledge_base = models.ForeignKey(
        KnowledgeBase,
        on_delete=models.CASCADE,
        related_name='images',
        help_text="Denormalized for faster filtering"
    )
    
    # Image file
    image = models.ImageField(upload_to='images/%Y/%m/%d/')
    
    # Position metadata
    page_number = models.IntegerField()
    position = models.CharField(
        max_length=50, 
        blank=True, 
        help_text="Position on page (top, middle, bottom)"
    )
    
    # AI-generated descriptions (from Gemini Vision)
    description = models.TextField(
        help_text="Detailed AI-generated description"
    )
    alt_text = models.CharField(
        max_length=200, 
        help_text="Short description for accessibility"
    )
    
    class Meta:
        verbose_name = "Extracted Image"
        verbose_name_plural = "Extracted Images"
        ordering = ['document', 'page_number']
        indexes = [
            models.Index(fields=['document']),
            models.Index(fields=['knowledge_base']),
        ]
    
    def __str__(self):
        return f"Image from {self.document.filename} (Page {self.page_number})"


class ProcessingLog(TimeStampedModel):
    """Processing stage logs for debugging and monitoring"""
    
    STAGE_CHOICES = [
        ('parsing', 'Parsing Document'),
        ('classification', 'Element Classification'),
        ('link_extraction', 'Link Extraction'),
        ('image_processing', 'Image Processing'),      # NEW
        ('table_processing', 'Table Processing'),      # NEW
        ('chunking', 'Creating Chunks'),
        ('embedding', 'Generating Embeddings'),
        ('storing', 'Storing in Qdrant'),
        ('summary', 'Summary'),                        # NEW
    ]
    
    STATUS_CHOICES = [
        ('started', 'Started'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    # Relationships
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    knowledge_base = models.ForeignKey(
        KnowledgeBase,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    
    # Log details
    stage = models.CharField(max_length=30, choices=STAGE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    message = models.TextField(blank=True)
    
    # Performance tracking
    duration_seconds = models.FloatField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Processing Log"
        verbose_name_plural = "Processing Logs"
        ordering = ['document', 'created_at']
        indexes = [
            models.Index(fields=['document', 'stage']),
        ]
    
    def __str__(self):
        return f"{self.document.filename} - {self.stage} - {self.status}"