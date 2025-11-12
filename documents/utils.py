"""
Utility functions for document processing
"""
import os
from pathlib import Path
from django.conf import settings


def is_supported_file(filename):
    """Check if file type is supported"""
    ext = Path(filename).suffix.lower()
    return ext in settings.SUPPORTED_FILE_EXTENSIONS


def get_file_size(filepath):
    """Get file size in bytes"""
    return os.path.getsize(filepath)


def get_department_from_path(filepath):
    """
    Extract department from file path
    e.g., 'data/cardiology/file.pdf' -> 'CARDIO'
    """
    path = Path(filepath)
    
    # Get parent folder name
    if path.parent.name in settings.DEPARTMENT_FOLDER_MAPPING:
        folder_name = path.parent.name
        return settings.DEPARTMENT_FOLDER_MAPPING[folder_name]
    
    return None


def scan_data_folder():
    """
    Scan data folder and return list of files with departments
    Returns: List of dicts with file info
    """
    from documents.models import KnowledgeBase
    
    files_info = []
    data_root = settings.DATA_FOLDER_ROOT
    
    if not data_root.exists():
        return files_info
    
    # Scan each department folder
    for folder_name, kb_code in settings.DEPARTMENT_FOLDER_MAPPING.items():
        folder_path = data_root / folder_name
        
        if not folder_path.exists():
            continue
        
        # Get KB
        kb = KnowledgeBase.get_by_code(kb_code)
        if not kb:
            continue
        
        # Scan for supported files
        for ext in settings.SUPPORTED_FILE_EXTENSIONS:
            for filepath in folder_path.glob(f'*{ext}'):
                if filepath.is_file():  # Make sure it's a file, not directory
                    files_info.append({
                        'filepath': str(filepath),
                        'filename': filepath.name,
                        'kb': kb,
                        'kb_code': kb_code,
                        'size': get_file_size(filepath),
                    })
    
    return files_info


def get_file_stats():
    """Get statistics about files in data folder"""
    files = scan_data_folder()
    
    stats = {
        'total_files': len(files),
        'by_department': {},
        'by_type': {},
        'total_size': 0,
    }
    
    for file_info in files:
        kb_code = file_info['kb_code']
        ext = Path(file_info['filename']).suffix.lower()
        
        # Count by department
        if kb_code not in stats['by_department']:
            stats['by_department'][kb_code] = 0
        stats['by_department'][kb_code] += 1
        
        # Count by type
        if ext not in stats['by_type']:
            stats['by_type'][ext] = 0
        stats['by_type'][ext] += 1
        
        # Total size
        stats['total_size'] += file_info['size']
    
    return stats