"""
Test Gemini models availability
"""
from django.core.management.base import BaseCommand
from django.conf import settings
import google.generativeai as genai
from colorama import Fore, Style, init

init(autoreset=True)


class Command(BaseCommand):
    help = 'Test Gemini models configuration'

    def handle(self, *args, **options):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        
        self.stdout.write('\n' + '='*60)
        self.stdout.write(Fore.CYAN + '  GEMINI MODELS CONFIGURATION TEST')
        self.stdout.write('='*60 + '\n')
        
        # Test configured models
        models_to_test = {
            'Text Generation': settings.GEMINI_TEXT_MODEL,
            'Vision Processing': settings.GEMINI_VISION_MODEL,
            'Text Embeddings': settings.GEMINI_EMBEDDING_MODEL,
        }
        
        for task, model_name in models_to_test.items():
            self.stdout.write(f'\n{Fore.YELLOW}Testing {task}:')
            self.stdout.write(f'  Model: {model_name}')
            
            try:
                # Try to initialize the model
                if 'embedding' in model_name:
                    # Test embedding model
                    result = genai.embed_content(
                        model=f"models/{model_name}",
                        content="test",
                        task_type="retrieval_document"
                    )
                    self.stdout.write(f'  {Fore.GREEN}✓ Model available')
                    self.stdout.write(f'    Embedding dimension: {len(result["embedding"])}')
                else:
                    # Test generation model
                    model = genai.GenerativeModel(model_name)
                    response = model.generate_content("Say 'test successful'")
                    self.stdout.write(f'  {Fore.GREEN}✓ Model available')
                    self.stdout.write(f'    Response: {response.text[:50]}...')
                    
            except Exception as e:
                self.stdout.write(f'  {Fore.RED}✗ Error: {e}')
                
                # Try fallback
                fallback_key = task.split()[0].lower()
                if fallback_key in settings.GEMINI_FALLBACK_MODELS:
                    fallbacks = settings.GEMINI_FALLBACK_MODELS[fallback_key]
                    self.stdout.write(f'  {Fore.YELLOW}Available fallbacks: {", ".join(fallbacks)}')
        
        # List all available models
        self.stdout.write('\n' + '='*60)
        self.stdout.write(Fore.CYAN + 'All Available Models:')
        self.stdout.write('='*60 + '\n')
        
        for model in genai.list_models():
            if 'generateContent' in model.supported_generation_methods:
                self.stdout.write(f'{Fore.GREEN}✓ {model.name}')
            elif 'embedContent' in model.supported_generation_methods:
                self.stdout.write(f'{Fore.BLUE}📊 {model.name}')
        
        self.stdout.write('\n' + '='*60 + '\n')