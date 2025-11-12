"""
Reprocess documents to add chunking
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag.settings')
django.setup()

from documents.models import Document
from documents.tasks import process_document_task

print("\n" + "="*60)
print("  REPROCESSING DOCUMENTS FOR CHUNKING")
print("="*60)

# Get all completed documents without chunks
documents = Document.objects.filter(
    status='completed',
    total_chunks__isnull=True
)

print(f"\nFound {documents.count()} documents to reprocess\n")

for doc in documents:
    print(f"  ⏳ Reprocessing: {doc.filename}")
    
    # Reset status
    doc.status = 'processing'
    doc.save()
    
    # Trigger reprocessing
    process_document_task.delay(str(doc.id))
    print(f"     ✓ Queued for processing")

print(f"\n{'='*60}")
print(f"✅ {documents.count()} documents queued for reprocessing")
print(f"{'='*60}\n")
print("Wait a few minutes, then check:")
print("  python verify_chunks.py")
print()