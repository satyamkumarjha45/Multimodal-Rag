"""
Scan data folder and show what files are available
"""
from django.core.management.base import BaseCommand
from documents.utils import scan_data_folder, get_file_stats


class Command(BaseCommand):
    help = 'Scan data folder and show available files'

    def handle(self, *args, **options):
        self.stdout.write('\nScanning data folder...\n')
        
        files = scan_data_folder()
        
        if not files:
            self.stdout.write(
                self.style.WARNING('No files found in data folder!')
            )
            self.stdout.write('\nMake sure you have files in:')
            self.stdout.write('  data/cardiology/')
            self.stdout.write('  data/neurology/')
            self.stdout.write('  data/orthopedics/')
            self.stdout.write('  data/genai/')
            self.stdout.write('  data/agenticai/\n')
            return
        
        # Group files by department
        from collections import defaultdict
        by_dept = defaultdict(list)
        
        for file_info in files:
            by_dept[file_info['kb_code']].append(file_info)
        
        # Show files by department
        for kb_code in sorted(by_dept.keys()):
            dept_files = by_dept[kb_code]
            self.stdout.write(f"\n{kb_code} ({len(dept_files)} files):")
            
            for file_info in dept_files:
                size_mb = file_info['size'] / (1024 * 1024)
                self.stdout.write(
                    self.style.SUCCESS(f"  ✓ {file_info['filename']} ({size_mb:.2f} MB)")
                )
        
        # Show statistics
        stats = get_file_stats()
        
        self.stdout.write('\n' + '='*60)
        self.stdout.write('STATISTICS:')
        self.stdout.write(f"  Total Files: {stats['total_files']}")
        self.stdout.write(f"  Total Size: {stats['total_size'] / (1024 * 1024):.2f} MB")
        
        self.stdout.write('\n  By Department:')
        for dept, count in sorted(stats['by_department'].items()):
            self.stdout.write(f"    {dept}: {count} files")
        
        self.stdout.write('\n  By Type:')
        for ext, count in sorted(stats['by_type'].items()):
            self.stdout.write(f"    {ext}: {count} files")
        
        self.stdout.write('='*60 + '\n')