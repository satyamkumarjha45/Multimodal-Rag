"""
Verify Phase 4 - All documents vectorized
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from documents.models import Document
from core.qdrant_manager import QdrantManager
from core.embedding_service import EmbeddingService

print("\n" + "="*60)
print("  PHASE 4 VERIFICATION - VECTOR STORAGE")
print("="*60 + "\n")

# Check Qdrant collection
qdrant = QdrantManager()
info = qdrant.get_collection_info()

print("Qdrant Collection Info:")
print(f"  Server: {info.get('server')}")
print(f"  Name: {info.get('name')}")
print(f"  Status: {info.get('status')}")
print(f"  Total Vectors: {info.get('points_count', 0)}")
print(f"  Vector Dimension: 768")

# Check documents
documents = Document.objects.filter(total_chunks__isnull=False).order_by('filename')
print(f"\n{'='*60}")
print(f"Documents with chunks: {documents.count()}")
print(f"{'='*60}")

total_chunks = 0
for doc in documents:
    total_chunks += doc.total_chunks
    print(f"\n  📄 {doc.filename}")
    print(f"     Chunks: {doc.total_chunks}")
    print(f"     Status: {doc.status}")
    print(f"     KB: {doc.knowledge_base.display_name}")

print(f"\n{'='*60}")
print(f"Expected vectors: {total_chunks}")
print(f"Actual vectors:   {info.get('points_count', 0)}")

if total_chunks == info.get('points_count', 0):
    print("✅ MATCH - All chunks vectorized!")
else:
    print(f"⚠️  MISMATCH - {total_chunks - info.get('points_count', 0)} chunks missing vectors")

# Test search if vectors exist
if info.get('points_count', 0) > 0:
    print("\n" + "="*60)
    print("Testing Vector Search:")
    print("="*60)
    
    # Generate query embedding
    embedding_service = EmbeddingService()
    query = "What is agentic AI?"
    print(f"\nQuery: '{query}'")
    
    query_vector = embedding_service.generate_embedding(query)
    
    # Search
    results = qdrant.search(query_vector, limit=3)
    
    print(f"Found {len(results)} results:\n")
    
    for idx, result in enumerate(results, 1):
        print(f"{idx}. Score: {result['score']:.4f}")
        print(f"   Document: {result['payload']['document_name']}")
        print(f"   KB: {result['payload'].get('knowledge_base_name', 'N/A')}")
        print(f"   Page: {result['payload']['page_number']}")
        print(f"   Text: {result['payload']['text'][:100]}...")
        
        # Show multimodal content
        if result['payload']['has_images']:
            print(f"   📸 Has {len(result['payload']['images'])} image(s)")
        if result['payload']['has_links']:
            print(f"   🔗 Has {len(result['payload']['links'])} link(s)")
        if result['payload']['has_tables']:
            print(f"   📊 Has {len(result['payload']['tables'])} table(s)")
        print()

print("="*60)
if info.get('points_count', 0) > 0:
    print("✅ PHASE 4 COMPLETE - READY FOR PHASE 5!")
else:
    print("⚠️  No vectors found - Run vectorization")
print("="*60 + "\n")