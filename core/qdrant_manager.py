"""
Qdrant vector database manager - Remote server configuration
"""
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue
)
from django.conf import settings
import logging
from typing import List, Dict, Any
import os

logger = logging.getLogger(__name__)


class QdrantManager:
    """
    Manages Qdrant vector database operations on remote server
    """
    
    def __init__(self):
        """Initialize Qdrant client with remote server"""
        self.host = settings.QDRANT_HOST
        self.port = settings.QDRANT_PORT
        
        logger.info(f"Connecting to Qdrant at {self.host}:{self.port}")
        
        self.client = QdrantClient(
            host=self.host,
            port=self.port,
            timeout=30  # 30 second timeout for remote server
        )
        
        self.collection_name = settings.QDRANT_COLLECTION
        self.vector_size = 768  # Gemini Embeddings 004 dimension
        
    def create_collection(self, recreate: bool = False):
        """
        Create Qdrant collection with proper schema
        
        Args:
            recreate: If True, delete existing collection and recreate
        """
        try:
            # Check if collection exists
            collections = self.client.get_collections().collections
            collection_exists = any(c.name == self.collection_name for c in collections)
            
            if collection_exists:
                if recreate:
                    logger.warning(f"Deleting existing collection: {self.collection_name}")
                    self.client.delete_collection(self.collection_name)
                else:
                    logger.info(f"Collection {self.collection_name} already exists")
                    return
            
            # Create collection
            logger.info(f"Creating collection: {self.collection_name}")
            
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE  # Cosine similarity for semantic search
                )
            )
            
            # Create payload indexes for faster filtering
            self._create_payload_indexes()
            
            logger.info(f"✅ Collection {self.collection_name} created successfully")
            
        except Exception as e:
            logger.error(f"Error creating collection: {e}")
            raise
    
    def _create_payload_indexes(self):
        """Create indexes on payload fields for faster filtering"""
        indexes = [
            ('document_id', 'keyword'),
            ('knowledge_base_id', 'keyword'),
            ('page_number', 'integer'),
        ]
        
        for field_name, field_type in indexes:
            try:
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=field_name,
                    field_schema=field_type
                )
                logger.info(f"  ✓ Created index: {field_name} ({field_type})")
            except Exception as e:
                logger.warning(f"  ⚠ Could not create index on {field_name}: {e}")
    
    def add_chunks(self, chunks: List[Dict[str, Any]], embeddings: List[List[float]]):
        """
        Add chunks with embeddings to Qdrant
        
        Args:
            chunks: List of chunk dictionaries (from Phase 3)
            embeddings: List of embedding vectors (768-dim each)
        """
        if len(chunks) != len(embeddings):
            raise ValueError(f"Chunks ({len(chunks)}) and embeddings ({len(embeddings)}) count mismatch")
        
        logger.info(f"Uploading {len(chunks)} chunks to Qdrant server {self.host}:{self.port}")
        
        # Prepare points for Qdrant
        points = []
        
        for chunk, embedding in zip(chunks, embeddings):
            point = PointStruct(
                id=chunk['chunk_id'],  # Use chunk_id as Qdrant point ID
                vector=embedding,
                payload=self._prepare_payload(chunk)
            )
            points.append(point)
        
        # Upload to Qdrant in batches (smaller batches for remote server)
        batch_size = 50  # Smaller batch size for network transfer
        
        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            
            try:
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch
                )
                logger.info(f"  ✓ Uploaded batch {i//batch_size + 1}/{(len(points)-1)//batch_size + 1}: {len(batch)} points")
            except Exception as e:
                logger.error(f"  ✗ Failed to upload batch {i//batch_size + 1}: {e}")
                raise
        
        logger.info(f"✅ Successfully added {len(points)} chunks to Qdrant")
    
    def _prepare_payload(self, chunk: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare chunk payload for Qdrant storage
        
        Extract important fields and flatten structure for efficient querying
        """
        payload = {
            # Core fields
            'chunk_id': chunk['chunk_id'],
            'document_id': chunk['document_id'],
            'document_name': chunk['document_name'],
            
            # Knowledge base (added during vectorization)
            'knowledge_base_id': chunk.get('knowledge_base_id'),
            'knowledge_base_name': chunk.get('knowledge_base_name'),
            
            # Text content
            'text': chunk['text'],
            
            # Position
            'chunk_index': chunk.get('chunk_index', 0),
            'page_number': chunk.get('page_number', 1),
            'total_chunks': chunk.get('total_chunks', 0),
            
            # Metadata flags (for filtering)
            'has_images': len(chunk.get('images', [])) > 0,
            'has_links': len(chunk.get('links', [])) > 0,
            'has_tables': len(chunk.get('tables', [])) > 0,
            
            # Multimodal content (full data)
            'images': chunk.get('images', []),
            'links': chunk.get('links', []),
            'tables': chunk.get('tables', []),
            
            # Stats
            'char_count': chunk.get('char_count', 0),
            'token_count': chunk.get('token_count', 0),
        }
        
        return payload
    
    def delete_document_chunks(self, document_id: str):
        """
        Delete all chunks for a specific document
        
        Args:
            document_id: UUID of document to delete
        """
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id)
                        )
                    ]
                )
            )
            logger.info(f"✅ Deleted chunks for document {document_id} from Qdrant")
        except Exception as e:
            logger.error(f"Error deleting chunks for document {document_id}: {e}")
            raise
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                'name': self.collection_name,
                'vectors_count': info.vectors_count,
                'points_count': info.points_count,
                'status': info.status,
                'server': f"{self.host}:{self.port}"
            }
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            return {
                'name': self.collection_name,
                'error': str(e),
                'server': f"{self.host}:{self.port}"
            }
    
    def search(self, query_vector: List[float], limit: int = 10, 
               document_id: str = None, knowledge_base_id: str = None) -> List[Dict]:
        """
        Search for similar chunks
        
        Args:
            query_vector: Embedding vector of the query
            limit: Number of results to return
            document_id: Optional - filter by document
            knowledge_base_id: Optional - filter by knowledge base
        
        Returns:
            List of search results with scores and payloads
        """
        # Build filter
        filter_conditions = []
        
        if document_id:
            filter_conditions.append(
                FieldCondition(
                    key="document_id",
                    match=MatchValue(value=document_id)
                )
            )
        
        if knowledge_base_id:
            filter_conditions.append(
                FieldCondition(
                    key="knowledge_base_id",
                    match=MatchValue(value=knowledge_base_id)
                )
            )
        
        query_filter = None
        if filter_conditions:
            query_filter = Filter(must=filter_conditions)
        
        # Perform search
        try:
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=limit,
                query_filter=query_filter
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    'chunk_id': result.id,
                    'score': result.score,
                    'payload': result.payload
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching Qdrant: {e}")
            raise