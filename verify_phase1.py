"""
Verify Phase 1 is complete
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from documents.models import Document, ProcessingLog


def verify_phase1():
    print('\n' + '='*60)
    print('  PHASE 1 VERIFICATION')
    print('='*60 + '\n')
    
    # Check uploaded/imported documents
    total_docs = Document.objects.count()
    print(f'Total Documents: {total_docs}')
    
    if total_docs == 0:
        print('\n⚠️  No documents uploaded/imported yet!')
        print('Please upload via API or run: python manage.py import_documents')
        return
    
    # Check by source
    upload_count = Document.objects.filter(source='upload').count()
    data_folder_count = Document.objects.filter(source='data_folder').count()
    
    print(f'  - Uploaded via API: {upload_count}')
    print(f'  - Imported from folder: {data_folder_count}')
    
    # Check by status
    print('\nBy Status:')
    for status_choice in Document.STATUS_CHOICES:
        status = status_choice[0]
        count = Document.objects.filter(status=status).count()
        if count > 0:
            print(f'  - {status_choice[1]}: {count}')
    
    # Check by KB
    print('\nBy Knowledge Base:')
    from documents.models import KnowledgeBase
    for kb in KnowledgeBase.objects.all().order_by('code'):
        count = Document.objects.filter(knowledge_base=kb).count()
        if count > 0:
            print(f'  - {kb.code} ({kb.icon}): {count} documents')
    
    # Check completed documents
    completed = Document.objects.filter(status='completed')
    print(f'\nCompleted Documents: {completed.count()}')
    
    if completed.exists():
        print('\nSample completed document:')
        doc = completed.first()
        print(f'  Filename: {doc.filename}')
        print(f'  KB: {doc.knowledge_base.display_name}')
        print(f'  Pages: {doc.total_pages}')
        print(f'  Source: {doc.source}')
        
        # Check logs
        logs = ProcessingLog.objects.filter(document=doc).order_by('created_at')
        print(f'  Processing stages: {logs.count()}')
        
        for log in logs:
            duration = f' ({log.duration_seconds:.2f}s)' if log.duration_seconds else ''
            print(f'    - {log.stage}: {log.status}{duration}')
    
    # Check failed documents
    failed = Document.objects.filter(status='failed')
    if failed.exists():
        print(f'\n⚠️  Failed Documents: {failed.count()}')
        for doc in failed:
            print(f'  - {doc.filename}: {doc.error_message}')
    
    print('\n' + '='*60)
    
    if completed.count() == total_docs:
        print('✅ ALL DOCUMENTS PROCESSED SUCCESSFULLY!')
    elif completed.count() > 0:
        print(f'✓ {completed.count()}/{total_docs} documents processed')
        processing = Document.objects.filter(status='processing').count()
        if processing > 0:
            print(f'⏳ {processing} still processing...')
    else:
        print('⚠️  No documents processed yet')
        print('Check Celery worker is running!')
    
    print('='*60 + '\n')


if __name__ == '__main__':
    verify_phase1()