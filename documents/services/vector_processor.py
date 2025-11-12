"""
Vector processing - embed chunks and store in Qdrant
"""
from core.embedding_service import EmbeddingService
from core.qdrant_manager import QdrantManager
from ..models import Document
import logging
import json
from pathlib import Path
from django.conf import settings

logger = logging.getLogger(__name__)


class VectorProcessor:
    """
    Process document chunks into vectors and store in Qdrant
    """
    
    def __init__(self, document_id: str):
        self.document_id = document_id
        self.document = Document.objects.get(id=document_id)
        self.embedding_service = EmbeddingService()
        self.qdrant = QdrantManager()
    
    def process(self):
        """
        Main processing pipeline:
        1. Load chunks from JSON
        2. Generate embeddings
        3. Store in Qdrant
        """
        # Load chunks
        chunks = self._load_chunks()
        
        if not chunks:
            raise ValueError(f"No chunks found for document {self.document_id}")
        
        logger.info(f"Processing {len(chunks)} chunks for {self.document.filename}")
        
        # Generate embeddings
        logger.info("Generating embeddings...")
        embeddings = self.embedding_service.generate_embeddings_for_chunks(chunks)
        
        # Add knowledge base ID to chunks
        for chunk in chunks:
            chunk['knowledge_base_id'] = str(self.document.knowledge_base.id)
            chunk['knowledge_base_name'] = self.document.knowledge_base.display_name
        
        # Store in Qdrant
        logger.info("Storing in Qdrant...")
        self.qdrant.add_chunks(chunks, embeddings)
        
        logger.info(f"✅ Vectorized {len(chunks)} chunks for {self.document.filename}")
        
        return len(chunks)
    
    def _load_chunks(self):
        """Load chunks from JSON file"""
        chunks_file = Path(settings.MEDIA_ROOT) / 'chunks' / f'doc_{self.document_id}_chunks.json'
        
        if not chunks_file.exists():
            raise FileNotFoundError(f"Chunks file not found: {chunks_file}")
        
        with open(chunks_file, 'r', encoding='utf-8') as f:
            chunks = json.load(f)
        
        return chunks