from django.core.management.base import BaseCommand
from documents.models import Document
from documents.tasks import process_document_task


class Command(BaseCommand):
    help = 'Reprocess documents to add chunking'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Reprocess all documents, including failed ones',
        )

    def handle(self, *args, **options):
        self.stdout.write("\n" + "="*60)
        self.stdout.write("  REPROCESSING DOCUMENTS FOR CHUNKING")
        self.stdout.write("="*60 + "\n")
        
        # Get documents to reprocess
        if options['force']:
            # Get ALL documents (completed or failed)
            documents = Document.objects.filter(
                status__in=['completed', 'failed']
            )
            self.stdout.write(f"Force mode: resetting all documents...")
            
            # Reset them all
            for doc in documents:
                doc.total_chunks = None
                doc.status = 'completed'  # Reset to completed
                doc.error_message = ''    # Clear error
                doc.save()
        else:
            # Only get completed documents without chunks
            documents = Document.objects.filter(
                status='completed',
                total_chunks__isnull=True
            )
        
        self.stdout.write(f"Found {documents.count()} documents to reprocess\n")
        
        if documents.count() == 0:
            self.stdout.write(self.style.WARNING("No documents to reprocess!"))
            self.stdout.write("\nTry:")
            self.stdout.write("  python manage.py reprocess_chunks --force\n")
            return
        
        for doc in documents:
            self.stdout.write(f"  ⏳ Reprocessing: {doc.filename}")
            doc.status = 'processing'
            doc.save()
            process_document_task.delay(str(doc.id))
            self.stdout.write(f"     ✓ Queued for processing")
        
        self.stdout.write("\n" + "="*60)
        self.stdout.write(self.style.SUCCESS(f'✅ {documents.count()} documents queued for reprocessing'))
        self.stdout.write("="*60 + "\n")
        self.stdout.write("Make sure Celery is running, then check:")
        self.stdout.write("  python verify_chunks.py\n")