"""
Admin interface for query history
"""
from django.contrib import admin
from .models import QueryHistory


@admin.register(QueryHistory)
class QueryHistoryAdmin(admin.ModelAdmin):
    """Admin interface for query history"""
    
    list_display = [
        'question_preview',
        'knowledge_base',
        'chunks_retrieved',
        'top_score',
        'multimodal_badges',
        'response_time_ms',
        'created_at'
    ]
    
    list_filter = [
        'knowledge_base',
        'created_at',
        'chunks_retrieved'
    ]
    
    search_fields = [
        'question',
        'answer'
    ]
    
    readonly_fields = [
        'id',
        'created_at',
        'response_time_ms',
        'embedding_time_ms',
        'retrieval_time_ms',
        'generation_time_ms'
    ]
    
    fieldsets = [
        ('Query', {
            'fields': ['id', 'question', 'knowledge_base', 'created_at']
        }),
        ('Response', {
            'fields': ['answer']
        }),
        ('Retrieval Metrics', {
            'fields': [
                'chunks_retrieved',
                'top_score',
                'source_documents'
            ]
        }),
        ('Multimodal Content', {
            'fields': [
                'images_count',
                'links_count',
                'tables_count'
            ]
        }),
        ('Performance', {
            'fields': [
                'response_time_ms',
                'embedding_time_ms',
                'retrieval_time_ms',
                'generation_time_ms'
            ]
        })
    ]
    
    def question_preview(self, obj):
        """Show first 50 chars of question"""
        return obj.question[:50] + ('...' if len(obj.question) > 50 else '')
    question_preview.short_description = 'Question'
    
    def multimodal_badges(self, obj):
        """Show multimodal content badges"""
        badges = []
        if obj.images_count > 0:
            badges.append(f"📸 {obj.images_count}")
        if obj.links_count > 0:
            badges.append(f"🔗 {obj.links_count}")
        if obj.tables_count > 0:
            badges.append(f"📊 {obj.tables_count}")
        return ' '.join(badges) if badges else '—'
    multimodal_badges.short_description = 'Content'