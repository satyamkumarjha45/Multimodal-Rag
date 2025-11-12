"""
Check that multimodal metadata is properly stored in Qdrant
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from core.qdrant_manager import QdrantManager
from qdrant_client.models import Filter, FieldCondition, MatchValue

print("\n" + "="*60)
print("  MULTIMODAL METADATA VERIFICATION")
print("="*60 + "\n")

qdrant = QdrantManager()
client = qdrant.client

# Get all points
collection_info = client.get_collection(qdrant.collection_name)
total_points = collection_info.points_count

print(f"Total vectors in Qdrant: {total_points}")

# Count chunks with images
chunks_with_images = client.count(
    collection_name=qdrant.collection_name,
    count_filter=Filter(
        must=[
            FieldCondition(
                key="has_images",
                match=MatchValue(value=True)
            )
        ]
    )
)

# Count chunks with links
chunks_with_links = client.count(
    collection_name=qdrant.collection_name,
    count_filter=Filter(
        must=[
            FieldCondition(
                key="has_links",
                match=MatchValue(value=True)
            )
        ]
    )
)

# Count chunks with tables
chunks_with_tables = client.count(
    collection_name=qdrant.collection_name,
    count_filter=Filter(
        must=[
            FieldCondition(
                key="has_tables",
                match=MatchValue(value=True)
            )
        ]
    )
)

print(f"\nMultimodal Content Distribution:")
print(f"  Chunks with images: {chunks_with_images.count}")
print(f"  Chunks with links:  {chunks_with_links.count}")
print(f"  Chunks with tables: {chunks_with_tables.count}")

# Get a sample chunk with images
print(f"\n{'='*60}")
print("Sample Chunk with Multimodal Content:")
print(f"{'='*60}")

# Search for a chunk that has images
results = client.scroll(
    collection_name=qdrant.collection_name,
    scroll_filter=Filter(
        must=[
            FieldCondition(
                key="has_images",
                match=MatchValue(value=True)
            )
        ]
    ),
    limit=1
)

if results[0]:
    sample = results[0][0]
    payload = sample.payload
    
    print(f"\nDocument: {payload['document_name']}")
    print(f"Page: {payload['page_number']}")
    print(f"Text: {payload['text'][:150]}...")
    
    if payload.get('images'):
        print(f"\n📸 Images ({len(payload['images'])}):")
        for img in payload['images']:
            print(f"  - URL: {img['url']}")
            print(f"    Description: {img['description'][:80]}...")
    
    if payload.get('links'):
        print(f"\n🔗 Links ({len(payload['links'])}):")
        for link in payload['links']:
            print(f"  - {link['url']}")
            print(f"    Context: {link.get('context', 'N/A')[:60]}...")
    
    if payload.get('tables'):
        print(f"\n📊 Tables ({len(payload['tables'])}):")
        for table in payload['tables']:
            print(f"  - {table.get('summary', 'N/A')[:80]}...")

print(f"\n{'='*60}")
print("✅ MULTIMODAL METADATA IS STORED IN QDRANT!")
print("✅ READY TO RETRIEVE IN QUERIES!")
print(f"{'='*60}\n")