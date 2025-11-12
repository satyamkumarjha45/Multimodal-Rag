"""
Response generation using Gemini Flash
"""
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate
from django.conf import settings
from typing import Dict, Any
import logging
import time

logger = logging.getLogger(__name__)


class ResponseGenerator:
    """Generate responses using Gemini Flash with multimodal context"""
    
    def __init__(self):
        """Initialize Gemini Flash"""
        logger.info("Initializing Gemini Flash for response generation")
        
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.3,
            max_output_tokens=1024,
            top_p=0.8
        )
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", self._get_system_prompt()),
            ("human", "{question}\n\n{context}")
        ])
        
        logger.info("✅ Gemini Flash initialized")
    
    def generate_answer(
        self,
        question: str,
        context: Dict[str, Any]
    ) -> tuple[str, int, bool]:
        """
        Generate answer using context
        
        Returns:
            Tuple of (answer, generation_time_ms, has_answer)
        """
        logger.info(f"Generating answer for: '{question[:60]}...'")
        
        context_str = self._format_context_for_llm(context)
        
        chain = self.prompt | self.llm
        
        start_time = time.time()
        
        try:
            response = chain.invoke({
                "question": question,
                "context": context_str
            })
            
            generation_time_ms = int((time.time() - start_time) * 1000)
            answer = response.content.strip()
            has_answer = self._check_answer_quality(answer)
            
            logger.info(
                f"✅ Answer generated: {len(answer)} chars "
                f"({generation_time_ms}ms) - Has answer: {has_answer}"
            )
            
            return answer, generation_time_ms, has_answer
            
        except Exception as e:
            logger.error(f"Failed to generate answer: {e}")
            raise
    
    def _check_answer_quality(self, answer: str) -> bool:
        """Check if answer is useful or just 'no info' response"""
        answer_lower = answer.lower()
        
        no_answer_phrases = [
            "don't have enough information",
            "doesn't contain enough information",
            "not enough information",
            "cannot answer",
            "can't answer",
            "unable to answer",
            "no information",
            "not provided",
            "insufficient information",
        ]
        
        for phrase in no_answer_phrases:
            if phrase in answer_lower:
                return False
        
        if len(answer.strip()) < 50:
            return False
        
        return True
    
    def _get_system_prompt(self) -> str:
        """System prompt"""
        return """You are a helpful AI assistant that answers questions based on provided context from documents.

**Instructions:**
1. Use ONLY the information in the context
2. Be accurate and concise
3. Reference images, links, or tables naturally if they're available
4. Cite sources (mention document and page)
5. If context doesn't have enough info, say so clearly

Format your answer in clear paragraphs."""
    
    def _format_context_for_llm(self, context: Dict[str, Any]) -> str:
        """Format context into string for LLM"""
        parts = []
        
        parts.append("=== DOCUMENT CONTEXT ===\n")
        parts.append(context['text'])
        
        if context['images']:
            parts.append("\n\n=== AVAILABLE IMAGES ===")
            for idx, img in enumerate(context['images'], 1):
                parts.append(
                    f"\nImage {idx} (Page {img['page_number']}): {img['description']}"
                )
        
        if context['links']:
            parts.append("\n\n=== AVAILABLE LINKS ===")
            for idx, link in enumerate(context['links'], 1):
                parts.append(
                    f"\nLink {idx}: {link['anchor_text']} - {link['url']}"
                )
        
        if context['tables']:
            parts.append("\n\n=== AVAILABLE TABLES ===")
            for idx, table in enumerate(context['tables'], 1):
                parts.append(
                    f"\nTable {idx} (Page {table['page_number']}): {table['summary']}"
                )
        
        return "\n".join(parts)