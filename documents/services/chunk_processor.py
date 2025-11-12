"""
Process document into chunks
"""
from .chunker import DocumentChunker
from ..models import Document
import uuid
import logging

logger = logging.getLogger(__name__)


class DocumentChunkProcessor:
    
    def __init__(self, document_id: str):
        self.document_id = document_id
        self.document = Document.objects.get(id=document_id)
        self.chunker = DocumentChunker()
    
    def process(self, classified, images, tables, links):
        """
        Create chunks from classified elements
        
        Args:
            classified: dict with 'text', 'tables', 'titles', etc.
            images: list of ExtractedImage objects
            tables: list of processed table dicts
            links: list of link dicts
        
        Returns:
            list of chunk dicts (JSON serializable)
        """
        all_chunks = []
        
        # 1. Chunk text elements
        for element, metadata in classified['text']:
            page = metadata.get('page_number', 1)
            chunks = self.chunker.chunk_text(element.text, page)
            all_chunks.extend(chunks)
        
        # 2. Chunk titles (keep whole)
        for element, metadata in classified['titles']:
            all_chunks.append({
                'chunk_id': str(uuid.uuid4()),
                'text': element.text,
                'page_number': metadata.get('page_number', 1),
                'chunk_index': 0,
                'char_count': len(element.text),
                'token_count': self.chunker.count_tokens(element.text),
                'images': [],
                'tables': [],
                'links': [],
            })
        
        # 3. Table chunks (use summary)
        for idx, (element, metadata) in enumerate(classified['tables']):
            table_data = tables[idx] if idx < len(tables) else {}
            summary = table_data.get('summary', element.text)
            
            all_chunks.append({
                'chunk_id': str(uuid.uuid4()),
                'text': summary,
                'page_number': metadata.get('page_number', 1),
                'chunk_index': 0,
                'char_count': len(summary),
                'token_count': self.chunker.count_tokens(summary),
                'images': [],
                'tables': [table_data],
                'links': [],
            })
        
        # 4. Assign images to chunks by page (FIXED - convert to dict)
        all_chunks = self._assign_images(all_chunks, images)
        
        # 5. Assign links to chunks by page
        all_chunks = self._assign_links(all_chunks, links)
        
        # 6. Add document metadata
        for idx, chunk in enumerate(all_chunks):
            chunk.update({
                'document_id': str(self.document.id),
                'document_name': self.document.filename,
                'total_chunks': len(all_chunks),
            })
        
        logger.info(f"Created {len(all_chunks)} chunks for {self.document.filename}")
        return all_chunks
    
    def _assign_images(self, chunks, images):
        """
        Assign images to chunks by page number
        
        IMPORTANT: Convert ExtractedImage models to dicts for JSON serialization
        """
        images_by_page = {}
        
        for img in images:
            page = img.page_number
            if page not in images_by_page:
                images_by_page[page] = []
            
            # Convert model to dict (JSON serializable)
            images_by_page[page].append({
                'url': img.image.url,
                'description': img.description,
                'alt_text': img.alt_text,
                'page_number': img.page_number,
            })
        
        for chunk in chunks:
            page = chunk.get('page_number')
            if page and page in images_by_page:
                chunk['images'] = images_by_page[page]
        
        return chunks
    
    def _assign_links(self, chunks, links):
        """Assign links to chunks by page number"""
        links_by_page = {}
        
        for link in links:
            page = link.get('page_number', 1)
            if page not in links_by_page:
                links_by_page[page] = []
            
            # Ensure link is a dict (should already be, but make sure)
            links_by_page[page].append({
                'url': link.get('url'),
                'anchor_text': link.get('anchor_text'),
                'context': link.get('context', ''),
            })
        
        for chunk in chunks:
            page = chunk.get('page_number')
            if page and page in links_by_page:
                chunk['links'] = links_by_page[page]
        
        return chunks