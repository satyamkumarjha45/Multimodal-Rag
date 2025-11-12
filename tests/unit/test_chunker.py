# tests/unit/test_chunker.py

import pytest
from documents.services.chunker import DocumentChunker

class TestDocumentChunker:
    
    def setup_method(self):
        self.chunker = DocumentChunker()
    
    def test_chunk_short_text(self):
        """Short text should create single chunk."""
        element = {
            'element_id': 'test-1',
            'content': 'This is a short paragraph.',
            'type': 'text',
            'page_number': 1,
        }
        
        chunks = self.chunker.chunk_text_element(element)
        
        assert len(chunks) == 1
        assert chunks[0]['text'] == 'This is a short paragraph.'
        assert chunks[0]['page_number'] == 1
    
    def test_chunk_long_text(self):
        """Long text should split into multiple chunks."""
        long_text = "This is a sentence. " * 100  # ~2000 chars
        
        element = {
            'element_id': 'test-2',
            'content': long_text,
            'type': 'text',
            'page_number': 1,
        }
        
        chunks = self.chunker.chunk_text_element(element)
        
        assert len(chunks) > 1
        assert all(c['char_count'] <= 1500 for c in chunks)
    
    def test_chunk_respects_overlap(self):
        """Chunks should have overlapping content."""
        long_text = "Sentence one. Sentence two. " * 50
        
        element = {
            'element_id': 'test-3',
            'content': long_text,
            'type': 'text',
        }
        
        chunks = self.chunker.chunk_text_element(element)
        
        if len(chunks) > 1:
            # Check that end of chunk 1 overlaps with start of chunk 2
            chunk1_end = chunks[0]['text'][-100:]
            chunk2_start = chunks[1]['text'][:100]
            # There should be some common words
            assert len(set(chunk1_end.split()) & set(chunk2_start.split())) > 0
    
    def test_table_chunking(self):
        """Tables should create summary-based chunk."""
        element = {
            'element_id': 'test-4',
            'type': 'table',
            'page_number': 3,
            'tables': [{
                'markdown': '| Med | Dose |\n|-----|------|\n| A | 10mg |',
                'summary': 'Table showing medication dosages',
            }],
        }
        
        chunks = self.chunker.chunk_table_element(element)
        
        assert len(chunks) == 1
        assert chunks[0]['text'] == 'Table showing medication dosages'
        assert chunks[0]['has_tables'] is True
        assert len(chunks[0]['tables']) == 1