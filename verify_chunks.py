"""
Verify that chunking is working
"""
import os
import sys
import django

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')

django.setup()

from documents.models import Document, ProcessingLog
from pathlib import Path
from django.conf import settings
import json

print("\n" + "="*60)
print("  PHASE 3 CHUNKING VERIFICATION")
print("="*60)

# Get all documents
documents = Document.objects.all()

print(f"\nTotal Documents: {documents.count()}")

# Check which have chunks
docs_with_chunks = documents.filter(total_chunks__isnull=False)
docs_without_chunks = documents.filter(total_chunks__isnull=True)

print(f"Documents with chunks: {docs_with_chunks.count()}")
print(f"Documents without chunks: {docs_without_chunks.count()}")

# Show details
if docs_with_chunks.exists():
    print("\n" + "-"*60)
    print("Documents with Chunks:")
    print("-"*60)
    
    for doc in docs_with_chunks:
        print(f"\n  📄 {doc.filename}")
        print(f"     KB: {doc.knowledge_base.display_name}")
        print(f"     Status: {doc.status}")
        print(f"     Total Chunks: {doc.total_chunks}")
        
        # Check if chunks file exists
        chunks_file = Path(settings.MEDIA_ROOT) / 'chunks' / f'doc_{doc.id}_chunks.json'
        if chunks_file.exists():
            print(f"     Chunks File: ✅ {chunks_file.name}")
            
            # Load and show sample chunk
            with open(chunks_file, 'r', encoding='utf-8') as f:
                chunks = json.load(f)
            
            if chunks:
                sample = chunks[0]
                print(f"\n     Sample Chunk:")
                print(f"       Text: {sample['text'][:100]}...")
                print(f"       Page: {sample.get('page_number')}")
                print(f"       Tokens: {sample.get('token_count')}")
                print(f"       Has Images: {len(sample.get('images', [])) > 0}")
                print(f"       Has Links: {len(sample.get('links', [])) > 0}")
        else:
            print(f"     Chunks File: ❌ NOT FOUND")

# Check chunking logs
chunking_logs = ProcessingLog.objects.filter(stage='chunking')
print(f"\n{'='*60}")
print(f"Chunking Logs: {chunking_logs.count()}")

for log in chunking_logs:
    status_emoji = "✅" if log.status == 'completed' else "❌"
    print(f"  {status_emoji} {log.document.filename}: {log.message}")

# Summary
print(f"\n{'='*60}")
if docs_with_chunks.count() > 0:
    print("✅ PHASE 3 CHUNKING IS WORKING!")
else:
    print("⚠️  NO CHUNKS FOUND - Run reprocessing first")
print("="*60 + "\n")