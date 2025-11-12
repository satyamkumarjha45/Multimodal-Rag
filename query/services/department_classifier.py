"""
Department Classifier using Gemini API
Classifies user questions to appropriate Knowledge Base
"""
import google.generativeai as genai
from django.conf import settings
from documents.models import KnowledgeBase
import logging
import time

logger = logging.getLogger(__name__)


class DepartmentClassifier:
    """
    Uses Gemini API to classify which Knowledge Base a question belongs to
    
    Works with your KB structure:
    - name: Internal name (e.g., "Cardiology")
    - display_name: User-friendly name
    - code: Short code (e.g., "CARDIO")
    - description: What the KB contains
    """
    
    def __init__(self):
        """Initialize Gemini model"""
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        logger.info("DepartmentClassifier initialized with Gemini")
    
    def classify_department(self, question: str) -> dict:
        """
        Classify which Knowledge Base the question belongs to
        
        Args:
            question: User's question
            
        Returns:
            dict: {
                'kb_id': str (UUID),
                'kb_name': str (display_name),
                'kb_code': str (e.g., 'CARDIO'),
                'confidence': str ('high', 'medium', 'low'),
                'reasoning': str (explanation),
                'classification_time_ms': int
            }
            Or None if classification fails
        """
        start_time = time.time()
        
        try:
            # Get all active knowledge bases
            available_kbs = KnowledgeBase.objects.filter(is_active=True)
            
            if not available_kbs.exists():
                logger.warning("⚠️  No active knowledge bases found")
                return None
            
            logger.info(f"🔍 Classifying across {available_kbs.count()} knowledge bases")
            
            # Build KB mapping
            kb_mapping = {}
            for kb in available_kbs:
                kb_mapping[kb.code] = {
                    'id': str(kb.id),
                    'name': kb.name,
                    'display_name': kb.display_name,
                    'code': kb.code,
                    'description': kb.description or f"{kb.display_name} knowledge base"
                }
            
            # Create classification prompt
            prompt = self._build_classification_prompt(question, kb_mapping)
            
            # Call Gemini API
            logger.info("🤖 Calling Gemini API for classification...")
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            
            logger.info(f"🤖 Gemini response:\n{result_text}")
            
            # Parse the response
            classification = self._parse_classification(result_text, kb_mapping)
            
            # Add timing
            classification_time = int((time.time() - start_time) * 1000)
            classification['classification_time_ms'] = classification_time
            
            logger.info(
                f"✅ Classified to: {classification['kb_name']} "
                f"(Code: {classification['kb_code']}, "
                f"Confidence: {classification['confidence']}) "
                f"in {classification_time}ms"
            )
            
            return classification
            
        except Exception as e:
            logger.error(f"❌ Error in department classification: {e}", exc_info=True)
            return None
    
    def _build_classification_prompt(self, question: str, kb_mapping: dict) -> str:
        """
        Build the Gemini classification prompt
        
        Args:
            question: User's question
            kb_mapping: Dict of KB code -> KB info
            
        Returns:
            Formatted prompt string
        """
        # Build list of available KBs
        kb_list = []
        for code, info in kb_mapping.items():
            kb_list.append(
                f"  • [{code}] {info['display_name']}\n"
                f"    Description: {info['description']}"
            )
        
        kb_list_str = "\n".join(kb_list)
        
        prompt = f"""You are an intelligent knowledge base classifier for a medical/hospital RAG system.

Your task: Determine which knowledge base is most relevant to answer the user's question.

Available Knowledge Bases:
{kb_list_str}

User Question: "{question}"

Instructions:
1. Analyze the question carefully
2. Determine which knowledge base is most relevant
3. Respond in this EXACT format:

KB_CODE: [exact code from list above, e.g., CARDIO]
CONFIDENCE: [high/medium/low]
REASONING: [one sentence explaining why this KB is most relevant]

Example Response:
KB_CODE: CARDIO
CONFIDENCE: high
REASONING: Question asks about heart procedures which is covered in Cardiology knowledge base.

Now classify the user's question:"""
        
        return prompt
    
    def _parse_classification(self, response_text: str, kb_mapping: dict) -> dict:
        """
        Parse Gemini's response and match to a KB
        
        Args:
            response_text: Raw text from Gemini
            kb_mapping: Dict of KB code -> KB info
            
        Returns:
            Classification result dict
        """
        lines = response_text.strip().split('\n')
        
        kb_code = None
        confidence = 'medium'
        reasoning = ""
        
        # Parse the structured response
        for line in lines:
            line = line.strip()
            
            if line.startswith('KB_CODE:'):
                kb_code = line.replace('KB_CODE:', '').strip()
            elif line.startswith('CONFIDENCE:'):
                confidence = line.replace('CONFIDENCE:', '').strip().lower()
            elif line.startswith('REASONING:'):
                reasoning = line.replace('REASONING:', '').strip()
        
        logger.info(f"📋 Parsed: KB_CODE={kb_code}, CONFIDENCE={confidence}")
        
        # Find exact match by code
        if kb_code and kb_code in kb_mapping:
            kb_info = kb_mapping[kb_code]
            return {
                'kb_id': kb_info['id'],
                'kb_name': kb_info['display_name'],
                'kb_code': kb_info['code'],
                'confidence': confidence,
                'reasoning': reasoning or f"Matched to {kb_info['display_name']}"
            }
        
        # Fuzzy match: try to find KB code in response
        logger.warning(f"⚠️  No exact match for '{kb_code}', trying fuzzy matching...")
        
        for code, kb_info in kb_mapping.items():
            # Check if code or name appears in response
            if code.lower() in response_text.lower() or \
               kb_info['name'].lower() in response_text.lower():
                logger.info(f"✓ Fuzzy matched to: {kb_info['display_name']}")
                return {
                    'kb_id': kb_info['id'],
                    'kb_name': kb_info['display_name'],
                    'kb_code': kb_info['code'],
                    'confidence': 'low',
                    'reasoning': reasoning or f"Fuzzy matched to {kb_info['display_name']}"
                }
        
        # Final fallback: return first active KB
        logger.warning("⚠️  No match found, using first KB as fallback")
        first_code = list(kb_mapping.keys())[0]
        first_kb = kb_mapping[first_code]
        
        return {
            'kb_id': first_kb['id'],
            'kb_name': first_kb['display_name'],
            'kb_code': first_kb['code'],
            'confidence': 'low',
            'reasoning': f"No clear match, defaulting to {first_kb['display_name']}"
        }
    
    def get_kb_summary(self) -> dict:
        """
        Get summary of all available knowledge bases
        
        Returns:
            Dict with KB statistics
        """
        kbs = KnowledgeBase.objects.filter(is_active=True)
        
        return {
            'total_kbs': kbs.count(),
            'kbs': [
                {
                    'id': str(kb.id),
                    'code': kb.code,
                    'name': kb.display_name,
                    'documents': kb.total_documents,
                    'chunks': kb.total_chunks
                }
                for kb in kbs
            ]
        }