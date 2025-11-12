"""
Setup Qdrant collection on remote server
"""
from django.core.management.base import BaseCommand
from core.qdrant_manager import QdrantManager


class Command(BaseCommand):
    help = 'Setup Qdrant collection for vector storage'

    def add_arguments(self, parser):
        parser.add_argument(
            '--recreate',
            action='store_true',
            help='Delete existing collection and recreate',
        )

    def handle(self, *args, **options):
        self.stdout.write("\n" + "="*60)
        self.stdout.write("  QDRANT COLLECTION SETUP (REMOTE SERVER)")
        self.stdout.write("="*60 + "\n")
        
        qdrant = QdrantManager()
        
        self.stdout.write(f"Server: {qdrant.host}:{qdrant.port}")
        self.stdout.write(f"Collection: {qdrant.collection_name}\n")
        
        if options['recreate']:
            self.stdout.write(self.style.WARNING("⚠️  Recreating collection (existing data will be lost)"))
        
        try:
            qdrant.create_collection(recreate=options['recreate'])
            
            # Show collection info
            info = qdrant.get_collection_info()
            
            self.stdout.write("\n" + "="*60)
            self.stdout.write(self.style.SUCCESS("✅ Qdrant collection ready!"))
            self.stdout.write("="*60)
            self.stdout.write(f"Server: {info.get('server')}")
            self.stdout.write(f"Collection: {info.get('name')}")
            self.stdout.write(f"Status: {info.get('status')}")
            self.stdout.write(f"Points: {info.get('points_count', 0)}")
            self.stdout.write("="*60 + "\n")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error: {e}"))
            self.stdout.write("\nCheck:")
            self.stdout.write(f"  - Qdrant server is running at {qdrant.host}:{qdrant.port}")
            self.stdout.write(f"  - Firewall allows connection to port {qdrant.port}")
            self.stdout.write(f"  - .env file has correct QDRANT_HOST and QDRANT_PORT")