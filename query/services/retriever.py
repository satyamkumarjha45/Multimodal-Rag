"""
Retrieval service - Search Qdrant for relevant chunks
"""
from core.qdrant_manager import QdrantManager
from core.embedding_service import EmbeddingService
from typing import List, Dict, Any, Optional
import logging
import time

logger = logging.getLogger(__name__)


class ChunkRetriever:
    """
    Retrieve relevant chunks from Qdrant based on user query
    
    This service:
    1. Converts user question to embedding (vector)
    2. Searches Qdrant for similar vectors
    3. Filters by knowledge base if specified
    4. Returns chunks with multimodal metadata
    """
    
    def __init__(self):
        """Initialize Qdrant and embedding service"""
        self.qdrant = QdrantManager()
        self.embedding_service = EmbeddingService()
        
        logger.info("ChunkRetriever initialized")
    
    def retrieve(
        self,
        question: str,
        top_k: int = 5,
        knowledge_base_id: Optional[str] = None,
        min_score: float = 0.0
    ) -> tuple[List[Dict[str, Any]], Dict[str, float]]:
        """
        Retrieve relevant chunks for a question
        
        Args:
            question: User's question
            top_k: Number of chunks to retrieve (default: 5)
            knowledge_base_id: Optional KB filter (default: None = search all)
            min_score: Minimum similarity score (default: 0.0)
            
        Returns:
            Tuple of:
            - List of retrieved chunks with scores and payloads
            - Dict of timing metrics
        """
        timings = {}
        
        # Log query
        logger.info(f"Retrieving chunks for: '{question[:80]}...'")
        if knowledge_base_id:
            logger.info(f"  Filtering by KB: {knowledge_base_id}")
        logger.info(f"  Top-k: {top_k}")
        
        # Step 1: Generate query embedding
        start_time = time.time()
        try:
            query_vector = self.embedding_service.generate_embedding(question)
            timings['embedding_ms'] = int((time.time() - start_time) * 1000)
            logger.info(f"  ✓ Generated query embedding ({timings['embedding_ms']}ms)")
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
        
        # Step 2: Search Qdrant
        start_time = time.time()
        try:
            results = self.qdrant.search(
                query_vector=query_vector,
                limit=top_k,
                knowledge_base_id=knowledge_base_id
            )
            timings['retrieval_ms'] = int((time.time() - start_time) * 1000)
            logger.info(f"  ✓ Retrieved {len(results)} chunks ({timings['retrieval_ms']}ms)")
        except Exception as e:
            logger.error(f"Failed to search Qdrant: {e}")
            raise
        
        # Step 3: Filter by minimum score
        if min_score > 0:
            results = [r for r in results if r['score'] >= min_score]
            logger.info(f"  ✓ Filtered to {len(results)} chunks (min_score: {min_score})")
        
        # Step 4: Format results
        formatted_results = self._format_results(results)
        
        # Log summary
        if formatted_results:
            logger.info(
                f"  📊 Retrieved chunks summary: "
                f"Top score: {formatted_results[0]['score']:.4f}, "
                f"Avg score: {sum(r['score'] for r in formatted_results)/len(formatted_results):.4f}"
            )
        else:
            logger.warning("  ⚠️  No chunks retrieved!")
        
        return formatted_results, timings
    
    def _format_results(self, results: List[Dict]) -> List[Dict[str, Any]]:
        """
        Format Qdrant search results into standardized structure
        
        Args:
            results: Raw results from Qdrant
            
        Returns:
            List of formatted chunks
        """
        formatted = []
        
        for result in results:
            chunk = {
                # Core IDs
                'chunk_id': result['chunk_id'],
                'document_id': result['payload']['document_id'],
                
                # Similarity score
                'score': result['score'],
                
                # Text content
                'text': result['payload']['text'],
                
                # Document metadata
                'document_name': result['payload']['document_name'],
                'page_number': result['payload']['page_number'],
                'chunk_index': result['payload']['chunk_index'],
                
                # Knowledge base
                'knowledge_base_id': result['payload'].get('knowledge_base_id'),
                'knowledge_base_name': result['payload'].get('knowledge_base_name', 'Unknown'),
                
                # Multimodal content
                'images': result['payload'].get('images', []),
                'links': result['payload'].get('links', []),
                'tables': result['payload'].get('tables', []),
                
                # Stats
                'char_count': result['payload'].get('char_count', 0),
                'token_count': result['payload'].get('token_count', 0),
            }
            
            formatted.append(chunk)
        
        return formatted
    
    def search_by_document(
        self,
        question: str,
        document_id: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search within a specific document only
        
        Args:
            question: User's question
            document_id: Document UUID to search in
            top_k: Number of chunks to retrieve
            
        Returns:
            List of retrieved chunks from that document
        """
        logger.info(f"Searching within document: {document_id}")
        
        # Generate embedding
        query_vector = self.embedding_service.generate_embedding(question)
        
        # Search with document filter
        results = self.qdrant.search(
            query_vector=query_vector,
            limit=top_k,
            document_id=document_id
        )
        
        return self._format_results(results)