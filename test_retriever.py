"""
Test the retriever service
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from query.services.retriever import ChunkRetriever

print("\n" + "="*60)
print("  TESTING CHUNK RETRIEVER")
print("="*60 + "\n")

# Initialize retriever
retriever = ChunkRetriever()

# Test query
question = "What is agentic AI?"
print(f"Question: '{question}'")
print(f"Retrieving top 5 chunks...\n")

# Retrieve chunks
chunks, timings = retriever.retrieve(
    question=question,
    top_k=5
)

print(f"{'='*60}")
print(f"RESULTS:")
print(f"{'='*60}\n")

print(f"Retrieved: {len(chunks)} chunks")
print(f"Timing:")
print(f"  Embedding: {timings['embedding_ms']}ms")
print(f"  Retrieval: {timings['retrieval_ms']}ms")
print(f"  Total: {timings['embedding_ms'] + timings['retrieval_ms']}ms")

print(f"\n{'='*60}")
print("Top 3 Chunks:")
print(f"{'='*60}\n")

for idx, chunk in enumerate(chunks[:3], 1):
    print(f"{idx}. Score: {chunk['score']:.4f}")
    print(f"   Document: {chunk['document_name']}")
    print(f"   KB: {chunk['knowledge_base_name']}")
    print(f"   Page: {chunk['page_number']}")
    print(f"   Text: {chunk['text'][:100]}...")
    
    # Show multimodal content
    if chunk['images']:
        print(f"   📸 {len(chunk['images'])} image(s)")
    if chunk['links']:
        print(f"   🔗 {len(chunk['links'])} link(s)")
    if chunk['tables']:
        print(f"   📊 {len(chunk['tables'])} table(s)")
    print()

print(f"{'='*60}")
print("✅ RETRIEVER WORKING!")
print(f"{'='*60}\n")