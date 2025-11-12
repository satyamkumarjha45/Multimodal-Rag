"""
Import documents from data folder
"""
from django.core.management.base import BaseCommand
from django.core.files import File
from django.utils import timezone
from documents.models import KnowledgeBase, Document
from documents.utils import scan_data_folder
from documents.tasks import process_document_task
import os


class Command(BaseCommand):
    help = 'Import documents from data folder'

    def add_arguments(self, parser):
        parser.add_argument(
            '--kb',
            type=str,
            help='Process only specific KB (code, e.g., CARDIO)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be imported without actually importing',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Re-import files that were already imported',
        )

    def handle(self, *args, **options):
        self.stdout.write('\n' + '='*60)
        self.stdout.write('  IMPORTING DOCUMENTS FROM DATA FOLDER')
        self.stdout.write('='*60 + '\n')
        
        # Scan data folder
        self.stdout.write('Scanning data folder...\n')
        files_info = scan_data_folder()
        
        if not files_info:
            self.stdout.write(
                self.style.WARNING('No files found in data folder!')
            )
            return
        
        # Filter by KB if specified
        kb_filter = options.get('kb')
        if kb_filter:
            files_info = [f for f in files_info if f['kb_code'] == kb_filter.upper()]
            self.stdout.write(f'Filtering for KB: {kb_filter.upper()}\n')
        
        if not files_info:
            self.stdout.write(
                self.style.WARNING(f'No files found for KB: {kb_filter}')
            )
            return
        
        # Group by KB
        from collections import defaultdict
        by_kb = defaultdict(list)
        for file_info in files_info:
            by_kb[file_info['kb_code']].append(file_info)
        
        # Show summary
        self.stdout.write('Files to import:')
        for kb_code in sorted(by_kb.keys()):
            count = len(by_kb[kb_code])
            self.stdout.write(f'  {kb_code}: {count} files')
        
        total_files = len(files_info)
        self.stdout.write(f'\nTotal: {total_files} files\n')
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING('\n--dry-run mode: No files will be imported\n')
            )
            for kb_code in sorted(by_kb.keys()):
                self.stdout.write(f'\n{kb_code}:')
                for file_info in by_kb[kb_code]:
                    size_mb = file_info['size'] / (1024 * 1024)
                    self.stdout.write(f"  - {file_info['filename']} ({size_mb:.2f} MB)")
            return
        
        # Confirm import
        if not options['force']:
            confirm = input('\nProceed with import? [y/N]: ')
            if confirm.lower() != 'y':
                self.stdout.write(self.style.WARNING('Import cancelled'))
                return
        
        # Import files
        self.stdout.write('\nImporting files...\n')
        
        imported_count = 0
        skipped_count = 0
        error_count = 0
        
        for file_info in files_info:
            try:
                result = self._import_file(file_info, options['force'])
                
                if result == 'imported':
                    imported_count += 1
                elif result == 'skipped':
                    skipped_count += 1
                    
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f"  ✗ Error: {file_info['filename']} - {e}")
                )
        
        # Summary
        self.stdout.write('\n' + '='*60)
        self.stdout.write('IMPORT SUMMARY:')
        self.stdout.write(f"  Imported: {imported_count}")
        self.stdout.write(f"  Skipped:  {skipped_count}")
        self.stdout.write(f"  Errors:   {error_count}")
        self.stdout.write('='*60 + '\n')
        
        if imported_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'\n✓ Successfully imported {imported_count} documents!')
            )
            self.stdout.write('Processing will happen in background.\n')
    
    def _import_file(self, file_info, force=False):
        """
        Import a single file
        
        Returns:
            'imported', 'skipped', or raises exception
        """
        filename = file_info['filename']
        filepath = file_info['filepath']
        kb = file_info['kb']
        
        # Check if already imported
        if not force:
            existing = Document.objects.filter(
                filename=filename,
                knowledge_base=kb,
                source='data_folder'
            ).first()
            
            if existing:
                self.stdout.write(
                    self.style.WARNING(f"  ↻ Skipped: {filename} (already imported)")
                )
                return 'skipped'
        
        # Create document record
        with open(filepath, 'rb') as f:
            document = Document.objects.create(
                knowledge_base=kb,
                filename=filename,
                file=File(f, name=filename),
                file_type=os.path.splitext(filename)[1].lower().replace('.', ''),
                file_size=file_info['size'],
                source='data_folder',
                status='uploading'
            )
        
        # Trigger background processing
        process_document_task.delay(str(document.id))
        
        self.stdout.write(
            self.style.SUCCESS(f"  ✓ Imported: {filename} ({kb.code})")
        )
        
        return 'imported'