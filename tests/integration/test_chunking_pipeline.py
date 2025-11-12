# tests/integration/test_chunking_pipeline.py

import pytest
from documents.models import Document
from documents.tasks import process_document_task
from documents.services.chunk_processor import DocumentChunkProcessor
import json

class TestChunkingPipeline:
    
    @pytest.mark.django_db
    def test_chunk_simple_document(self, simple_pdf):
        """Test chunking a simple text document."""
        
        # Upload document
        doc = Document.objects.create(
            filename='simple.pdf',
            file=simple_pdf,
            status='uploaded'
        )
        
        # Process
        process_document_task(str(doc.id))
        
        # Load chunks
        chunks_file = f'media/chunks/doc_{doc.id}_chunks.json'
        with open(chunks_file) as f:
            chunks = json.load(f)
        
        # Assertions
        assert len(chunks) > 0
        assert all('chunk_id' in c for c in chunks)
        assert all('text' in c for c in chunks)
        assert all('document_id' in c for c in chunks)
        
        # Check chunk numbering
        for idx, chunk in enumerate(chunks):
            assert chunk['chunk_index'] == idx
        
        assert chunks[0]['total_chunks'] == len(chunks)
    
    @pytest.mark.django_db
    def test_chunk_document_with_images(self, doc_with_images):
        """Test that images are assigned to chunks."""
        
        # Process document
        process_document_task(str(doc_with_images.id))
        
        # Load chunks
        with open(f'media/chunks/doc_{doc_with_images.id}_chunks.json') as f:
            chunks = json.load(f)
        
        # Check that at least one chunk has images
        chunks_with_images = [c for c in chunks if c.get('has_images')]
        assert len(chunks_with_images) > 0
        
        # Check image structure
        for chunk in chunks_with_images:
            assert 'images' in chunk
            assert len(chunk['images']) > 0
            
            for img in chunk['images']:
                assert 'url' in img
                assert 'description' in img
    
    @pytest.mark.django_db
    def test_chunk_document_with_tables(self, doc_with_tables):
        """Test that tables are preserved in chunks."""
        
        process_document_task(str(doc_with_tables.id))
        
        with open(f'media/chunks/doc_{doc_with_tables.id}_chunks.json') as f:
            chunks = json.load(f)
        
        # Find table chunks
        table_chunks = [c for c in chunks if c.get('has_tables')]
        assert len(table_chunks) > 0
        
        # Check table structure
        for chunk in table_chunks:
            assert 'tables' in chunk
            table = chunk['tables'][0]
            assert 'markdown' in table
            assert 'summary' in table
    
    @pytest.mark.django_db
    def test_chunk_overlap(self, long_document):
        """Test that chunks have proper overlap."""
        
        process_document_task(str(long_document.id))
        
        with open(f'media/chunks/doc_{long_document.id}_chunks.json') as f:
            chunks = json.load(f)
        
        if len(chunks) > 1:
            # Check for content overlap between consecutive chunks
            for i in range(len(chunks) - 1):
                chunk1_text = chunks[i]['text']
                chunk2_text = chunks[i+1]['text']
                
                # Last 50 chars of chunk1 should share words with first 50 chars of chunk2
                chunk1_end = set(chunk1_text[-50:].split())
                chunk2_start = set(chunk2_text[:50].split())
                
                overlap = chunk1_end & chunk2_start
                assert len(overlap) > 0, "Chunks should have overlapping content"
    
    @pytest.mark.django_db
    def test_chunk_hierarchy(self, structured_document):
        """Test that section hierarchy is preserved."""
        
        process_document_task(str(structured_document.id))
        
        with open(f'media/chunks/doc_{structured_document.id}_chunks.json') as f:
            chunks = json.load(f)
        
        # Check that chunks have section info
        chunks_with_sections = [c for c in chunks if c.get('section_heading')]
        assert len(chunks_with_sections) > 0
        
        # Check section path structure
        for chunk in chunks_with_sections:
            assert 'section_path' in chunk
            assert isinstance(chunk['section_path'], list)