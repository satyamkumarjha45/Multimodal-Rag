"""
Serializers for documents app
"""
from rest_framework import serializers
from .models import KnowledgeBase, Document, ExtractedImage


class KnowledgeBaseSerializer(serializers.ModelSerializer):
    """Serializer for Knowledge Base (for dropdown selection)"""

    class Meta:
        model = KnowledgeBase
        fields = [
            "id",
            "name",
            "display_name",
            "code",
            "description",
            "icon",
            "color",
            "is_active",
            "total_documents",
            "total_chunks",
        ]
        read_only_fields = ["total_documents", "total_chunks"]


class DocumentUploadSerializer(serializers.ModelSerializer):
    """Serializer for document upload"""

    kb_id = serializers.UUIDField(write_only=True, help_text="Knowledge Base ID")
    kb_name = serializers.CharField(
        source="knowledge_base.display_name", read_only=True
    )
    kb_code = serializers.CharField(source="knowledge_base.code", read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "filename",
            "file",
            "file_type",
            "file_size",
            "kb_id",
            "kb_name",
            "kb_code",
            "status",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "filename",
            "file_type",
            "file_size",
            "kb_name",
            "kb_code",
            "status",
            "created_at",
        ]

    def validate_kb_id(self, value):
        """Validate KB exists and is active"""
        try:
            KnowledgeBase.objects.get(id=value, is_active=True)
            return value
        except KnowledgeBase.DoesNotExist:
            raise serializers.ValidationError("Invalid or inactive Knowledge Base")

    def validate_file(self, value):
        """Validate file type and size"""
        from django.conf import settings
        import os

        ext = os.path.splitext(value.name)[1].lower()
        if ext not in settings.SUPPORTED_FILE_EXTENSIONS:
            raise serializers.ValidationError(
                f"Unsupported file type. Allowed: {', '.join(settings.SUPPORTED_FILE_EXTENSIONS)}"
            )

        if value.size > settings.FILE_UPLOAD_MAX_MEMORY_SIZE:
            max_mb = settings.FILE_UPLOAD_MAX_MEMORY_SIZE / (1024 * 1024)
            raise serializers.ValidationError(
                f"File too large. Maximum size: {max_mb}MB"
            )

        return value

    def create(self, validated_data):
        """Create document with extracted metadata"""
        import os

        kb_id = validated_data.pop("kb_id")
        kb = KnowledgeBase.objects.get(id=kb_id)
        file = validated_data["file"]

        document = Document.objects.create(
            knowledge_base=kb,
            filename=file.name,
            file=file,
            file_type=os.path.splitext(file.name)[1].lower().replace(".", ""),
            file_size=file.size,
            status="uploading",
        )
        return document


class DocumentListSerializer(serializers.ModelSerializer):
    """Serializer for document list view"""

    kb_name = serializers.CharField(source="knowledge_base.display_name")
    kb_code = serializers.CharField(source="knowledge_base.code")
    kb_color = serializers.CharField(source="knowledge_base.color")

    class Meta:
        model = Document
        fields = [
            "id",
            "filename",
            "file_type",
            "file_size",
            "kb_name",
            "kb_code",
            "kb_color",
            "status",
            "total_pages",
            "total_chunks",
            "created_at",
            "processed_at",
        ]


class DocumentDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for single document"""

    knowledge_base = KnowledgeBaseSerializer(read_only=True)
    images = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "filename",
            "file",
            "file_type",
            "file_size",
            "knowledge_base",
            "status",
            "total_pages",
            "total_chunks",
            "created_at",
            "updated_at",
            "processed_at",
            "error_message",
            "images",
        ]

    def get_images(self, obj):
        """Get images for this document"""
        images = ExtractedImage.objects.filter(document=obj)[:5]  # First 5
        return [
            {
                "id": img.id,
                "url": self.context["request"].build_absolute_uri(img.image.url)
                if img.image
                else None,
                "page_number": img.page_number,
                "alt_text": img.alt_text,
            }
            for img in images
        ]