"""
Build context from retrieved chunks for LLM
"""
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class ContextBuilder:
    """
    Build rich context from retrieved chunks
    
    This service:
    1. Combines text from all chunks
    2. Collects and deduplicates images
    3. Collects and deduplicates links
    4. Collects tables
    5. Builds source citations
    """
    
    def build_context(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build complete context from chunks
        
        Args:
            chunks: Retrieved chunks with multimodal content
            
        Returns:
            Dictionary containing:
            - text: Combined text context
            - images: Deduplicated images
            - links: Deduplicated links
            - tables: All tables
            - sources: Source citations
            - chunks_used: Number of chunks
        """
        if not chunks:
            logger.warning("No chunks provided to build context")
            return self._empty_context()
        
        logger.info(f"Building context from {len(chunks)} chunks")
        
        # Build text context
        text_context = self._build_text_context(chunks)
        
        # Collect multimodal content
        images = self._collect_images(chunks)
        links = self._collect_links(chunks)
        tables = self._collect_tables(chunks)
        
        # Build source citations
        sources = self._build_sources(chunks)
        
        context = {
            'text': text_context,
            'images': images,
            'links': links,
            'tables': tables,
            'sources': sources,
            'chunks_used': len(chunks)
        }
        
        logger.info(
            f"Context built: "
            f"{len(text_context)} chars, "
            f"{len(images)} images, "
            f"{len(links)} links, "
            f"{len(tables)} tables"
        )
        
        return context
    
    def _build_text_context(self, chunks: List[Dict]) -> str:
        """
        Combine text from all chunks with source references
        
        Format:
        [Source 1: Document.pdf, Page 5]
        Text from chunk 1...
        
        ---
        
        [Source 2: Document.pdf, Page 6]
        Text from chunk 2...
        """
        context_parts = []
        
        for idx, chunk in enumerate(chunks, 1):
            # Add source reference
            source_ref = (
                f"[Source {idx}: {chunk['document_name']}, "
                f"Page {chunk['page_number']}]"
            )
            
            # Add chunk text
            text = chunk['text'].strip()
            
            # Combine
            context_parts.append(f"{source_ref}\n{text}")
        
        # Join with separator
        return "\n\n---\n\n".join(context_parts)
    
    def _collect_images(self, chunks: List[Dict]) -> List[Dict]:
        """
        Collect all unique images from chunks
        
        Deduplication by URL to avoid showing same image multiple times
        """
        images = []
        seen_urls = set()
        
        for chunk in chunks:
            for image in chunk.get('images', []):
                url = image.get('url')
                
                # Skip if we've seen this URL
                if url and url not in seen_urls:
                    images.append({
                        'url': url,
                        'description': image.get('description', ''),
                        'alt_text': image.get('alt_text', ''),
                        'page_number': image.get('page_number', chunk['page_number']),
                        'from_document': chunk['document_name']
                    })
                    seen_urls.add(url)
        
        logger.info(f"  Collected {len(images)} unique images")
        return images
    
    def _collect_links(self, chunks: List[Dict]) -> List[Dict]:
        """
        Collect all unique links from chunks
        
        Deduplication by URL
        """
        links = []
        seen_urls = set()
        
        for chunk in chunks:
            for link in chunk.get('links', []):
                url = link.get('url')
                
                # Skip if we've seen this URL
                if url and url not in seen_urls:
                    links.append({
                        'url': url,
                        'anchor_text': link.get('anchor_text', ''),
                        'context': link.get('context', ''),
                        'from_document': chunk['document_name']
                    })
                    seen_urls.add(url)
        
        logger.info(f"  Collected {len(links)} unique links")
        return links
    
    def _collect_tables(self, chunks: List[Dict]) -> List[Dict]:
        """
        Collect all tables from chunks
        
        Note: Tables are not deduplicated since each might be unique
        """
        tables = []
        
        for chunk in chunks:
            for table in chunk.get('tables', []):
                tables.append({
                    'summary': table.get('summary', ''),
                    'markdown': table.get('markdown', ''),
                    'row_count': table.get('row_count'),
                    'column_count': table.get('column_count'),
                    'from_document': chunk['document_name'],
                    'page_number': chunk['page_number']
                })
        
        logger.info(f"  Collected {len(tables)} tables")
        return tables
    
    def _build_sources(self, chunks: List[Dict]) -> List[Dict]:
        """
        Build source citations from chunks
        
        Returns list of sources with:
        - Document name
        - Page number
        - Chunk index
        - Relevance score
        - Knowledge base
        """
        sources = []
        
        for chunk in chunks:
            sources.append({
                'document_name': chunk['document_name'],
                'page_number': chunk['page_number'],
                'chunk_index': chunk['chunk_index'],
                'relevance_score': round(chunk['score'], 4),
                'knowledge_base': chunk.get('knowledge_base_name', 'Unknown')
            })
        
        return sources
    
    def _empty_context(self) -> Dict[str, Any]:
        """Return empty context structure"""
        return {
            'text': '',
            'images': [],
            'links': [],
            'tables': [],
            'sources': [],
            'chunks_used': 0
        }
    
    def get_context_summary(self, context: Dict[str, Any]) -> str:
        """
        Get a human-readable summary of the context
        
        Useful for logging and debugging
        """
        return (
            f"Context: {len(context['text'])} chars, "
            f"{len(context['images'])} images, "
            f"{len(context['links'])} links, "
            f"{len(context['tables'])} tables, "
            f"from {context['chunks_used']} chunks"
        )