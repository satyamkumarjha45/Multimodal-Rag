"""
Test that KB filtering works correctly
"""
import requests

BASE_URL = "http://localhost:8000/api"

print("\n" + "="*70)
print("  TESTING KNOWLEDGE BASE FILTERING")
print("="*70 + "\n")

# Step 1: Get all KBs
print("Step 1: Getting all knowledge bases...\n")
response = requests.get(f"{BASE_URL}/documents/kb/")
kb_data = response.json()

if 'results' in kb_data:
    kbs = kb_data['results']
else:
    kbs = kb_data

print(f"Found {len(kbs)} knowledge bases:")
for idx, kb in enumerate(kbs, 1):
    print(f"  {idx}. {kb['display_name']} (ID: {kb['id']})")

# Step 2: Query WITHOUT filter (search all KBs)
print("\n" + "="*70)
print("Step 2: Query WITHOUT KB filter (searches ALL departments)")
print("="*70 + "\n")

query_all = {
    "question": "What is agentic AI?",
    "top_k": 5
}

response = requests.post(
    f"{BASE_URL}/query/ask/",
    json=query_all
)

if response.status_code == 200:
    result = response.json()
    print(f"✓ Query successful")
    print(f"  Chunks retrieved: {result['chunks_retrieved']}")
    print(f"  KB searched: {result['knowledge_base_searched']}")
    
    print(f"\n  Sources from:")
    for src in result['sources'][:5]:
        print(f"    - {src['knowledge_base']}: {src['document_name']}")
else:
    print(f"✗ Query failed: {response.status_code}")

# Step 3: Query WITH filter (search specific KB)
print("\n" + "="*70)
print("Step 3: Query WITH KB filter (only 1 department)")
print("="*70 + "\n")

# Find "Agentic AI" KB
agentic_kb = next((kb for kb in kbs if 'Agentic' in kb['display_name']), None)

if agentic_kb:
    print(f"Filtering by: {agentic_kb['display_name']} ({agentic_kb['code']})")
    print(f"KB ID: {agentic_kb['id']}\n")
    
    query_filtered = {
        "question": "What is agentic AI?",
        "knowledge_base_id": agentic_kb['id'],
        "top_k": 5
    }
    
    response = requests.post(
        f"{BASE_URL}/query/ask/",
        json=query_filtered
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Query successful")
        print(f"  Chunks retrieved: {result['chunks_retrieved']}")
        print(f"  KB searched: {result['knowledge_base_searched']}")
        
        print(f"\n  Sources from:")
        unique_kbs = set()
        for src in result['sources']:
            print(f"    - {src['knowledge_base']}: {src['document_name']}")
            unique_kbs.add(src['knowledge_base'])
        
        print(f"\n  Total unique KBs in results: {len(unique_kbs)}")
        
        if len(unique_kbs) == 1 and agentic_kb['display_name'] in unique_kbs:
            print(f"\n  ✅ FILTERING WORKS! Only results from '{agentic_kb['display_name']}'")
        else:
            print(f"\n  ⚠️  WARNING: Results from multiple KBs!")
    else:
        print(f"✗ Query failed: {response.status_code}")
else:
    print("Could not find Agentic AI KB")

# Step 4: Try another KB
print("\n" + "="*70)
print("Step 4: Query different KB (e.g., Cardiology)")
print("="*70 + "\n")

cardio_kb = next((kb for kb in kbs if 'Cardio' in kb['display_name']), None)

if cardio_kb:
    print(f"Filtering by: {cardio_kb['display_name']} ({cardio_kb['code']})")
    
    query_cardio = {
        "question": "What is cardiology?",
        "knowledge_base_id": cardio_kb['id'],
        "top_k": 5
    }
    
    response = requests.post(
        f"{BASE_URL}/query/ask/",
        json=query_cardio
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Query successful")
        print(f"  KB searched: {result['knowledge_base_searched']}")
        
        print(f"\n  Sources from:")
        for src in result['sources'][:3]:
            print(f"    - {src['knowledge_base']}: {src['document_name']}")
    else:
        print(f"✗ Query failed: {response.status_code}")

print("\n" + "="*70)
print("✅ DEPARTMENT FILTERING TEST COMPLETE")
print("="*70 + "\n")