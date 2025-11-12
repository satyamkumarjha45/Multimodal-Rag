"""
Test embedding generation
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from core.embedding_service import EmbeddingService

print("\n" + "="*60)
print("  TESTING GEMINI EMBEDDINGS")
print("="*60 + "\n")

# Initialize service
embedding_service = EmbeddingService()

# Test single embedding
test_text = "Cardiology is the study of the heart and cardiovascular system."
print(f"Test text: {test_text}\n")
print("Generating embedding...")

try:
    embedding = embedding_service.generate_embedding(test_text)
    
    print(f"✅ Embedding generated!")
    print(f"   Dimension: {len(embedding)}")
    print(f"   First 5 values: {[round(v, 4) for v in embedding[:5]]}")
    print(f"   Vector type: {type(embedding)}")
    
    # Test batch
    test_texts = [
        "The heart pumps blood through the body.",
        "Cardiology focuses on heart diseases.",
        "Cardiac arrest is a medical emergency."
    ]
    
    print(f"\nGenerating batch of {len(test_texts)} embeddings...")
    embeddings = embedding_service.generate_embeddings_batch(test_texts)
    
    print(f"✅ Batch embeddings generated!")
    print(f"   Count: {len(embeddings)}")
    print(f"   Each dimension: {len(embeddings[0])}")
    
    print("\n" + "="*60)
    print("✅ EMBEDDING SERVICE WORKING!")
    print("="*60 + "\n")
    
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nCheck:")
    print("  - GEMINI_API_KEY is set in .env")
    print("  - langchain-google-genai is installed")
    print("  - Internet connection is working")
    print()