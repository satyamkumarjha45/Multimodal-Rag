"""
Embedding generation service using Gemini
"""
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from django.conf import settings
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Generate embeddings using Gemini Embeddings 004
    """
    
    def __init__(self):
        """Initialize Gemini embeddings"""
        api_key = settings.GEMINI_API_KEY
        
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",  # Gemini embeddings model
            google_api_key=api_key
        )
        
        self.dimension = 768  # Gemini embedding dimension
        
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Text to embed
            
        Returns:
            768-dimensional embedding vector
        """
        try:
            embedding = self.embeddings.embed_query(text)
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        try:
            logger.info(f"Generating embeddings for {len(texts)} texts...")
            
            # Use LangChain's batch embedding method
            embeddings = self.embeddings.embed_documents(texts)
            
            logger.info(f"✅ Generated {len(embeddings)} embeddings")
            return embeddings
            
        except Exception as e:
            logger.error(f"Error in batch embedding: {e}")
            raise
    
    def generate_embeddings_for_chunks(self, chunks: List[Dict[str, Any]]) -> List[List[float]]:
        """
        Generate embeddings for chunk objects
        
        Args:
            chunks: List of chunk dictionaries from Phase 3
            
        Returns:
            List of embedding vectors (same order as chunks)
        """
        # Extract text from chunks
        texts = [chunk['text'] for chunk in chunks]
        
        # Generate embeddings
        embeddings = self.generate_embeddings_batch(texts)
        
        return embeddings