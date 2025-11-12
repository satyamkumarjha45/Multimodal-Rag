"""
Test the complete query API end-to-end (FULLY FIXED)
"""
import requests
import json

BASE_URL = "http://localhost:8000/api"

print("\n" + "="*70)
print("  COMPLETE API TEST")
print("="*70 + "\n")

# Test 1: List knowledge bases (FIXED)
print("Test 1: Getting knowledge bases...")
response = requests.get(f"{BASE_URL}/documents/kb/")

if response.status_code != 200:
    print(f"❌ Failed to get knowledge bases: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    exit(1)

kb_response = response.json()

# Handle paginated response
if 'results' in kb_response:
    kbs = kb_response['results']
    print(f"✓ Found {kb_response.get('count', len(kbs))} knowledge bases (showing {len(kbs)}):")
else:
    kbs = kb_response
    print(f"✓ Found {len(kbs)} knowledge bases:")

for kb in kbs:
    print(f"  - {kb['display_name']} ({kb['code']})")

# Test 2: Ask a question
print("\nTest 2: Asking a question...")

query_data = {
    "question": "What is agentic AI?",
    "top_k": 5
}

print(f"Question: {query_data['question']}")
print("Sending request...\n")

response = requests.post(
    f"{BASE_URL}/query/ask/",
    json=query_data,
    headers={'Content-Type': 'application/json'}
)

if response.status_code == 200:
    result = response.json()
    
    print("="*70)
    print("✅ QUERY SUCCESSFUL!")
    print("="*70 + "\n")
    
    print(f"Query ID: {result['query_id']}\n")
    
    print("ANSWER:")
    print("-" * 70)
    print(result['answer'])
    print("-" * 70 + "\n")
    
    print("METADATA:")
    print(f"  Response time: {result['response_time_ms']}ms")
    print(f"  Chunks retrieved: {result['chunks_retrieved']}")
    print(f"  KB searched: {result['knowledge_base_searched']}")
    
    # Show multimodal content counts
    print(f"\nMULTIMODAL CONTENT:")
    print(f"  📸 Images: {len(result['images'])}")
    print(f"  🔗 Links: {len(result['links'])}")
    print(f"  📊 Tables: {len(result['tables'])}")
    
    # Show images
    if result['images']:
        print(f"\nIMAGES:")
        for idx, img in enumerate(result['images'], 1):
            print(f"  {idx}. {img['url']}")
            print(f"     Page {img['page_number']}: {img['description'][:60]}...")
    
    # Show links
    if result['links']:
        print(f"\nLINKS:")
        for idx, link in enumerate(result['links'], 1):
            print(f"  {idx}. {link['url']}")
            if link.get('anchor_text'):
                print(f"     Text: {link['anchor_text']}")
    
    # Show tables
    if result['tables']:
        print(f"\nTABLES:")
        for idx, table in enumerate(result['tables'], 1):
            print(f"  {idx}. Page {table['page_number']}: {table['summary']}")
    
    # Show sources
    if result['sources']:
        print(f"\nSOURCES:")
        for idx, src in enumerate(result['sources'][:3], 1):
            print(f"  {idx}. {src['document_name']} (Page {src['page_number']})")
            print(f"     Relevance: {src['relevance_score']}, KB: {src['knowledge_base']}")
    
    # Warning if answer is too short
    if len(result['answer']) < 100:
        print(f"\n⚠️  WARNING: Answer is very short ({len(result['answer'])} chars)")
        print(f"   This might indicate chunks don't have enough content")
        print(f"   Check chunk content or reprocess documents")
    
    print("\n" + "="*70)
    print("🎉 COMPLETE MULTIMODAL RAG SYSTEM WORKING!")
    print("="*70 + "\n")

elif response.status_code == 404:
    print(f"❌ Query failed: No relevant information found")
    error = response.json()
    print(f"Message: {error.get('error')}")
    print(f"Suggestion: {error.get('suggestion', 'N/A')}")
    
else:
    print(f"❌ Query failed: {response.status_code}")
    try:
        error = response.json()
        print(f"Error: {error}")
    except:
        print(f"Response: {response.text[:500]}")

# Test 3: Get query history
print("\nTest 3: Checking query history...")
response = requests.get(f"{BASE_URL}/query/history/?limit=5")

if response.status_code == 200:
    history = response.json()
    print(f"✓ Found {history['total']} queries in history")
    if history['results']:
        print(f"  Latest query: '{history['results'][0]['question'][:50]}...'")
else:
    print(f"⚠️  Could not get history: {response.status_code}")

print("\n" + "="*70 + "\n")