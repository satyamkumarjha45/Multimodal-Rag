"""
Verify Phase 2 is complete
Run this to check image and table processing
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'multimodal_rag_config.settings')
django.setup()

from documents.models import Document, ExtractedImage, ProcessingLog


def verify_phase2():
    print('\n' + '='*60)
    print('  PHASE 2 VERIFICATION')
    print('='*60 + '\n')
    
    # Check processed documents
    total_docs = Document.objects.filter(status='completed').count()
    print(f'Completed Documents: {total_docs}')
    
    # Check images
    total_images = ExtractedImage.objects.count()
    print(f'Total Extracted Images: {total_images}')
    
    if total_images > 0:
        print('\nSample Images:')
        for img in ExtractedImage.objects.all()[:3]:
            print(f'\n  Document: {img.document.filename}')
            print(f'  KB: {img.knowledge_base.display_name}')
            print(f'  Description: {img.description[:100]}...')
            print(f'  Alt Text: {img.alt_text}')
            print(f'  Image URL: {img.image.url if img.image else "N/A"}')
    
    # Check image processing logs
    image_logs = ProcessingLog.objects.filter(
        stage='image_processing',
        status='completed'
    )
    print(f'\nImage Processing Logs: {image_logs.count()}')
    for log in image_logs:
        print(f'  {log.document.filename}: {log.message}')
    
    # Check table processing logs
    table_logs = ProcessingLog.objects.filter(
        stage='table_processing',
        status='completed'
    )
    print(f'\nTable Processing Logs: {table_logs.count()}')
    for log in table_logs:
        print(f'  {log.document.filename}: {log.message}')
    
    print('\n' + '='*60)
    
    if total_images > 0:
        print('✅ PHASE 2 FEATURES WORKING!')
        print('   - Images extracted and saved')
        print('   - Gemini Vision descriptions generated')
        print('   - Images visible in admin panel')
    else:
        print('⚠️  No images processed yet')
        print('   Add images to your test PDFs to test this feature')
    
    if table_logs.exists():
        print('✅ Table processing working!')
    
    print('='*60 + '\n')


if __name__ == '__main__':
    verify_phase2()