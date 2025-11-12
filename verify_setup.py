"""
Verify Phase 0 setup is complete
Run this to check everything is working
Supports MySQL database
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from documents.models import KnowledgeBase
from core.qdrant_manager import get_qdrant_client
from django.conf import settings
import redis


def print_header(text):
    """Print formatted header"""
    print('\n' + '='*60)
    print(f'  {text}')
    print('='*60)


def print_check(name, passed, message=''):
    """Print check result with color"""
    symbol = '✓' if passed else '✗'
    
    # ANSI color codes
    GREEN = '\033[92m'
    RED = '\033[91m'
    RESET = '\033[0m'
    
    color = GREEN if passed else RED
    status = f'{color}{symbol}{RESET}'
    msg = f' - {message}' if message else ''
    print(f'{status} {name}{msg}')
    return passed


def verify():
    """Run all verification checks"""
    print_header('PHASE 0 SETUP VERIFICATION - MYSQL')
    
    all_checks = []
    
    # ==========================================
    # 1. ENVIRONMENT VARIABLES
    # ==========================================
    print('\n1️⃣  Environment Variables:')
    
    all_checks.append(print_check(
        'SECRET_KEY',
        len(settings.SECRET_KEY) > 20,
        f'{len(settings.SECRET_KEY)} characters'
    ))
    
    all_checks.append(print_check(
        'GEMINI_API_KEY',
        bool(settings.GEMINI_API_KEY),
        'Configured' if settings.GEMINI_API_KEY else 'MISSING!'
    ))
    
    # ==========================================
    # 2. DATABASE (MYSQL)
    # ==========================================
    print('\n2️⃣  Database (MySQL):')
    
    try:
        from django.db import connection
        
        # Test connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        
        all_checks.append(print_check('MySQL Connection', True, 'Connected'))
        
        # Get database info
        db_config = settings.DATABASES['default']
        db_name = db_config.get('NAME', 'Unknown')
        db_host = db_config.get('HOST', 'localhost')
        db_port = db_config.get('PORT', '3306')
        
        all_checks.append(print_check(
            'Database Info',
            True,
            f'{db_name}@{db_host}:{db_port}'
        ))
        
        # Check Knowledge Bases
        kb_count = KnowledgeBase.objects.count()
        all_checks.append(print_check(
            'Knowledge Bases',
            kb_count == 5,
            f'{kb_count}/5 found'
        ))
        
        # Show KB details
        if kb_count == 5:
            kbs = KnowledgeBase.objects.all().order_by('code')
            kb_codes = ', '.join([kb.code for kb in kbs])
            all_checks.append(print_check(
                'KB Codes',
                True,
                kb_codes
            ))
            
            # Show each KB with icon
            print('\n  Knowledge Bases:')
            for kb in kbs:
                print(f'    {kb.icon} {kb.code:8} - {kb.display_name}')
        
    except Exception as e:
        all_checks.append(print_check('Database', False, str(e)))
        print(f'  Error details: {e}')
    
    # ==========================================
    # 3. REDIS
    # ==========================================
    print('\n3️⃣  Redis:')
    
    try:
        r = redis.Redis.from_url(settings.CELERY_BROKER_URL)
        r.ping()
        all_checks.append(print_check('Redis Connection', True, 'Connected'))
        
        # Get Redis info
        redis_info = r.info()
        redis_version = redis_info.get('redis_version', 'Unknown')
        all_checks.append(print_check(
            'Redis Version',
            True,
            redis_version
        ))
        
    except Exception as e:
        all_checks.append(print_check('Redis', False, str(e)))
        print(f'  Error details: {e}')
    
    # ==========================================
    # 4. QDRANT
    # ==========================================
    print('\n4️⃣  Qdrant:')
    
    try:
        client = get_qdrant_client()
        collections = client.get_collections()
        col_names = [c.name for c in collections.collections]
        
        all_checks.append(print_check('Qdrant Connection', True, 'Connected'))
        
        all_checks.append(print_check(
            'Qdrant Host',
            True,
            f'{settings.QDRANT_HOST}:{settings.QDRANT_PORT}'
        ))
        
        all_checks.append(print_check(
            'Collection Exists',
            settings.QDRANT_COLLECTION in col_names,
            settings.QDRANT_COLLECTION
        ))
        
        if settings.QDRANT_COLLECTION in col_names:
            # Get collection info
            coll_info = client.get_collection(settings.QDRANT_COLLECTION)
            all_checks.append(print_check(
                'Vector Dimension',
                coll_info.config.params.vectors.size == 768,
                f'{coll_info.config.params.vectors.size} (expected 768)'
            ))
            
            all_checks.append(print_check(
                'Points Count',
                True,
                f'{coll_info.points_count} points'
            ))
        
    except Exception as e:
        all_checks.append(print_check('Qdrant', False, str(e)))
        print(f'  Error details: {e}')
    
    # ==========================================
    # 5. DIRECTORY STRUCTURE
    # ==========================================
    print('\n5️⃣  Directory Structure:')
    
    dirs_to_check = [
        ('media/documents', 'Media - Documents'),
        ('media/images', 'Media - Images'),
        ('logs', 'Logs folder'),
        ('static', 'Static files'),
        ('data', 'Data folder'),
        ('data/cardiology', 'Data - Cardiology'),
        ('data/neurology', 'Data - Neurology'),
        ('data/orthopedics', 'Data - Orthopedics'),
        ('data/genai', 'Data - GenAI'),
        ('data/agenticai', 'Data - AgenticAI'),
    ]
    
    for dir_path, name in dirs_to_check:
        exists = os.path.exists(dir_path)
        all_checks.append(print_check(name, exists, dir_path if exists else 'MISSING'))
    
    # ==========================================
    # 6. DJANGO APPS
    # ==========================================
    print('\n6️⃣  Django Apps:')
    
    apps = [
        ('core', 'Core app'),
        ('documents', 'Documents app'),
        ('query', 'Query app'),
    ]
    
    for app_name, display_name in apps:
        exists = os.path.exists(app_name)
        all_checks.append(print_check(display_name, exists, f'{app_name}/'))
    
    # ==========================================
    # 7. CONFIGURATION FILES
    # ==========================================
    print('\n7️⃣  Configuration Files:')
    
    files_to_check = [
        ('.env', 'Environment file'),
        ('requirements.txt', 'Requirements'),
        ('.gitignore', 'Git ignore'),
        ('manage.py', 'Django manage'),
    ]
    
    for file_path, name in files_to_check:
        exists = os.path.exists(file_path)
        all_checks.append(print_check(name, exists))
    
    # ==========================================
    # 8. DATA FOLDER MAPPING
    # ==========================================
    print('\n8️⃣  Data Folder Mapping:')
    
    if hasattr(settings, 'DEPARTMENT_FOLDER_MAPPING'):
        mapping = settings.DEPARTMENT_FOLDER_MAPPING
        all_checks.append(print_check(
            'Folder Mapping Configured',
            len(mapping) == 5,
            f'{len(mapping)}/5 mappings'
        ))
        
        print('\n  Folder → KB Code Mappings:')
        for folder, code in sorted(mapping.items()):
            print(f'    {folder:15} → {code}')
    else:
        all_checks.append(print_check(
            'Folder Mapping',
            False,
            'Not configured in settings'
        ))
    
    # ==========================================
    # SUMMARY
    # ==========================================
    print_header('SUMMARY')
    
    passed = sum(all_checks)
    total = len(all_checks)
    percentage = (passed / total * 100) if total > 0 else 0
    
    print(f'\nPassed: {passed}/{total} ({percentage:.1f}%)\n')
    
    if all(all_checks):
        print('🎉 \033[92mALL CHECKS PASSED!\033[0m')
        print('✅ Phase 0 Complete!')
        print('🚀 Ready to proceed to Phase 1!\n')
        return 0
    else:
        print('❌ \033[91mSome checks failed.\033[0m')
        print('⚠️  Please fix the issues above before proceeding.\n')
        
        # Show what needs fixing
        print('Required actions:')
        if not all_checks[1]:  # GEMINI_API_KEY
            print('  - Add GEMINI_API_KEY to .env file')
        
        kb_check_index = 3  # Adjust based on position
        if passed < total:
            print('  - Review failed checks above')
            print('  - Ensure all services are running (MySQL, Redis, Qdrant)')
            print('  - Run: python manage.py migrate')
            print('  - Run: python manage.py seed_knowledge_bases')
        
        return 1


if __name__ == '__main__':
    sys.exit(verify())