# Quick KB ID verification
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from core.qdrant_manager import QdrantManager

qdrant = QdrantManager()
client = qdrant.client

# Get one point
results = client.scroll(
    collection_name=qdrant.collection_name,
    limit=1
)

if results[0]:
    sample = results[0][0]
    payload = sample.payload
    
    print("\nChecking for KB fields:")
    print(f"  knowledge_base_id: {payload.get('knowledge_base_id', '❌ MISSING')}")
    print(f"  knowledge_base_name: {payload.get('knowledge_base_name', '❌ MISSING')}")
    
    if payload.get('knowledge_base_id'):
        print("\n✅ KB ID is present - Ready for Phase 5!")
    else:
        print("\n⚠️  KB ID missing - Need to add it before Phase 5")