"""
Text chunker using LangChain
"""
from langchain.text_splitter import RecursiveCharacterTextSplitter
from .chunker_config import CHUNKING_CONFIG
import tiktoken
import uuid


class DocumentChunker:
    """Breaks documents into chunks using LangChain"""
    
    def __init__(self):
        # Initialize LangChain text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNKING_CONFIG['chunk_size'],
            chunk_overlap=CHUNKING_CONFIG['chunk_overlap'],
            separators=CHUNKING_CONFIG['separators'],
        )
        
        # Token counter for validation
        self.encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text (approximate for Gemini)"""
        try:
            return len(self.encoding.encode(text))
        except:
            # Fallback: rough estimate
            return len(text) // 4
    
    def chunk_text(self, text: str, page_number: int = 1) -> list:
        """
        Split text into chunks
        
        Args:
            text: The text to chunk
            page_number: Page number this text came from
        
        Returns:
            List of chunk dictionaries
        """
        if not text or len(text.strip()) == 0:
            return []
        
        # Use LangChain to split text
        text_chunks = self.text_splitter.split_text(text)
        
        chunks = []
        for idx, chunk_text in enumerate(text_chunks):
            chunk_text = chunk_text.strip()
            if len(chunk_text) < 10:  # Skip very short chunks
                continue
            
            chunk = {
                'chunk_id': str(uuid.uuid4()),
                'text': chunk_text,
                'page_number': page_number,
                'chunk_index': idx,
                'char_count': len(chunk_text),
                'token_count': self.count_tokens(chunk_text),
                'images': [],
                'tables': [],
                'links': [],
            }
            chunks.append(chunk)
        
        return chunks