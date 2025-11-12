"""
Query views for RAG system with Auto-Classification
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import JSONParser, FormParser, MultiPartParser
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from .models import QueryHistory
from .serializers import (
    QueryRequestSerializer,
    QueryHistorySerializer,
)
from .services.retriever import ChunkRetriever
from .services.context_builder import ContextBuilder
from .services.generator import ResponseGenerator
from .services.department_classifier import DepartmentClassifier
from documents.models import KnowledgeBase
import logging
import time
import json

logger = logging.getLogger(__name__)


class QueryViewSet(viewsets.ViewSet):
    """
    Query endpoints for RAG system with intelligent department classification
    """

    parser_classes = [JSONParser, FormParser, MultiPartParser]

    @action(detail=False, methods=['post'])
    def ask(self, request):
        """
        Main query endpoint - Ask a question and get multimodal answer
        
        Features:
        - Auto department/KB classification using Gemini AI
        - Manual KB selection (backward compatible)
        - Multimodal retrieval (text, images, tables, links)
        - Context-aware answer generation
        """
        overall_start = time.time()

        # Validate request body
        if not request.data:
            return Response(
                {"error": "Empty or invalid JSON body"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate request payload
        serializer = QueryRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"error": "Invalid request data", "details": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Extract parameters
        question = serializer.validated_data.get('question')
        kb_id = serializer.validated_data.get('knowledge_base_id')
        top_k = serializer.validated_data.get('top_k', 5)
        include_sources = serializer.validated_data.get('include_sources', True)
        auto_classify = serializer.validated_data.get('auto_classify', True)

        logger.info(
            f"📝 Query received: '{question[:60]}...' "
            f"(KB: {kb_id or 'AUTO' if auto_classify else 'ALL'}, top_k: {top_k})"
        )

        # ===================================================================
        # Initialize all variables BEFORE try block (for error handling)
        # ===================================================================
        classification_result = None
        kb = None
        chunks = []
        retrieval_timings = {}
        context = {}
        answer = ""
        generation_time = 0
        total_time_ms = 0

        try:
            # ================================================================
            # 🤖 STEP 0: Auto-classify department using Gemini (if enabled)
            # ================================================================
            if auto_classify and not kb_id:
                logger.info("🔍 Auto-classifying department using Gemini...")
                
                classifier = DepartmentClassifier()
                classification_result = classifier.classify_department(question)
                
                if classification_result:
                    kb_id = classification_result['kb_id']
                    logger.info(
                        f"🎯 Auto-selected KB: {classification_result['kb_name']} "
                        f"({classification_result['kb_code']}) - "
                        f"Reason: {classification_result['reasoning']}"
                    )
                else:
                    logger.warning("⚠️ Auto-classification failed, searching all KBs")

            # ================================================================
            # 🔍 STEP 1: Retrieve relevant chunks
            # ================================================================
            retriever = ChunkRetriever()
            chunks, retrieval_timings = retriever.retrieve(
                question=question,
                top_k=top_k,
                knowledge_base_id=str(kb_id) if kb_id else None
            )

            if not chunks:
                logger.warning(f"⚠️ No chunks found for question: {question[:60]}...")
                return Response({
                    'error': 'No relevant information found',
                    'question': question,
                    'auto_detected_department': classification_result['kb_name'] if classification_result else None,
                    'auto_detected_kb_code': classification_result['kb_code'] if classification_result else None,
                    'suggestion': 'Try rephrasing your question or searching in a different knowledge base'
                }, status=status.HTTP_404_NOT_FOUND)

            # ================================================================
            # 🏗️ STEP 2: Build context from chunks
            # ================================================================
            context_builder = ContextBuilder()
            context = context_builder.build_context(chunks)

            # ================================================================
            # 🤖 STEP 3: Generate answer using LLM
            # ================================================================
            generator = ResponseGenerator()
            answer, generation_time, has_answer = generator.generate_answer(question, context)

            if not has_answer:
                logger.warning(f"⚠️ No useful answer found for question: {question[:60]}...")
                return Response({
                    'question': question,
                    'answer': answer,
                    'has_useful_answer': False,
                    'auto_detected_department': classification_result['kb_name'] if classification_result else None,
                    'auto_detected_kb_code': classification_result['kb_code'] if classification_result else None,
                    'suggestion': 'Try rephrasing your question or provide more context',
                    'chunks_retrieved': len(chunks),
                    'sources': context.get('sources', []) if include_sources else []
                }, status=status.HTTP_200_OK)

            # ================================================================
            # 💾 STEP 4: Save query history
            # ================================================================
            if kb_id:
                try:
                    kb = KnowledgeBase.objects.get(id=kb_id)
                except ObjectDoesNotExist:
                    logger.warning(f"KnowledgeBase with ID {kb_id} not found.")

            total_time_ms = int((time.time() - overall_start) * 1000)

            query_history = QueryHistory.objects.create(
                question=question,
                answer=answer,
                knowledge_base=kb,
                chunks_retrieved=len(chunks),
                top_score=chunks[0]['score'] if chunks else 0.0,
                source_documents=context.get('sources', []) if include_sources else [],
                images_count=len(context.get('images', [])),
                links_count=len(context.get('links', [])),
                tables_count=len(context.get('tables', [])),
                response_time_ms=total_time_ms,
                embedding_time_ms=retrieval_timings.get('embedding_ms'),
                retrieval_time_ms=retrieval_timings.get('retrieval_ms'),
                generation_time_ms=generation_time
            )

            # ================================================================
            # ✅ STEP 5: Build and return response
            # ================================================================
            response_data = {
                'query_id': str(query_history.id),
                'question': question,
                'answer': answer,
                'images': context.get('images', []),
                'links': context.get('links', []),
                'tables': context.get('tables', []),
                'sources': context.get('sources', []) if include_sources else [],
                'chunks_retrieved': len(chunks),
                'response_time_ms': total_time_ms,
                'knowledge_base_searched': kb.display_name if kb else 'All Knowledge Bases',
                
                # Auto-classification results (if enabled)
                'auto_classification': {
                    'enabled': auto_classify and classification_result is not None,
                    'detected_department': classification_result['kb_name'] if classification_result else None,
                    'detected_kb': classification_result['kb_name'] if classification_result else None,
                    'kb_code': classification_result['kb_code'] if classification_result else None,
                    'confidence': classification_result['confidence'] if classification_result else None,
                    'reasoning': classification_result['reasoning'] if classification_result else None,
                    'classification_time_ms': classification_result['classification_time_ms'] if classification_result else 0
                } if classification_result else None
            }

            logger.info(
                f"✅ Query completed in {total_time_ms}ms "
                f"(classify: {classification_result['classification_time_ms'] if classification_result else 0}ms, "
                f"retrieve: {retrieval_timings.get('retrieval_ms', 0)}ms, "
                f"generate: {generation_time}ms)"
            )

            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error processing query: {str(e)}", exc_info=True)
            return Response({
                'error': 'Failed to process query',
                'detail': str(e),
                'question': question,
                'classification_attempted': classification_result is not None,
                'detected_kb': classification_result.get('kb_code') if classification_result else None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def history(self, request):
        """
        Get query history with pagination
        
        Query params:
        - limit: Number of results (default: 10)
        - offset: Starting position (default: 0)
        - kb_id: Filter by knowledge base ID (optional)
        
        Example: GET /api/query/history/?limit=20&offset=0&kb_id=uuid
        """
        limit = int(request.query_params.get('limit', 10))
        offset = int(request.query_params.get('offset', 0))
        
        # Optional KB filter
        kb_id = request.query_params.get('kb_id')
        
        queryset = QueryHistory.objects.all()
        
        if kb_id:
            queryset = queryset.filter(knowledge_base_id=kb_id)
        
        total = queryset.count()
        history = queryset[offset:offset + limit]
        
        serializer = QueryHistorySerializer(history, many=True)
        
        return Response({
            'total': total,
            'limit': limit,
            'offset': offset,
            'results': serializer.data
        })

    @action(detail=False, methods=['post'])
    def test_classification(self, request):
        """
        Test endpoint for department classification only
        
        Useful for debugging and testing the Gemini classifier
        
        POST /api/query/test_classification/
        Body: {"question": "What are symptoms of heart disease?"}
        """
        question = request.data.get('question')
        
        if not question:
            return Response(
                {'error': 'question field is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            classifier = DepartmentClassifier()
            result = classifier.classify_department(question)
            
            if result:
                return Response({
                    'question': question,
                    'classification': result,
                    'status': 'success'
                })
            else:
                return Response({
                    'question': question,
                    'classification': None,
                    'status': 'failed',
                    'message': 'Classification returned no result'
                }, status=status.HTTP_200_OK)
                
        except Exception as e:
            logger.error(f"Classification test error: {e}", exc_info=True)
            return Response({
                'error': 'Classification failed',
                'detail': str(e),
                'question': question
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def available_kbs(self, request):
        """
        Get list of available knowledge bases
        
        GET /api/query/available_kbs/
        
        Returns statistics about each KB
        """
        try:
            kbs = KnowledgeBase.objects.filter(is_active=True).order_by('code')
            
            kb_list = []
            for kb in kbs:
                kb_list.append({
                    'id': str(kb.id),
                    'code': kb.code,
                    'name': kb.name,
                    'display_name': kb.display_name,
                    'description': kb.description,
                    'total_documents': kb.total_documents,
                    'total_chunks': kb.total_chunks,
                    'total_images': kb.total_images,
                    'icon': kb.icon,
                    'color': kb.color,
                })
            
            return Response({
                'total_kbs': len(kb_list),
                'knowledge_bases': kb_list
            })
            
        except Exception as e:
            logger.error(f"Error fetching KBs: {e}", exc_info=True)
            return Response({
                'error': 'Failed to fetch knowledge bases',
                'detail': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)