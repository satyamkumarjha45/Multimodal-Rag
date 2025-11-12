# documents/services/chunker_config.py

CHUNKING_CONFIG = {
    # Primary chunking settings
    'chunk_size': 1000,           # characters (not tokens)
    'chunk_overlap': 200,         # overlap for context preservation
    
    # Token limits (for Gemini)
    'max_tokens_per_chunk': 300,  # approximate tokens
    'embedding_model_limit': 2048, # Gemini embedding limit
    
    # Separators (in order of preference)
    'separators': [
        "\n\n\n",      # Multiple newlines (section breaks)
        "\n\n",        # Paragraph breaks
        "\n",          # Single newline
        ". ",          # Sentence breaks
        "? ",          # Question breaks
        "! ",          # Exclamation breaks
        "; ",          # Semi-colon
        ", ",          # Comma (last resort)
        " ",           # Space (absolute last resort)
    ],
    
    # Special handling
    'keep_separator': True,        # Preserve separators in chunks
    'strip_whitespace': True,      # Clean up chunks
    
    # Content type specific
    'min_chunk_size': 100,         # Minimum viable chunk
    'max_chunk_size': 1500,        # Hard limit
}

CONTENT_TYPE_STRATEGIES = {
    'text': {
        'method': 'recursive_split',
        'chunk_size': 1000,
        'chunk_overlap': 200,
    },
    
    'heading': {
        'method': 'preserve_whole',  # Don't split headings
        'attach_to_next': True,      # Attach to following chunk
    },
    
    'table': {
        'method': 'preserve_whole',  # Never split tables
        'max_size': 2000,            # Tables can be larger
        'create_summary_chunk': True, # Also create chunk from summary
    },
    
    'list': {
        'method': 'preserve_items',  # Don't split list items
        'chunk_size': 1200,
        'split_on': '\n',            # Split between items if needed
    },
    
    'narrative_text': {
        'method': 'recursive_split',
        'chunk_size': 1000,
        'chunk_overlap': 200,
        'preserve_sentences': True,
    },
}

CHUNK_METADATA_SCHEMA = {
    # Document identification
    'document_id': 'UUID',
    'document_name': 'str',
    'file_type': 'str',
    
    # Chunk positioning
    'chunk_id': 'UUID',
    'chunk_index': 'int',          # Position in document
    'total_chunks': 'int',         # Total for document (added later)
    'page_number': 'int',
    'page_numbers': 'list[int]',   # If chunk spans pages
    
    # Hierarchy
    'section_heading': 'str',      # Immediate parent heading
    'section_path': 'list[str]',   # Full path: ["Chapter 3", "Section 3.2", ...]
    'heading_level': 'int',        # 1=chapter, 2=section, etc.
    
    # Content classification
    'element_type': 'str',         # text, table, list, mixed
    'has_links': 'bool',
    'has_images': 'bool',
    'has_tables': 'bool',
    
    # Multimodal content (arrays)
    'links': 'list[dict]',
    'images': 'list[dict]',
    'tables': 'list[dict]',
    
    # Chunk quality
    'token_count': 'int',
    'char_count': 'int',
    'is_complete_section': 'bool', # True if chunk = whole section
    
    # Processing metadata
    'created_at': 'timestamp',
    'chunking_strategy': 'str',
}