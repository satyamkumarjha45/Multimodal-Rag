"""
Vectorize all documents that have chunks
"""
from django.core.management.base import BaseCommand
from documents.models import Document
from documents.services.vector_processor import VectorProcessor
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Vectorize all documents with chunks'

    def handle(self, *args, **options):
        self.stdout.write("\n" + "="*60)
        self.stdout.write("  VECTORIZING ALL DOCUMENTS")
        self.stdout.write("="*60 + "\n")
        
        # Get documents with chunks
        documents = Document.objects.filter(
            status='completed',
            total_chunks__isnull=False
        )
        
        self.stdout.write(f"Found {documents.count()} documents with chunks\n")
        
        success_count = 0
        error_count = 0
        total_vectors = 0
        
        for doc in documents:
            self.stdout.write(f"  ⏳ Vectorizing: {doc.filename} ({doc.total_chunks} chunks)")
            
            try:
                processor = VectorProcessor(str(doc.id))
                vectors = processor.process()
                self.stdout.write(f"     ✓ Created {vectors} vectors")
                success_count += 1
                total_vectors += vectors
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"     ✗ Error: {e}"))
                error_count += 1
        
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS(f"✅ Success: {success_count} documents"))
        self.stdout.write(f"   Total vectors: {total_vectors}")
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f"❌ Errors: {error_count}"))
        self.stdout.write("="*60 + "\n")