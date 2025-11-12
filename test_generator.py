"""
Test the response generator service
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from query.services.retriever import ChunkRetriever
from query.services.context_builder import ContextBuilder
from query.services.generator import ResponseGenerator

print("\n" + "="*70)
print("  TESTING RESPONSE GENERATOR")
print("="*70 + "\n")

# Step 1: Retrieve chunks
print("Step 1: Retrieving relevant chunks...")
retriever = ChunkRetriever()
question = "What is agentic AI?"

chunks, retrieval_timings = retriever.retrieve(question, top_k=5)
print(f"✓ Retrieved {len(chunks)} chunks\n")

# Step 2: Build context
print("Step 2: Building context...")
context_builder = ContextBuilder()
context = context_builder.build_context(chunks)
print(f"✓ {context_builder.get_context_summary(context)}\n")

# Step 3: Generate answer
print("Step 3: Generating answer with Gemini Flash...")
generator = ResponseGenerator()
answer, generation_time = generator.generate_answer(question, context)

print(f"{'='*70}")
print("COMPLETE RESPONSE:")
print(f"{'='*70}\n")

print(f"Question: {question}\n")
print(f"Answer:\n{answer}\n")

print(f"{'='*70}")
print("RESPONSE METADATA:")
print(f"{'='*70}")
print(f"  Generation time: {generation_time}ms")
print(f"  Answer length: {len(answer)} characters")
print(f"  Chunks used: {len(chunks)}")
print(f"  Images available: {len(context['images'])}")
print(f"  Links available: {len(context['links'])}")
print(f"  Tables available: {len(context['tables'])}")

print(f"\n{'='*70}")
print("✅ RESPONSE GENERATOR WORKING!")
print(f"{'='*70}\n")