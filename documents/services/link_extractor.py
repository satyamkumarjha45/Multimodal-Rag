"""
Extract hyperlinks from text with context
"""
import re
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)


class LinkExtractor:
    """Extract links from document elements"""

    @staticmethod
    def extract_links(element, element_metadata):
        """
        Extract links from an element.

        Args:
            element: Unstructured element
            element_metadata: Metadata dict

        Returns:
            List of dicts with link info
        """
        links = []
        text = element_metadata.get("text", str(element))

        # Extract markdown-style links [text](url)
        markdown_links = LinkExtractor._extract_markdown_links(text)
        links.extend(markdown_links)

        # Extract HTML links if HTML is available
        if "html" in element_metadata:
            html_links = LinkExtractor._extract_html_links(element_metadata["html"])
            links.extend(html_links)

        # Extract plain URLs
        plain_urls = LinkExtractor._extract_plain_urls(text)
        links.extend(plain_urls)

        # Add context and page number to each link
        for link in links:
            link["context"] = LinkExtractor._get_context(text, link["url"])
            link["page_number"] = element_metadata.get("page_number")

        return links

    @staticmethod
    def _extract_markdown_links(text):
        """Extract [text](url) style links"""
        links = []
        pattern = r"\[([^\]]+)\]\((http[s]?://[^\)]+)\)"
        matches = re.findall(pattern, text)

        for anchor_text, url in matches:
            links.append(
                {
                    "url": url.strip(),
                    "anchor_text": anchor_text.strip(),
                    "type": "markdown",
                }
            )

        return links

    @staticmethod
    def _extract_html_links(html):
        """Extract <a href="url">text</a> style links"""
        links = []
        
        # Check if html is None or empty
        if not html:
            return links
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            for a_tag in soup.find_all('a', href=True):
                url = a_tag['href']
                anchor_text = a_tag.get_text(strip=True)
                
                # Skip empty or anchor-only links
                if url and not url.startswith('#'):
                    links.append({
                        'url': url.strip(),
                        'anchor_text': anchor_text or url,
                        'type': 'html'
                    })
        except Exception as e:
            logger.warning(f"Error parsing HTML links: {e}")
        
        return links

    @staticmethod
    def _extract_plain_urls(text):
        """Extract plain http(s):// URLs"""
        links = []
        url_pattern = r"https?://[^\s<>'\"{}|\\^`]+"
        matches = re.findall(url_pattern, text)

        for url in matches:
            # Clean up trailing punctuation
            url = re.sub(r"[.,;:!?]+$", "", url)
            links.append({"url": url, "anchor_text": url, "type": "plain"})

        return links

    @staticmethod
    def _get_context(text, url, window=150):
        """
        Get surrounding context for a link.

        Args:
            text: Full text
            url: URL to find context for
            window: Characters before and after (default 150)

        Returns:
            Context string
        """
        url_pos = text.find(url)
        if url_pos == -1:
            return text[: min(300, len(text))]

        start = max(0, url_pos - window)
        end = min(len(text), url_pos + len(url) + window)
        context = text[start:end]

        if start > 0:
            context = "..." + context
        if end < len(text):
            context = context + "..."

        return context.strip()

    @staticmethod
    def deduplicate_links(links):
        """
        Remove duplicate links (same URL).
        Keep the one with most context.
        """
        unique_links = {}
        for link in links:
            url = link["url"]

            if url not in unique_links:
                unique_links[url] = link
            else:
                if len(link.get("context", "")) > len(
                    unique_links[url].get("context", "")
                ):
                    unique_links[url] = link

        return list(unique_links.values())
