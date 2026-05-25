import asyncio
import os
import sys
from dotenv import load_dotenv

# Add current directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.ai.factory import get_ai_provider, reset_provider
from config import get_settings

load_dotenv()

async def run_preset_test():
    # Force contingency mode in settings for testing
    settings = get_settings()
    settings.USE_PRESET_ANSWERS = True
    
    reset_provider()
    provider = get_ai_provider()
    
    print(f"Active Provider: {provider.get_model_name()}")
    
    questions = [
        "Qual o prazo para recurso de apelação no CPC?",
        "Qual a diferença teórica entre dolo eventual e culpa consciente?",
        "Como funciona a regulamentação para guarda de robôs no Brasil?"
    ]
    
    for idx, q in enumerate(questions, 1):
        print("\n" + "="*50)
        print(f"PERGUNTA {idx}: {q}")
        print("="*50)
        print("Resposta em tempo real (streaming simulado):")
        
        async for chunk in provider.generate_stream(q):
            sys.stdout.write(chunk)
            sys.stdout.flush()
        print("\n")

if __name__ == "__main__":
    asyncio.run(run_preset_test())
