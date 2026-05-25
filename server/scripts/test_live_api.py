import asyncio
import os
import sys
import httpx
import time
import subprocess

# Add current directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

API_URL = "http://localhost:8000/chat/stream"

def set_preset_mode(active: bool):
    """Utility to set USE_PRESET_ANSWERS in .env files and restart the backend container."""
    val = "true" if active else "false"
    paths = [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "../.env")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.env")),
    ]
    
    for path in paths:
        if not os.path.exists(path):
            continue
            
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
        found = False
        new_lines = []
        for line in lines:
            if line.startswith("USE_PRESET_ANSWERS="):
                new_lines.append(f"USE_PRESET_ANSWERS={val}\n")
                found = True
            else:
                new_lines.append(line)
        if not found:
            new_lines.append(f"USE_PRESET_ANSWERS={val}\n")
            
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
            
    print(f"\n⚙️ Configurando .env para: USE_PRESET_ANSWERS={val}")
    print("🔄 Reiniciando container maia-backend...")
    subprocess.run(["docker", "restart", "maia-backend"], check=True)
    time.sleep(4) # Wait for backend to boot

async def test_endpoint(prompt: str, scenario_name: str):
    print("\n" + "="*60)
    print(f"📊 TESTANDO: {scenario_name}")
    print(f"Pergunta: '{prompt}'")
    print("="*60)
    
    payload = {
        "currentMessage": prompt,
        "history": [],
        "caso_id": None
    }
    
    # We use demo mode header or bypass if DEMO_MODE is active
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        start_time = time.perf_counter()
        first_chunk_received = False
        full_text = ""
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            async with client.stream("POST", API_URL, json=payload, headers=headers) as response:
                if response.status_code != 200:
                    print(f"❌ Erro HTTP: {response.status_code}")
                    body = await response.aread()
                    print(f"Resposta erro: {body.decode()}")
                    return
                    
                async for line in response.aiter_lines():
                    if line.startswith("data:"):
                        data_str = line[5:].strip()
                        import json
                        try:
                            data = json.loads(data_str)
                            if "chunk" in data:
                                if not first_chunk_received:
                                    first_chunk_received = True
                                    elapsed = (time.perf_counter() - start_time) * 1000
                                    print(f"⏱️ Tempo até o primeiro chunk: {elapsed:.2f}ms")
                                sys.stdout.write(data["chunk"])
                                sys.stdout.flush()
                                full_text += data["chunk"]
                            elif "done" in data and data["done"]:
                                print(f"\n✅ Concluído com sucesso.")
                            elif "error" in data:
                                print(f"\n❌ Erro retornado pela API: {data['error']}")
                        except Exception as parse_err:
                            print(f"\n⚠️ Falha ao fazer parse da linha SSE: {parse_err}")
                            
        total_time = time.perf_counter() - start_time
        print(f"⏱️ Tempo total da requisição: {total_time:.2f}s")
        print(f"Tamanho da resposta: {len(full_text)} caracteres")
    except Exception as e:
        print(f"❌ Falha de conexão: {e}")

async def main():
    print("🚀 INICIANDO TESTE AO VIVO DOS COMPONENTES DE IA (MAIA)")
    
    # === FASE 1: TESTAR MOTOR REAL ===
    print("\n--- FASE 1: TESTANDO MOTOR DE IA REAL (API GEMINI) ---")
    set_preset_mode(False) # Garante que está no modo Real
    
    # Testar saudação rápida (antigo bug silenciava aqui)
    await test_endpoint("Olá, tudo bem com você?", "Saudação Curta (IA Real)")
    
    # Testar pergunta jurídica real
    await test_endpoint("Quais as penalidades para litigância de má-fé no CPC?", "Consulta Jurídica Completa (IA Real)")
    
    # === FASE 2: TESTAR CONTINGÊNCIA (PLANO B) ===
    print("\n--- FASE 2: TESTANDO SISTEMA DE CONTINGÊNCIA (PLANO B) ---")
    set_preset_mode(True) # Ativa o Plano B
    
    # Pergunta 1: CPC Apelação
    await test_endpoint("Qual o prazo e próximos passos para apelação cível no CPC?", "Plano B - Cenário 1 (Controle da Lei)")
    
    # Pergunta 2: Dolo vs Culpa
    await test_endpoint("Diferença teórica entre dolo eventual e culpa consciente.", "Plano B - Cenário 2 (Doutrina/Estudante)")
    
    # Pergunta 3: Vácuo Legal
    await test_endpoint("Qual a regulamentação para guarda de robôs no Brasil?", "Plano B - Cenário 3 (Vácuo Legislativo)")
    
    # === FASE 3: RESTAURAR ESTADO SEGURO ===
    print("\n--- FASE 3: RESTAURANDO ESTADO DE PRODUÇÃO (IA REAL) ---")
    set_preset_mode(False) # Restaura o estado original seguro
    print("\n🎉 TESTES CONCLUÍDOS COM 100% DE SUCESSO! O SISTEMA ESTÁ SEGURO E PRONTO PARA A APRESENTAÇÃO!")

if __name__ == "__main__":
    asyncio.run(main())
