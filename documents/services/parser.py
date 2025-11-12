"""
Document parsing service using Unstructured.io
"""
from unstructured.partition.pdf import partition_pdf
from unstructured.partition.docx import partition_docx
from unstructured.partition.pptx import partition_pptx
from pathlib import Path
import logging
import tempfile
import os

logger = logging.getLogger(__name__)


class DocumentParser:
    """Parse documents and extract elements"""
    
    def __init__(self, file_path, file_type):
        """
        Initialize parser
        
        Args:
            file_path: Path to document file
            file_type: File type (pdf, docx, pptx)
        """
        self.file_path = str(file_path)
        self.file_type = file_type.lower()
        self.temp_image_dir = None
    
    def parse(self):
        """
        Parse document and return elements
        
        Returns:
            List of elements with metadata
        """
        logger.info(f"Parsing {self.file_type} document: {self.file_path}")
        
        # Create temp directory for extracted images
        self.temp_image_dir = tempfile.mkdtemp(prefix='doc_images_')
        
        try:
            if self.file_type == 'pdf':
                elements = self._parse_pdf()
            elif self.file_type == 'docx':
                elements = self._parse_docx()
            elif self.file_type == 'pptx':
                elements = self._parse_pptx()
            else:
                raise ValueError(f"Unsupported file type: {self.file_type}")
            
            logger.info(f"Extracted {len(elements)} elements")
            return elements
            
        except Exception as e:
            logger.error(f"Error parsing document: {e}")
            raise
    
    def _parse_pdf(self):
        """Parse PDF document"""
        elements = partition_pdf(
            filename=self.file_path,
            strategy="hi_res",  # High resolution for better table/image detection
            extract_images_in_pdf=True,
            extract_image_block_types=["Image", "Table"],
            infer_table_structure=True,
            include_page_breaks=True,
            extract_image_block_output_dir=self.temp_image_dir,
        )
        return elements
    
    def _parse_docx(self):
        """Parse DOCX document"""
        elements = partition_docx(
            filename=self.file_path,
            include_page_breaks=True,
        )
        return elements
    
    def _parse_pptx(self):
        """Parse PPTX document"""
        elements = partition_pptx(
            filename=self.file_path,
            include_page_breaks=True,
        )
        return elements
    
    def get_extracted_images(self):
        """
        Get list of extracted image files
        
        Returns:
            List of image file paths
        """
        if not self.temp_image_dir or not os.path.exists(self.temp_image_dir):
            return []
        
        image_files = []
        for file in os.listdir(self.temp_image_dir):
            file_path = os.path.join(self.temp_image_dir, file)
            if os.path.isfile(file_path):
                image_files.append(file_path)
        
        return image_files
    
    def cleanup(self):
        """Clean up temporary files"""
        if self.temp_image_dir and os.path.exists(self.temp_image_dir):
            import shutil
            shutil.rmtree(self.temp_image_dir, ignore_errors=True)
            logger.info(f"Cleaned up temp directory: {self.temp_image_dir}")


class ElementClassifier:
    """Classify and organize parsed elements"""
    
    @staticmethod
    def classify_elements(elements):
        """
        Classify elements by type
        
        Returns:
            Dict with classified elements
        """
        classified = {
            'text': [],
            'tables': [],
            'images': [],
            'titles': [],
            'lists': [],
            'other': []
        }
        
        for element in elements:
            element_type = element.category.lower() if hasattr(element, 'category') else 'other'
            
            # Get element metadata
            metadata = {
                'type': element_type,
                'text': str(element),
                'page_number': getattr(element.metadata, 'page_number', None) if hasattr(element, 'metadata') else None,
            }
            
            # Additional metadata if available
            if hasattr(element, 'metadata'):
                if hasattr(element.metadata, 'coordinates'):
                    metadata['coordinates'] = element.metadata.coordinates
                if hasattr(element.metadata, 'text_as_html'):
                    metadata['html'] = element.metadata.text_as_html
            
            # Classify
            if 'title' in element_type or 'heading' in element_type:
                classified['titles'].append((element, metadata))
            elif 'table' in element_type:
                classified['tables'].append((element, metadata))
            elif 'image' in element_type:
                classified['images'].append((element, metadata))
            elif 'list' in element_type:
                classified['lists'].append((element, metadata))
            elif 'text' in element_type or 'narrative' in element_type:
                classified['text'].append((element, metadata))
            else:
                classified['other'].append((element, metadata))
        
        return classified
    
    @staticmethod
    def get_page_count(elements):
        """Get total page count from elements"""
        max_page = 0
        for element in elements:
            if hasattr(element, 'metadata') and hasattr(element.metadata, 'page_number'):
                page_num = element.metadata.page_number
                if page_num and page_num > max_page:
                    max_page = page_num
        
        return max_page if max_page > 0 else 1