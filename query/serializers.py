"""
Serializers for query API
"""
from rest_framework import serializers
from documents.models import KnowledgeBase
from .models import QueryHistory


# ============================================================================
# REQUEST SERIALIZERS
# ============================================================================

class QueryRequestSerializer(serializers.Serializer):
    """
    Validate incoming query requests
    
    Example:
    {
        "question": "What is agentic AI?",
        "knowledge_base_id": "uuid-optional",
        "top_k": 5
    }
    """
    
    question = serializers.CharField(
        required=True,
        min_length=3,
        max_length=1000,
        help_text="User's question (3-1000 characters)",
        error_messages={
            'required': 'Question is required',
            'min_length': 'Question must be at least 3 characters',
            'max_length': 'Question cannot exceed 1000 characters'
        }
    )
    
    knowledge_base_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text="Optional: Filter search to specific knowledge base"
    )
    
    top_k = serializers.IntegerField(
        default=5,
        min_value=1,
        max_value=20,
        help_text="Number of chunks to retrieve (1-20)"
    )
    
    include_sources = serializers.BooleanField(
        default=True,
        help_text="Include source citations in response"
    )
    auto_classify = serializers.BooleanField(default=True)  # NEW
    
    def validate_knowledge_base_id(self, value):
        """Validate that KB exists if provided"""
        if value:
            if not KnowledgeBase.objects.filter(id=value, is_active=True).exists():
                raise serializers.ValidationError(
                    f"Knowledge base {value} not found or inactive"
                )
        return value
    
    def validate_top_k(self, value):
        """Validate top_k is reasonable"""
        if value > 20:
            raise serializers.ValidationError(
                "top_k cannot exceed 20 for performance reasons"
            )
        return value


# ============================================================================
# RESPONSE SERIALIZERS
# ============================================================================

class ImageSerializer(serializers.Serializer):
    """
    Image in response
    
    Example:
    {
        "url": "/media/images/...",
        "description": "Diagram showing...",
        "alt_text": "Short description",
        "page_number": 5
    }
    """
    url = serializers.CharField()
    description = serializers.CharField()
    alt_text = serializers.CharField()
    page_number = serializers.IntegerField()


class LinkSerializer(serializers.Serializer):
    """
    Link in response
    
    Example:
    {
        "url": "https://...",
        "anchor_text": "click here",
        "context": "For more info, click here"
    }
    """
    url = serializers.CharField()
    anchor_text = serializers.CharField()
    context = serializers.CharField()


class TableSerializer(serializers.Serializer):
    """
    Table in response
    
    Example:
    {
        "summary": "Medication schedule",
        "markdown": "| Med | Dose |...",
        "row_count": 5,
        "column_count": 3
    }
    """
    summary = serializers.CharField()
    markdown = serializers.CharField()
    row_count = serializers.IntegerField(required=False, allow_null=True)
    column_count = serializers.IntegerField(required=False, allow_null=True)


class SourceSerializer(serializers.Serializer):
    """
    Source document citation
    
    Example:
    {
        "document_name": "Guide.pdf",
        "page_number": 5,
        "chunk_index": 12,
        "relevance_score": 0.87,
        "knowledge_base": "Cardiology"
    }
    """
    document_name = serializers.CharField()
    page_number = serializers.IntegerField()
    chunk_index = serializers.IntegerField()
    relevance_score = serializers.FloatField()
    knowledge_base = serializers.CharField()


class QueryResponseSerializer(serializers.Serializer):
    """
    Complete query response
    
    This is what the API returns to the user
    """
    
    # Core response
    query_id = serializers.UUIDField(
        help_text="Unique ID for this query (for tracking)"
    )
    
    question = serializers.CharField(
        help_text="The question that was asked"
    )
    
    answer = serializers.CharField(
        help_text="Generated answer from Gemini"
    )
    
    # Multimodal content
    images = ImageSerializer(
        many=True,
        help_text="Images relevant to the answer"
    )
    
    links = LinkSerializer(
        many=True,
        help_text="Links relevant to the answer"
    )
    
    tables = TableSerializer(
        many=True,
        help_text="Tables relevant to the answer"
    )
    
    # Source citations
    sources = SourceSerializer(
        many=True,
        help_text="Source documents used to generate answer"
    )
    
    # Metadata
    chunks_retrieved = serializers.IntegerField(
        help_text="Number of chunks retrieved from database"
    )
    
    response_time_ms = serializers.IntegerField(
        help_text="Total response time in milliseconds"
    )
    
    knowledge_base_searched = serializers.CharField(
        allow_null=True,
        help_text="Name of KB searched (null if all KBs)"
    )


# ============================================================================
# HISTORY SERIALIZERS
# ============================================================================

class QueryHistorySerializer(serializers.ModelSerializer):
    """
    Serialize query history for listing
    """
    
    knowledge_base_name = serializers.CharField(
        source='knowledge_base.display_name',
        read_only=True
    )
    
    question_preview = serializers.SerializerMethodField()
    answer_preview = serializers.SerializerMethodField()
    
    class Meta:
        model = QueryHistory
        fields = [
            'id',
            'question',
            'question_preview',
            'answer',
            'answer_preview',
            'knowledge_base_name',
            'chunks_retrieved',
            'top_score',
            'images_count',
            'links_count',
            'tables_count',
            'response_time_ms',
            'created_at'
        ]
    
    def get_question_preview(self, obj):
        """First 100 chars of question"""
        return obj.question[:100] + ('...' if len(obj.question) > 100 else '')
    
    def get_answer_preview(self, obj):
        """First 200 chars of answer"""
        return obj.answer[:200] + ('...' if len(obj.answer) > 200 else '')


class QueryHistoryDetailSerializer(serializers.ModelSerializer):
    """
    Full query history with all details
    """
    
    knowledge_base_name = serializers.CharField(
        source='knowledge_base.display_name',
        read_only=True
    )
    
    class Meta:
        model = QueryHistory
        fields = '__all__'