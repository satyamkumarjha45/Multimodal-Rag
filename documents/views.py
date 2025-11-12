"""
API views for documents
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.shortcuts import get_object_or_404
from django.conf import settings
from pathlib import Path
import json
import logging

from .models import KnowledgeBase, Document
from .serializers import (
    KnowledgeBaseSerializer,
    DocumentUploadSerializer,
    DocumentListSerializer,
    DocumentDetailSerializer
)

logger = logging.getLogger(__name__)


class KnowledgeBaseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Knowledge Bases (read-only)
    Used for dropdown selection in frontend
    """
    queryset = KnowledgeBase.objects.filter(is_active=True).order_by('display_name')
    serializer_class = KnowledgeBaseSerializer
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get only active KBs"""
        kbs = self.get_queryset()
        serializer = self.get_serializer(kbs, many=True)
        return Response(serializer.data)


class DocumentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Document operations
    """
    queryset = Document.objects.all().order_by('-created_at')
    parser_classes = [MultiPartParser, FormParser]
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action"""
        if self.action == 'create':
            return DocumentUploadSerializer
        elif self.action == 'retrieve':
            return DocumentDetailSerializer
        return DocumentListSerializer
    
    def get_queryset(self):
        """
        Filter documents by KB if kb_id is provided
        """
        queryset = super().get_queryset()
        kb_id = self.request.query_params.get('kb_id', None)
        
        if kb_id:
            queryset = queryset.filter(knowledge_base_id=kb_id)
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        """
        Upload a new document
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = serializer.save()
        
        # Trigger background processing
        from .tasks import process_document_task
        process_document_task.delay(str(document.id))
        
        return Response(
            DocumentListSerializer(document).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['get'])
    def status_check(self, request, pk=None):
        """
        Check processing status of a document
        
        NEW (Phase 3): Now includes chunk statistics
        """
        document = self.get_object()
        
        # Get latest processing logs
        from .models import ProcessingLog
        logs = ProcessingLog.objects.filter(document=document).order_by('-created_at')[:10]
        
        # Get chunk stats if available (Phase 3)
        chunk_stats = None
        if document.total_chunks and document.total_chunks > 0:
            chunk_stats = self._get_chunk_statistics(document)
        
        response_data = {
            'id': str(document.id),
            'filename': document.filename,
            'status': document.status,
            'total_pages': document.total_pages,
            'total_chunks': document.total_chunks,
            'error_message': document.error_message,
            'created_at': document.created_at,
            'processed_at': document.processed_at,
            'logs': [
                {
                    'stage': log.stage,
                    'status': log.status,
                    'message': log.message,
                    'duration': log.duration_seconds,
                    'created_at': log.created_at
                }
                for log in logs
            ]
        }
        
        # Add chunk stats if available
        if chunk_stats:
            response_data['chunk_stats'] = chunk_stats
        
        return Response(response_data)
    
    @action(detail=True, methods=['get'])
    def chunks(self, request, pk=None):
        """
        Get chunks for a document (Phase 3)
        
        Query params:
            - page: Page number (default: 1)
            - page_size: Items per page (default: 10, max: 100)
            - filter: Filter by chunk properties (has_images, has_links, has_tables)
        
        Example:
            GET /api/documents/{id}/chunks/?page=2&page_size=20&filter=has_images
        """
        document = self.get_object()
        
        # Check if document is processed
        if document.status not in ['completed', 'chunked']:
            return Response(
                {
                    'error': 'Document not yet processed',
                    'status': document.status,
                    'message': 'Chunks will be available once processing is complete'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Load chunks from JSON file
        chunks_file = Path(settings.MEDIA_ROOT) / 'chunks' / f'doc_{document.id}_chunks.json'
        
        if not chunks_file.exists():
            return Response(
                {
                    'error': 'Chunks not found',
                    'message': 'Document may need reprocessing'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            with open(chunks_file, 'r', encoding='utf-8') as f:
                chunks = json.load(f)
        except Exception as e:
            logger.error(f"Error loading chunks for document {document.id}: {e}")
            return Response(
                {'error': 'Failed to load chunks'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Apply filters
        filter_param = request.query_params.get('filter', None)
        if filter_param:
            chunks = self._filter_chunks(chunks, filter_param)
        
        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = min(int(request.query_params.get('page_size', 10)), 100)
        
        start = (page - 1) * page_size
        end = start + page_size
        
        total_chunks = len(chunks)
        total_pages = (total_chunks + page_size - 1) // page_size
        
        return Response({
            'document_id': str(document.id),
            'document_name': document.filename,
            'total_chunks': total_chunks,
            'page': page,
            'page_size': page_size,
            'total_pages': total_pages,
            'chunks': chunks[start:end]
        })
    
    @action(detail=True, methods=['get'])
    def chunk_stats(self, request, pk=None):
        """
        Get detailed statistics about document chunks (Phase 3)
        
        Returns:
            - Token distribution
            - Multimodal content breakdown
            - Element type distribution
            - Quality metrics
        """
        document = self.get_object()
        
        if document.status not in ['completed', 'chunked']:
            return Response(
                {'error': 'Document not yet processed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        stats = self._get_chunk_statistics(document)
        
        if not stats:
            return Response(
                {'error': 'Could not calculate chunk statistics'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response(stats)
    
    @action(detail=True, methods=['get'])
    def chunk_by_id(self, request, pk=None):
        """
        Get a specific chunk by chunk_id (Phase 3)
        
        Query params:
            - chunk_id: UUID of the chunk
        
        Example:
            GET /api/documents/{id}/chunk_by_id/?chunk_id=abc-123
        """
        document = self.get_object()
        chunk_id = request.query_params.get('chunk_id')
        
        if not chunk_id:
            return Response(
                {'error': 'chunk_id parameter required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Load chunks
        chunks_file = Path(settings.MEDIA_ROOT) / 'chunks' / f'doc_{document.id}_chunks.json'
        
        if not chunks_file.exists():
            return Response(
                {'error': 'Chunks not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            with open(chunks_file, 'r', encoding='utf-8') as f:
                chunks = json.load(f)
        except Exception as e:
            logger.error(f"Error loading chunks: {e}")
            return Response(
                {'error': 'Failed to load chunks'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Find chunk by ID
        chunk = next((c for c in chunks if c.get('chunk_id') == chunk_id), None)
        
        if not chunk:
            return Response(
                {'error': f'Chunk {chunk_id} not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        return Response(chunk)
    
    @action(detail=True, methods=['post'])
    def retry(self, request, pk=None):
        """
        Retry processing a failed document
        """
        document = self.get_object()
        
        if document.status != 'failed':
            return Response(
                {'error': 'Only failed documents can be retried'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Reset status
        document.status = 'processing'
        document.error_message = ''
        document.total_chunks = 0
        document.save()
        
        # Trigger processing
        from .tasks import process_document_task
        process_document_task.delay(str(document.id))
        
        return Response({'message': 'Processing restarted'})
    
    def destroy(self, request, *args, **kwargs):
        """
        Delete document and cleanup associated data
        """
        document = self.get_object()
        
        # Delete chunks JSON file (Phase 3)
        chunks_file = Path(settings.MEDIA_ROOT) / 'chunks' / f'doc_{document.id}_chunks.json'
        if chunks_file.exists():
            try:
                chunks_file.unlink()
                logger.info(f"Deleted chunks file for document {document.id}")
            except Exception as e:
                logger.error(f"Error deleting chunks file: {e}")
        
        # TODO (Phase 4): Delete vectors from Qdrant
        # from core.qdrant_manager import QdrantManager
        # qdrant = QdrantManager()
        # qdrant.delete_document_vectors(str(document.id))
        
        filename = document.filename
        document.delete()
        
        return Response({
            'message': f'Document "{filename}" deleted successfully'
        })
    
    # =========================================================================
    # Helper Methods (Phase 3)
    # =========================================================================
    
    def _get_chunk_statistics(self, document):
        """
        Calculate detailed chunk statistics
        
        Args:
            document: Document instance
            
        Returns:
            Dictionary of statistics or None if chunks not available
        """
        chunks_file = Path(settings.MEDIA_ROOT) / 'chunks' / f'doc_{document.id}_chunks.json'
        
        if not chunks_file.exists():
            return None
        
        try:
            with open(chunks_file, 'r', encoding='utf-8') as f:
                chunks = json.load(f)
        except Exception as e:
            logger.error(f"Error loading chunks for stats: {e}")
            return None
        
        if not chunks:
            return None
        
        # Calculate statistics
        token_counts = [c.get('token_count', 0) for c in chunks]
        char_counts = [c.get('char_count', 0) for c in chunks]
        
        # Multimodal content
        chunks_with_links = sum(1 for c in chunks if c.get('has_links'))
        chunks_with_images = sum(1 for c in chunks if c.get('has_images'))
        chunks_with_tables = sum(1 for c in chunks if c.get('has_tables'))
        
        # Element types
        element_types = {}
        for chunk in chunks:
            elem_type = chunk.get('element_type', 'unknown')
            element_types[elem_type] = element_types.get(elem_type, 0) + 1
        
        # Token distribution buckets
        token_distribution = {
            '0-100': sum(1 for t in token_counts if 0 <= t < 100),
            '100-200': sum(1 for t in token_counts if 100 <= t < 200),
            '200-300': sum(1 for t in token_counts if 200 <= t < 300),
            '300-400': sum(1 for t in token_counts if 300 <= t < 400),
            '400+': sum(1 for t in token_counts if t >= 400),
        }
        
        # Quality warnings
        warnings = []
        oversized = sum(1 for t in token_counts if t > 500)
        undersized = sum(1 for c in char_counts if c < 50)
        
        if oversized > 0:
            warnings.append(f'{oversized} chunks exceed 500 tokens')
        if undersized > 0:
            warnings.append(f'{undersized} chunks under 50 characters')
        
        return {
            'total_chunks': len(chunks),
            'token_stats': {
                'mean': sum(token_counts) / len(token_counts) if token_counts else 0,
                'min': min(token_counts) if token_counts else 0,
                'max': max(token_counts) if token_counts else 0,
                'distribution': token_distribution,
            },
            'char_stats': {
                'mean': sum(char_counts) / len(char_counts) if char_counts else 0,
                'min': min(char_counts) if char_counts else 0,
                'max': max(char_counts) if char_counts else 0,
            },
            'multimodal': {
                'with_links': chunks_with_links,
                'with_images': chunks_with_images,
                'with_tables': chunks_with_tables,
                'with_links_pct': round(chunks_with_links / len(chunks) * 100, 1),
                'with_images_pct': round(chunks_with_images / len(chunks) * 100, 1),
                'with_tables_pct': round(chunks_with_tables / len(chunks) * 100, 1),
            },
            'element_types': element_types,
            'warnings': warnings,
        }
    
    def _filter_chunks(self, chunks, filter_param):
        """
        Filter chunks by specified criteria
        
        Args:
            chunks: List of chunk dictionaries
            filter_param: Filter criteria (has_images, has_links, has_tables)
            
        Returns:
            Filtered list of chunks
        """
        filter_map = {
            'has_images': lambda c: c.get('has_images', False),
            'has_links': lambda c: c.get('has_links', False),
            'has_tables': lambda c: c.get('has_tables', False),
            'text_only': lambda c: not any([
                c.get('has_images', False),
                c.get('has_links', False),
                c.get('has_tables', False)
            ]),
        }
        
        filter_func = filter_map.get(filter_param)
        
        if filter_func:
            return [c for c in chunks if filter_func(c)]
        
        return chunks