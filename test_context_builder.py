"""
Test the context builder service
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from query.services.retriever import ChunkRetriever
from query.services.context_builder import ContextBuilder

print("\n" + "="*60)
print("  TESTING CONTEXT BUILDER")
print("="*60 + "\n")

# Step 1: Retrieve chunks
retriever = ChunkRetriever()
question = "What is agentic AI?"

print(f"Question: '{question}'")
print("Retrieving chunks...\n")

chunks, _ = retriever.retrieve(question, top_k=5)

# Step 2: Build context
context_builder = ContextBuilder()
context = context_builder.build_context(chunks)

print(f"{'='*60}")
print("CONTEXT BUILT:")
print(f"{'='*60}\n")

# Show summary
print(context_builder.get_context_summary(context))

# Show text context (first 500 chars)
print(f"\n{'='*60}")
print("Text Context (preview):")
print(f"{'='*60}")
print(context['text'][:500] + "...\n")

# Show images
if context['images']:
    print(f"{'='*60}")
    print(f"Images ({len(context['images'])}):")
    print(f"{'='*60}")
    for idx, img in enumerate(context['images'], 1):
        print(f"{idx}. {img['url']}")
        print(f"   From: {img['from_document']}, Page {img['page_number']}")
        print(f"   Description: {img['description'][:80]}...")
        print()

# Show links
if context['links']:
    print(f"{'='*60}")
    print(f"Links ({len(context['links'])}):")
    print(f"{'='*60}")
    for idx, link in enumerate(context['links'], 1):
        print(f"{idx}. {link['url']}")
        print(f"   Text: {link['anchor_text']}")
        print(f"   From: {link['from_document']}")
        print()

# Show tables
if context['tables']:
    print(f"{'='*60}")
    print(f"Tables ({len(context['tables'])}):")
    print(f"{'='*60}")
    for idx, table in enumerate(context['tables'], 1):
        print(f"{idx}. {table['summary']}")
        print(f"   From: {table['from_document']}, Page {table['page_number']}")
        print()

# Show sources
print(f"{'='*60}")
print(f"Sources ({len(context['sources'])}):")
print(f"{'='*60}")
for idx, src in enumerate(context['sources'], 1):
    print(f"{idx}. {src['document_name']} (Page {src['page_number']})")
    print(f"   Score: {src['relevance_score']}, KB: {src['knowledge_base']}")
    print()

print(f"{'='*60}")
print("✅ CONTEXT BUILDER WORKING!")
print(f"{'='*60}\n")