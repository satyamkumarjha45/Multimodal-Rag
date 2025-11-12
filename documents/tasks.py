"""
Celery tasks for document processing
"""
from celery import shared_task
from django.utils import timezone
from django.conf import settings
from .models import Document, ProcessingLog
import logging
import time
import json
from pathlib import Path
from .services.vector_processor import VectorProcessor  # ADD THIS

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_document_task(self, document_id):
    """
    Background task to process a document
    
    Args:
        document_id: UUID of document to process
    """
    try:
        document = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        logger.error(f"Document {document_id} not found")
        return
    
    logger.info(f"Starting processing for document: {document.filename}")
    
    try:
        # Update status
        document.status = 'processing'
        document.save()
        
        # Process the document
        _process_document(document)
        
        # Mark as completed
        document.status = 'completed'
        document.processed_at = timezone.now()
        document.save()
        
        logger.info(f"Successfully processed document: {document.filename}")
        
    except Exception as e:
        logger.error(f"Error processing document {document.filename}: {e}")
        
        # Update error status
        document.status = 'failed'
        document.error_message = str(e)
        document.save()
        
        # Log the error
        ProcessingLog.objects.create(
            document=document,
            knowledge_base=document.knowledge_base,
            stage='processing',
            status='failed',
            message=str(e)
        )
        
        # Retry if not max retries
        raise self.retry(exc=e, countdown=60)


def _process_document(document):
    """
    Main document processing logic
    
    Args:
        document: Document instance
    """
    from .services.parser import DocumentParser, ElementClassifier
    from .services.link_extractor import LinkExtractor
    from .services.image_processor import ImageProcessor
    from .services.table_processor import TableProcessor
    from .services.chunk_processor import DocumentChunkProcessor
    
    # Stage 1: Parsing
    stage_start = time.time()
    _log_stage(document, 'parsing', 'started', 'Starting document parsing')
    
    try:
        parser = DocumentParser(document.file.path, document.file_type)
        elements = parser.parse()
        
        # Get page count
        page_count = ElementClassifier.get_page_count(elements)
        document.total_pages = page_count
        document.save()
        
        duration = time.time() - stage_start
        _log_stage(
            document, 'parsing', 'completed',
            f'Extracted {len(elements)} elements from {page_count} pages',
            duration
        )
        
    except Exception as e:
        _log_stage(document, 'parsing', 'failed', str(e))
        raise
    
    # Stage 2: Element Classification
    stage_start = time.time()
    _log_stage(document, 'classification', 'started', 'Classifying elements')
    
    try:
        classified = ElementClassifier.classify_elements(elements)
        
        duration = time.time() - stage_start
        _log_stage(
            document, 'classification', 'completed',
            f'Text: {len(classified["text"])}, Tables: {len(classified["tables"])}, '
            f'Images: {len(classified["images"])}, Titles: {len(classified["titles"])}',
            duration
        )
        
    except Exception as e:
        _log_stage(document, 'classification', 'failed', str(e))
        raise
    
    # Stage 3: Link Extraction
    stage_start = time.time()
    _log_stage(document, 'link_extraction', 'started', 'Extracting links')
    
    try:
        all_links = []
        
        # Extract links from all text elements
        for element, metadata in classified['text']:
            links = LinkExtractor.extract_links(element, metadata)
            all_links.extend(links)
        
        # Extract links from titles
        for element, metadata in classified['titles']:
            links = LinkExtractor.extract_links(element, metadata)
            all_links.extend(links)
        
        # Deduplicate
        unique_links = LinkExtractor.deduplicate_links(all_links)
        
        duration = time.time() - stage_start
        _log_stage(
            document, 'link_extraction', 'completed',
            f'Extracted {len(unique_links)} unique links',
            duration
        )
        
    except Exception as e:
        _log_stage(document, 'link_extraction', 'failed', str(e))
        raise
    
    # Stage 4: Image Processing
    stage_start = time.time()
    _log_stage(document, 'image_processing', 'started', 'Processing images with Gemini Vision')
    
    extracted_images = []
    try:
        image_files = parser.get_extracted_images()
        
        if image_files:
            image_processor = ImageProcessor()
            extracted_images = image_processor.process_images(
                image_files,
                document,
                document.knowledge_base
            )
            
            # Update KB image count
            document.knowledge_base.total_images += len(extracted_images)
            document.knowledge_base.save()
        
        duration = time.time() - stage_start
        _log_stage(
            document, 'image_processing', 'completed',
            f'Processed {len(extracted_images)} images with descriptions',
            duration
        )
        
    except Exception as e:
        _log_stage(document, 'image_processing', 'failed', str(e))
        # Don't raise - images are optional
    
    # Stage 5: Table Processing
    stage_start = time.time()
    _log_stage(document, 'table_processing', 'started', 'Processing tables with Gemini')
    
    processed_tables = []
    try:
        if classified['tables']:
            table_processor = TableProcessor()
            processed_tables = table_processor.process_tables(classified['tables'])
        
        duration = time.time() - stage_start
        _log_stage(
            document, 'table_processing', 'completed',
            f'Processed {len(processed_tables)} tables with summaries',
            duration
        )
        
    except Exception as e:
        _log_stage(document, 'table_processing', 'failed', str(e))
        # Don't raise - tables are optional
    
    # ============================================================================
    # Stage 6: Chunking (Phase 3)
    # ============================================================================
    stage_start = time.time()
    _log_stage(document, 'chunking', 'started', 'Chunking document with LangChain')
    
    try:
        chunk_processor = DocumentChunkProcessor(str(document.id))
        chunks = chunk_processor.process(
            classified=classified,
            images=extracted_images,
            tables=processed_tables,
            links=unique_links
        )
        
        # Save chunks to JSON file
        chunks_file = _save_chunks_to_json(document, chunks)
        
        # Update document with chunk count
        document.total_chunks = len(chunks)
        document.save()
        
        duration = time.time() - stage_start
        _log_stage(
            document, 'chunking', 'completed',
            f'Created {len(chunks)} chunks, saved to {Path(chunks_file).name}',
            duration
        )
        
    except Exception as e:
        _log_stage(document, 'chunking', 'failed', str(e))
        logger.error(f"Chunking failed for {document.filename}: {e}")
        raise


       # ============================================================================
    # Stage 7: Vectorization (NEW - Phase 4)
    # ============================================================================
    stage_start = time.time()
    _log_stage(document, 'vectorization', 'started', 'Generating embeddings and storing in Qdrant')
    
    try:
        vector_processor = VectorProcessor(str(document.id))
        vectors_created = vector_processor.process()
        
        duration = time.time() - stage_start
        _log_stage(
            document, 'vectorization', 'completed',
            f'Created and stored {vectors_created} vectors in Qdrant',
            duration
        )
        
    except Exception as e:
        _log_stage(document, 'vectorization', 'failed', str(e))
        logger.error(f"Vectorization failed for {document.filename}: {e}")
        raise
    
    # Cleanup temp files
    try:
        parser.cleanup()
    except:
        pass
    
    # Store processing summary
    _store_processing_summary(
        document, 
        classified, 
        unique_links, 
        extracted_images,
        processed_tables,
        chunks
    )


def _save_chunks_to_json(document, chunks):
    """
    Save chunks to JSON file for temporary storage.
    In Phase 4, these will be moved to Qdrant.
    
    Args:
        document: Document instance
        chunks: List of chunk dictionaries
    
    Returns:
        Path to saved chunks file
    """
    # Create chunks directory
    chunks_dir = Path(settings.MEDIA_ROOT) / 'chunks'
    chunks_dir.mkdir(exist_ok=True)
    
    # Create file path
    chunks_file = chunks_dir / f'doc_{document.id}_chunks.json'
    
    # Save chunks
    with open(chunks_file, 'w', encoding='utf-8') as f:
        json.dump(chunks, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved {len(chunks)} chunks to {chunks_file}")
    
    return str(chunks_file)


def _log_stage(document, stage, status, message, duration=None):
    """
    Log a processing stage
    
    Args:
        document: Document instance
        stage: Stage name
        status: 'started', 'completed', or 'failed'
        message: Log message
        duration: Duration in seconds (optional)
    """
    ProcessingLog.objects.create(
        document=document,
        knowledge_base=document.knowledge_base,
        stage=stage,
        status=status,
        message=message,
        duration_seconds=duration
    )
    
    logger.info(f"[{document.filename}] {stage}: {message}")


def _store_processing_summary(document, classified, links, images, tables, chunks):
    """
    Store processing summary for future phases
    
    Args:
        chunks: Phase 3 chunk data
    """
    summary = {
        'elements': {
            'text': len(classified['text']),
            'tables': len(classified['tables']),
            'images': len(classified['images']),
            'titles': len(classified['titles']),
            'lists': len(classified['lists']),
            'other': len(classified['other']),
        },
        'links': len(links),
        'processed_images': len(images),
        'processed_tables': len(tables),
        'chunks': len(chunks),
        'chunk_stats': _calculate_chunk_stats(chunks),
    }
    
    logger.info(f"Processing summary for {document.filename}: {summary}")
    
    # Store in processing log
    ProcessingLog.objects.create(
        document=document,
        knowledge_base=document.knowledge_base,
        stage='summary',
        status='completed',
        message=f"Summary: {summary}"
    )


def _calculate_chunk_stats(chunks):
    """
    Calculate statistics about chunks.
    
    Returns:
        Dictionary of chunk statistics
    """
    if not chunks:
        return {}
    
    token_counts = [c.get('token_count', 0) for c in chunks]
    char_counts = [c.get('char_count', 0) for c in chunks]
    
    return {
        'total': len(chunks),
        'with_links': sum(1 for c in chunks if len(c.get('links', [])) > 0),
        'with_images': sum(1 for c in chunks if len(c.get('images', [])) > 0),
        'with_tables': sum(1 for c in chunks if len(c.get('tables', [])) > 0),
        'avg_tokens': sum(token_counts) / len(token_counts) if token_counts else 0,
        'avg_chars': sum(char_counts) / len(char_counts) if char_counts else 0,
        'max_tokens': max(token_counts) if token_counts else 0,
        'min_tokens': min(token_counts) if token_counts else 0,
    }