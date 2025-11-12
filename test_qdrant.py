"""
Test connection to remote Qdrant server
"""
import os
from dotenv import load_dotenv

load_dotenv()

from qdrant_client import QdrantClient

# Connect to remote Qdrant
QDRANT_HOST = os.getenv('QDRANT_HOST', '172.16.154.39')
QDRANT_PORT = int(os.getenv('QDRANT_PORT', 6333))

print(f"\n{'='*60}")
print(f"  TESTING QDRANT CONNECTION")
print(f"{'='*60}\n")
print(f"Connecting to: {QDRANT_HOST}:{QDRANT_PORT}")

try:
    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    
    # Test connection
    collections = client.get_collections()
    
    print(f"✅ Connected to Qdrant successfully!")
    print(f"\nExisting collections: {len(collections.collections)}")
    
    if collections.collections:
        for collection in collections.collections:
            # Get detailed info for each collection
            print(f"\n  📦 {collection.name}")
            try:
                info = client.get_collection(collection.name)
                print(f"     Points: {info.points_count}")
                print(f"     Vectors: {info.vectors_count if hasattr(info, 'vectors_count') else 'N/A'}")
                print(f"     Status: {info.status}")
            except Exception as e:
                print(f"     Error getting details: {e}")
    else:
        print(f"\n  (No collections yet - ready to create)")
    
    print(f"\n{'='*60}")
    print(f"✅ QDRANT SERVER IS ACCESSIBLE")
    print(f"{'='*60}\n")
    
except Exception as e:
    print(f"❌ Connection failed: {e}")
    print(f"\nTroubleshooting:")
    print(f"  1. Check if Qdrant server is running at {QDRANT_HOST}:{QDRANT_PORT}")
    print(f"  2. Check firewall rules allow connection to port {QDRANT_PORT}")
    print(f"  3. Verify QDRANT_HOST and QDRANT_PORT in .env file")
    print(f"\n{'='*60}\n")