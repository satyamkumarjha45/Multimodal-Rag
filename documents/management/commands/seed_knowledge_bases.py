"""
Seed initial Knowledge Bases (Departments)
"""
from django.core.management.base import BaseCommand
from documents.models import KnowledgeBase


class Command(BaseCommand):
    help = 'Create initial Knowledge Bases for different departments'

    def handle(self, *args, **options):
        self.stdout.write('Creating Knowledge Bases...\n')
        
        knowledge_bases = [
            {
                'name': 'Cardiology',
                'display_name': 'Cardiology Department',
                'code': 'CARDIO',
                'description': 'Heart and cardiovascular system procedures, treatments, and patient care guidelines',
                
                
            },
            {
                'name': 'Neurology',
                'display_name': 'Neurology Department',
                'code': 'NEURO',
                'description': 'Brain, spinal cord, and nervous system conditions, treatments, and diagnostics',
               
            
            },
            {
                'name': 'Orthopedics',
                'display_name': 'Orthopedics Department',
                'code': 'ORTHO',
                'description': 'Bone, joint, muscle, ligament, and skeletal system procedures and rehabilitation',
               
                
            },
         {
                'name': 'GenAI',
                'display_name': 'Generative AI',
                'code': 'GENAI',
                'description': 'Generative AI technologies, models, applications, and best practices',
            
            },
            {
                'name': 'AgenticAI',
                'display_name': 'Agentic AI',
                'code': 'AGENTIC',
                'description': 'Agentic AI systems, autonomous agents, multi-agent frameworks, and workflows',
             
            },
        ]

        created_count = 0
        updated_count = 0

        for kb_data in knowledge_bases:
            kb, created = KnowledgeBase.objects.update_or_create(
                code=kb_data['code'],
                defaults=kb_data
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ Created: {kb.display_name}')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'  ↻ Updated: {kb.display_name}')
                )

        self.stdout.write('\n' + '='*60)
        self.stdout.write(
            self.style.SUCCESS(
                f'✓ Complete! {created_count} created, {updated_count} updated'
            )
        )
        self.stdout.write('='*60 + '\n')