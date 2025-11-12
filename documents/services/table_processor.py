"""
Table processing service using Gemini
"""
import google.generativeai as genai
from django.conf import settings
from markdownify import markdownify
import logging

logger = logging.getLogger(__name__)


class TableProcessor:
    """Process tables and generate summaries"""
    
    def __init__(self):
        """Initialize Gemini"""
        genai.configure(api_key=settings.GEMINI_API_KEY)
        
        model_name = settings.GEMINI_TEXT_MODEL
        
        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config=settings.GEMINI_GENERATION_CONFIG,
            safety_settings=settings.GEMINI_SAFETY_SETTINGS,
        )
        
        logger.info(f"Initialized TableProcessor with model: {model_name}")
    
    def process_tables(self, table_elements):
        """
        Process multiple table elements
        
        Args:
            table_elements: List of (element, metadata) tuples
            
        Returns:
            List of processed table dicts
        """
        processed_tables = []
        
        for element, metadata in table_elements:
            try:
                table_data = self.process_table(element, metadata)
                processed_tables.append(table_data)
            except Exception as e:
                logger.error(f"Error processing table: {e}")
                continue
        
        logger.info(f"Processed {len(processed_tables)} tables")
        return processed_tables
    
    def process_table(self, element, metadata):
        """
        Process a single table
        
        Args:
            element: Table element
            metadata: Element metadata
            
        Returns:
            Dict with table data
        """
        # Get table text
        table_text = metadata.get('text', str(element))
        
        # Get HTML if available
        table_html = metadata.get('html', '')
        
        # Convert to markdown
        table_markdown = self._to_markdown(table_html, table_text)
        
        # Generate summary
        summary = self._generate_summary(table_markdown)
        
        # Count rows/columns
        row_count, col_count = self._count_dimensions(table_markdown)
        
        return {
            'text': table_text,
            'html': table_html,
            'markdown': table_markdown,
            'summary': summary,
            'row_count': row_count,
            'column_count': col_count,
            'page_number': metadata.get('page_number'),
        }
    
    def _to_markdown(self, html, text):
        """
        Convert table to markdown format
        
        Args:
            html: Table HTML
            text: Table text
            
        Returns:
            Markdown string
        """
        if html:
            try:
                markdown = markdownify(html, heading_style="ATX")
                return markdown.strip()
            except:
                pass
        
        # Fallback to text
        return text
    
    def _generate_summary(self, table_markdown):
        """
        Generate natural language summary of table
        
        Args:
            table_markdown: Table in markdown format
            
        Returns:
            Summary string
        """
        try:
            prompt = f"""
Summarize this table from a document in 2-3 sentences.

Table:
{table_markdown}

Provide:
1. What data the table contains
2. Key information or patterns
3. What questions this table answers

Make the summary searchable with relevant keywords.
"""
            
            response = self.model.generate_content(prompt)
            summary = response.text.strip()
            
            # Limit length
            if len(summary) > 500:
                summary = summary[:497] + "..."
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating table summary: {e}")
            return "Table summary unavailable"
    
    def _count_dimensions(self, markdown_table):
        """
        Count rows and columns in markdown table
        
        Args:
            markdown_table: Table in markdown format
            
        Returns:
            Tuple of (row_count, column_count)
        """
        try:
            lines = [l.strip() for l in markdown_table.split('\n') if l.strip()]
            
            # Remove header separator line
            lines = [l for l in lines if not l.replace('|', '').replace('-', '').replace(' ', '') == '']
            
            row_count = len(lines)
            
            # Count columns from first row
            if lines:
                col_count = lines[0].count('|') - 1
            else:
                col_count = 0
            
            return row_count, col_count
            
        except:
            return 0, 0