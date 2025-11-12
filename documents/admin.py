"""
Admin interface configuration
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import KnowledgeBase, Document, ExtractedImage, ProcessingLog


@admin.register(KnowledgeBase)
class KnowledgeBaseAdmin(admin.ModelAdmin):
    list_display = [
        'display_name', 
        'code', 
        'colored_badge', 
        'total_documents', 
        'total_chunks', 
        'is_active', 
        'last_updated_at'
    ]
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'display_name', 'code', 'description']
    readonly_fields = [
        'id', 'created_at', 'updated_at', 
        'total_documents', 'total_chunks', 'total_images'
    ]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'display_name', 'code', 'description')
        }),
        ('Visual Settings', {
            'fields': ('icon', 'color')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Statistics', {
            'fields': ('total_documents', 'total_chunks', 'total_images', 'last_updated_at'),
            'classes': ('collapse',)
        }),
        ('System Info', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def colored_badge(self, obj):
        """Display colored badge in list"""
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            obj.color,
            obj.code
        )
    colored_badge.short_description = 'Badge'


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = [
        'filename', 
        'kb_badge', 
        'file_type', 
        'status_badge', 
        'total_chunks', 
        'created_at'
    ]
    list_filter = ['status', 'file_type', 'knowledge_base', 'created_at']
    search_fields = ['filename', 'knowledge_base__name']
    readonly_fields = [
        'id', 'created_at', 'updated_at', 
        'processed_at', 'file_size'
    ]
    
    fieldsets = (
        ('Knowledge Base', {
            'fields': ('knowledge_base',)
        }),
        ('File Information', {
            'fields': ('filename', 'file', 'file_type', 'file_size')
        }),
        ('Processing', {
            'fields': ('status', 'total_pages', 'total_chunks', 'error_message')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'processed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def kb_badge(self, obj):
        """Display KB with color"""
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 3px; font-size: 11px;">{}</span>',
            obj.knowledge_base.color,
            obj.knowledge_base.code
        )
    kb_badge.short_description = 'KB'
    
    def status_badge(self, obj):
        """Display status with appropriate color"""
        colors = {
            'uploading': '#FFA500',
            'processing': '#2196F3',
            'completed': '#4CAF50',
            'failed': '#F44336',
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 3px; font-size: 11px;">{}</span>',
            colors.get(obj.status, '#999'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'


@admin.register(ExtractedImage)
class ExtractedImageAdmin(admin.ModelAdmin):
    list_display = [
        'image_thumbnail', 
        'document', 
        'kb_badge', 
        'page_number', 
        'alt_text'
    ]
    list_filter = ['knowledge_base', 'document']
    search_fields = ['document__filename', 'description', 'alt_text']
    readonly_fields = ['id', 'created_at', 'image_preview']
    
    fieldsets = (
        ('Relationships', {
            'fields': ('document', 'knowledge_base')
        }),
        ('Image', {
            'fields': ('image', 'image_preview', 'page_number', 'position')
        }),
        ('AI Descriptions', {
            'fields': ('description', 'alt_text')
        }),
    )
    
    def image_thumbnail(self, obj):
        """Small thumbnail for list view"""
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 50px; height: 50px; '
                'object-fit: cover; border-radius: 3px;" />',
                obj.image.url
            )
        return "No image"
    image_thumbnail.short_description = 'Image'
    
    def image_preview(self, obj):
        """Larger preview for detail view"""
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 400px; max-height: 400px;" />',
                obj.image.url
            )
        return "No image"
    image_preview.short_description = 'Preview'
    
    def kb_badge(self, obj):
        """Display KB badge"""
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 3px; font-size: 11px;">{}</span>',
            obj.knowledge_base.color,
            obj.knowledge_base.code
        )
    kb_badge.short_description = 'KB'


@admin.register(ProcessingLog)
class ProcessingLogAdmin(admin.ModelAdmin):
    list_display = [
        'document', 
        'stage', 
        'status', 
        'duration_seconds', 
        'created_at'
    ]
    list_filter = ['stage', 'status', 'created_at']
    search_fields = ['document__filename', 'message']
    readonly_fields = ['id', 'created_at']
    
    def has_add_permission(self, request):
        """Prevent manual creation of logs"""
        return False