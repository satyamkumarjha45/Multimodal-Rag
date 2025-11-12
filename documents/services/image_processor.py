"""
Image processing service using Gemini Vision
"""
import google.generativeai as genai
from django.core.files.base import ContentFile
from django.conf import settings
from PIL import Image
import os
import logging

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Process images and generate descriptions using Gemini Vision"""
    
    def __init__(self):
        """Initialize Gemini Vision"""
        genai.configure(api_key=settings.GEMINI_API_KEY)
        
        # Use latest vision model
        model_name = settings.GEMINI_VISION_MODEL
        
        self.vision_model = genai.GenerativeModel(
            model_name=model_name,
            generation_config=settings.GEMINI_GENERATION_CONFIG,
            safety_settings=settings.GEMINI_SAFETY_SETTINGS,
        )
        
        logger.info(f"Initialized ImageProcessor with model: {model_name}")
    
    def process_images(self, image_files, document, knowledge_base):
        """
        Process multiple images
        
        Args:
            image_files: List of image file paths
            document: Document instance
            knowledge_base: KnowledgeBase instance
            
        Returns:
            List of ExtractedImage instances
        """
        from documents.models import ExtractedImage
        
        extracted_images = []
        
        for idx, image_path in enumerate(image_files):
            try:
                logger.info(f"Processing image {idx + 1}/{len(image_files)}: {os.path.basename(image_path)}")
                
                # Generate description
                description = self._generate_description(image_path)
                
                # Generate alt text (short version)
                alt_text = self._generate_alt_text(description)
                
                # Save image to media folder
                with open(image_path, 'rb') as img_file:
                    image_content = ContentFile(img_file.read())
                    
                    # Create ExtractedImage instance
                    extracted_image = ExtractedImage(
                        document=document,
                        knowledge_base=knowledge_base,
                        page_number=1,  # Will be updated with actual page number if available
                        description=description,
                        alt_text=alt_text
                    )
                    
                    # Save image file
                    filename = f"{document.id}_img_{idx + 1}.png"
                    extracted_image.image.save(filename, image_content, save=True)
                    
                    extracted_images.append(extracted_image)
                    logger.info(f"✓ Saved image: {filename}")
                    
            except Exception as e:
                logger.error(f"Error processing image {image_path}: {e}")
                continue
        
        logger.info(f"Processed {len(extracted_images)} images successfully")
        return extracted_images
    
    def _generate_description(self, image_path):
        """
        Generate detailed description using Gemini Vision
        
        Args:
            image_path: Path to image file
            
        Returns:
            Description string
        """
        try:
            # Load image
            img = Image.open(image_path)
            
            # Prompt for description
            prompt = """
Describe this image from a document in detail for a search system.

Include:
1. Main subject and content
2. Any text visible in the image (OCR if present)
3. Visual elements and their relationships
4. Context that helps understand the image
5. Technical details if it's a diagram, chart, or medical image

Be specific and use searchable keywords.
Format: Provide a clear, concise paragraph.
"""
            
            # Generate description
            response = self.vision_model.generate_content([prompt, img])
            
            description = response.text.strip()
            
            # Limit length
            if len(description) > 1000:
                description = description[:997] + "..."
            
            return description
            
        except Exception as e:
            logger.error(f"Error generating description: {e}")
            return "Image description unavailable"
    
    def _generate_alt_text(self, description):
        """
        Generate short alt text from description
        
        Args:
            description: Full description
            
        Returns:
            Short alt text (max 200 chars)
        """
        # Take first sentence or first 200 characters
        sentences = description.split('.')
        alt_text = sentences[0].strip()
        
        if len(alt_text) > 200:
            alt_text = alt_text[:197] + "..."
        
        return alt_text
    
    def process_chart_or_diagram(self, image_path):
        """
        Specialized processing for charts/diagrams
        
        Args:
            image_path: Path to image file
            
        Returns:
            Structured description
        """
        try:
            img = Image.open(image_path)
            
            prompt = """
Analyze this chart, diagram, or graph from a medical/technical document.

Provide:
1. Type of visualization (bar chart, line graph, flowchart, diagram, etc.)
2. What data or process is shown
3. Key elements, labels, and annotations
4. Important values or measurements
5. Main insights or purpose of this visualization

Format as a clear, searchable description.
"""
            
            response = self.vision_model.generate_content([prompt, img])
            return response.text.strip()
            
        except Exception as e:
            logger.error(f"Error processing chart: {e}")
            return None