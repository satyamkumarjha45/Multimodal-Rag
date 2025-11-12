"""
Query models for tracking user queries and responses
"""
from django.db import models
import uuid


class QueryHistory(models.Model):
    """
    Track all user queries and responses
    
    This model stores:
    - User questions
    - Generated answers
    - Retrieved chunks count
    - Multimodal content counts
    - Source documents
    - Performance metrics
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Query details
    question = models.TextField(
        help_text="User's question"
    )
    
    knowledge_base = models.ForeignKey(
        'documents.KnowledgeBase',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='queries',
        help_text="Knowledge base searched (null = search all)"
    )
    
    # Response
    answer = models.TextField(
        help_text="Generated answer from Gemini"
    )
    
    # Retrieval metadata
    chunks_retrieved = models.IntegerField(
        default=0,
        help_text="Number of chunks retrieved from Qdrant"
    )
    
    top_score = models.FloatField(
        default=0.0,
        help_text="Highest similarity score (0-1)"
    )
    
    # Sources (JSON field)
    source_documents = models.JSONField(
        default=list,
        help_text="List of source documents with scores and pages"
    )
    
    # Multimodal content counts
    images_count = models.IntegerField(
        default=0,
        help_text="Number of images in response"
    )
    
    links_count = models.IntegerField(
        default=0,
        help_text="Number of links in response"
    )
    
    tables_count = models.IntegerField(
        default=0,
        help_text="Number of tables in response"
    )
    
    # Performance metrics
    response_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Total response time in milliseconds"
    )
    
    embedding_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Time to generate query embedding"
    )
    
    retrieval_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Time to search Qdrant"
    )
    
    generation_time_ms = models.IntegerField(
        null=True,
        blank=True,
        help_text="Time to generate answer with Gemini"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When query was made"
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Query History'
        verbose_name_plural = 'Query Histories'
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['knowledge_base', '-created_at']),
        ]
    
    def __str__(self):
        kb = f" ({self.knowledge_base.code})" if self.knowledge_base else ""
        return f"{self.question[:50]}...{kb} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def has_multimodal_content(self):
        """Check if response has any multimodal content"""
        return self.images_count > 0 or self.links_count > 0 or self.tables_count > 0