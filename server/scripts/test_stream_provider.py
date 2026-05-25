import asyncio
import os
import sys
from dotenv import load_dotenv

# Add current directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.ai.gemini_provider import GeminiProvider

load_dotenv()

async def test_stream():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("API Key not found!")
        return
        
    provider = GeminiProvider(api_key=api_key)
    print("Testing streaming with prompt 'Olá, tudo bem?'...")
    
    # Let's test the raw generate_content_async with stream=True
    full_prompt = provider._build_prompt("Olá, tudo bem?")
    print("--- RAW API STREAM ---")
    try:
        response = await provider._model.generate_content_async(full_prompt, stream=True)
        async for chunk in response:
            print(f"RAW Chunk: {repr(chunk.text)}")
    except Exception as e:
        print(f"RAW Error: {e}")
        
    print("--- PROVIDER STREAM ---")
    async for chunk in provider.generate_stream("Olá, tudo bem?"):
        print(f"Chunk received: {repr(chunk)}")

if __name__ == "__main__":
    asyncio.run(test_stream())
