import requests
import json

API_URL = "http://localhost:8000/api/query/ask/"

tests = [
    ("What are the symptoms of heart disease?", "CARDIO"),
    ("What causes migraines?", "NEURO"),
    ("How to treat knee pain?", "ORTHO"),
    ("Explain how transformers work in AI", "GENAI"),
    ("How do AI agents make decisions?", "AGENTIC"),
]

print("\n" + "="*90)
print("🧪 TESTING COMPLETE RAG SYSTEM - ALL DEPARTMENTS")
print("="*90 + "\n")

for question, expected_kb in tests:
    print(f"Testing: {question[:50]:52}", end=" ")
    
    try:
        response = requests.post(
            API_URL,
            json={"question": question, "auto_classify": True, "top_k": 5},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Get results
            auto = data.get('auto_classification', {})
            detected_kb = auto.get('kb_code', 'NONE')
            confidence = auto.get('confidence', 'N/A')
            chunks = data.get('chunks_retrieved', 0)
            answer_len = len(data.get('answer', ''))
            time_ms = data.get('response_time_ms', 0)
            
            # Check success
            kb_match = detected_kb == expected_kb
            has_chunks = chunks > 0
            has_answer = answer_len > 50
            
            if kb_match and has_chunks and has_answer:
                print(f"✅ {detected_kb:8} | {chunks} chunks | {answer_len:4} chars | {time_ms:4}ms")
            else:
                status = []
                if not kb_match:
                    status.append(f"KB:{detected_kb}!={expected_kb}")
                if not has_chunks:
                    status.append("No chunks")
                if not has_answer:
                    status.append("No answer")
                print(f"❌ {' | '.join(status)}")
        else:
            print(f"❌ HTTP {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {str(e)[:30]}")

print("\n" + "="*90 + "\n")