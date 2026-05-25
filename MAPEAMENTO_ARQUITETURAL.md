# Mapeamento Arquitetural de Engenharia e Especificação Técnica — Plataforma Maia

Este documento descreve a especificação técnica detalhada, a arquitetura de microsserviços, os fluxos de dados e o mapeamento completo de todas as funções e módulos da **Plataforma Maia**.

---

## 🏛️ 1. Visão Geral da Arquitetura

A Plataforma Maia é um sistema de elite voltado para automação e assistência jurídica assíncrona. Sua arquitetura é orientada a microsserviços conteinerizados, composta por 8 serviços integrados:

```mermaid
graph TD
    Client[Cliente / React + Tauri] -->|HTTP / SSE| Traefik[Traefik Gateway]
    Traefik -->|Proxy / Port 8000| Backend[FastAPI Backend]
    Backend -->|NoSQL| Mongo[(MongoDB)]
    Backend -->|Vetorial / Port 8001| Chroma[(ChromaDB)]
    
    %% Proteção DLP (Shield)
    Client -->|Upload / Req| Shield[Vetta Shield Rust Proxy]
    Shield -->|Redireciona| Masker[File Masker Python]
    Shield -->|Cache| Redis[(Redis DLP)]
```

---

## 📦 2. Orquestração de Microsserviços (`docker-compose.yml`)

O ecossistema é gerenciado de forma isolada através de uma rede Docker interna (`maia-network`):

1.  **`maia-mongodb` (Porta 27017 - Interna):** Banco NoSQL para persistência dos históricos de conversas criptografados, dados de clientes, casos e prazos.
2.  **`maia-chromadb` (Porta 8001 -> 8000):** Banco vetorial HNSW dedicado para armazenamento dos índices do RAG (Base Legal Geral e Documentos do Usuário).
3.  **`maia-backend` (Porta 8000 -> 8000):** Servidor FastAPI (Python 3.11+) contendo toda a lógica de negócio, rotas e processamento de IA.
4.  **`maia-frontend` (Porta 5173 -> 5173):** Servidor Vite (React + TypeScript + Tailwind CSS) para a interface do advogado.
5.  **`maia-redis-dlp` (Porta 6379 - Interna):** Cache em memória para gerenciar estados do proxy de privacidade.
6.  **`maia-file-masker` (Interno):** Módulo Python de detecção e mascaramento de dados sensíveis (LGPD) em arquivos enviados.
7.  **`vetta-shield-proxy` (Porta 8080 -> 8080):** Proxy de segurança em Rust encarregado de interceptar uploads e mascarar CPF, CNPJ e nomes antes do envio à IA.
8.  **`maia-traefik-gateway` (Porta 80 / 443):** Gateway de roteamento reverso e balanceamento de carga.

---

## 🤖 3. Camada de IA e Provedores (`server/core/ai/`)

Centraliza toda a inteligência e integração com Large Language Models (LLMs), aplicando o *Provider Pattern* para permitir a troca dinâmica de motores de IA.

### A. `GeminiProvider` (`gemini_provider.py`)
Módulo principal de integração com o Google Gemini via SDK `google.generativeai`.

#### Principais Funções:
*   **`__init__(api_key, model_name="gemini-2.5-flash")`:**
    Configura as credenciais da API do Google, inicializa o modelo de linguagem e define as diretrizes de segurança com thresholds flexíveis (`BLOCK_NONE`) específicos para elaboração de peças jurídicas (evitando falso-positivos em temas delicados como agressões ou homicídios).
*   **`_build_prompt(prompt, context, rag_context, legal_context, user_preferences)`:**
    Compila o Prompt de Sistema com as regras de tom de voz da Maia, injeta as preferências do advogado, as fontes indexadas das Camadas RAG (Documentos do Usuário + Legislação) e as últimas 5 mensagens do histórico de conversas. Determina o indicador visual de **Nível de Confiança** (Máximo, Alto, Médio ou Baixo) com base nas fontes localizadas.
*   **`generate(prompt, context, rag_context, legal_context, **kwargs)` (Async):**
    Gera uma resposta estática a partir da chamada à API. Utiliza Regex para filtrar e remover tags de pensamento da Chain of Verification (`<verificacao>`).
*   **`generate_stream(prompt, context, rag_context, legal_context, **kwargs)` (Async Generator):**
    Mecanismo de transmissão em tempo real (streaming).
    *   *Tratamento de Pensamento (CoVE):* Captura e limpa trechos entre `<verificacao>` e `</verificacao>`.
    *   *Bypass Pró-ativo de Saudações:* Se os primeiros 14 caracteres não contiverem a tag, inicia a transmissão do texto imediatamente (evita travar o chat em saudações simples como "Olá").
    *   *Varredura Final de Segurança:* Garante que se o modelo encerrar a chamada sem fechar a tag de verificação, o buffer acumulado seja higienizado e enviado, evitando tela em branco.
    *   *Telemetria:* Reporta a contagem de tokens de entrada e saída para apuração de limites corporativos.

### B. `PresetProvider` (`preset_provider.py`)
Provedor de contingência (Plano B) acionável via variável de ambiente, garantindo funcionamento completo sem rede externa.

#### Principais Funções:
*   **`_get_preset_response(prompt)`:**
    Normaliza a pergunta (remoção de acentos e caixa baixa) e aplica correspondência difusa (*fuzzy matching*) para retornar respostas Markdown de alta fidelidade:
    *   *Cenário 1 (CPC Apelação):* Retorna prazo legal (Art. 1.003, § 5º do CPC) e elenca 3 próximos passos lógicos.
    *   *Cenário 2 (Acadêmico/Dolo vs Culpa):* Explicação teórica didática, exemplo visual (trânsito) e desafio socrático.
    *   *Cenário 3 (Vácuo Legal - Guarda de Robôs):* Reconhece a lacuna legal, integra analogicamente através do Art. 4º da LINDB (guarda de animais - STJ) e oferece soluções de blindagem contratual.
*   **`generate_stream(...)` (Async Generator):**
    Simula uma digitação de IA de forma fidedigna, dividindo a resposta em palavras e aplicando um pequeno atraso assíncrono (`asyncio.sleep(0.02)`) entre elas.

### C. `factory.py`
Gerenciador do ciclo de vida dos provedores de IA.

#### Principais Funções:
*   **`get_ai_provider()`:**
    Padrão *Singleton*. Retorna a instância ativa da IA. Se `settings.USE_PRESET_ANSWERS` estiver ativo no `.env`, instancia o `PresetProvider` de contingência. Caso contrário, monta o `GeminiProvider` protegido pelo wrapper `ResilientLLM`.

---

## 🔍 4. Arquitetura de RAG e Busca Híbrida (`server/core/rag/`)

Responsável por extrair texto, realizar o chunking semântico estruturado e resgatar documentos com grounding preciso.

```mermaid
graph LR
    Input[Arquivo / Pergunta] --> Chunking[Chunking Estruturado Penal/Cível]
    Chunking --> Embedding[SentenceTransformer paraphrase-multilingual]
    Embedding --> Index[Indexação no ChromaDB]
    
    Query[Pergunta do Advogado] --> ChromaSearch[Dense Semantic Search]
    Query --> BM25Search[Sparse BM25 Search]
    ChromaSearch --> RFF[Fusão RRF k=60]
    BM25Search --> RFF
    RFF --> Contexto[Top-K Documentos]
```

### A. `embeddings.py`
Gera as representações vetoriais de textos utilizando modelos locais de *zero cost*.

#### Principais Funções:
*   **`_get_local_model()`:**
    Carrega em memória o modelo multilingue `paraphrase-multilingual-MiniLM-L12-v2` do PyTorch (gerando vetores densos de 384 dimensões).
*   **`embed_texts(texts)` / `embed_query(query)`:**
    Codifica strings ou listas de strings em representações vetoriais normalizadas com cálculo de similaridade por cosseno (*Cosine Distance*).

### B. `pipeline.py`
O coração do pipeline RAG.

#### Principais Funções:
*   **`extract_text(file_bytes, file_type)`:**
    Lê binários de arquivos PDF, Word (.docx) ou Texto (.txt) e extrai o conteúdo bruto de texto usando o pacote de alto desempenho `fitz` (PyMuPDF).
*   **`chunk_text(text, chunk_size=1000)`:**
    Divide textos lineares baseando-se em sentenças completas, aplicando um overlap dinâmico de 10% do tamanho para manter a continuidade do contexto entre blocos.
*   **`chunk_legal_structurally(text)`:**
    **Chunking Semântico Brasileiro.** Identifica padrões estruturais legislativos (Art., §, Incisos e Alíneas). Para cada fragmento, reconstrói a hierarquia de onde o texto foi extraído e injeta um cabeçalho descritivo (ex: `[Art. 121 § 2º I]`). Isso evita a perda de contexto semântico típica de chunking por tamanho bruto.
*   **`index_document(workspace_id, doc_id, filename, text)` (Async):**
    Realiza o processamento em lotes do documento: divide estruturalmente, gera resumos de busca enriquecidos em paralelo usando chamadas assíncronas ao Gemini (`generate_chunk_summaries_in_batches`) e adiciona os vetores e metadados na coleção do ChromaDB correspondente àquele escritório.
*   **`retrieve(workspace_id, query, top_k=5, caso_id=None)` (Async):**
    Busca híbrida de documentos do escritório com **Reciprocal Rank Fusion (RRF)**:
    1.  Efetua uma busca vetorial densa de cosseno no ChromaDB.
    2.  Tokeniza e roda uma busca de palavras-chave clássica (BM25Okapi) em memória sobre o acervo.
    3.  Aplica o algoritmo RRF com constante $k=60$ para fundir as pontuações e extrair os melhores `top_k` trechos com citação de arquivo.
*   **`retrieve_legal(query, top_k=8)` (Async):**
    Efetua a busca híbrida na base legislativa global indexada (Planalto). Possui a otimização de restringir a busca do BM25 aos principais candidatos semânticos, reduzindo o tempo de processamento.

---

## 📡 5. Endpoints de API e Serviços (`server/routers/` & `services/`)

Camada fina de controllers HTTP que expõe o sistema para os clientes web e desktop.

### A. Endpoints do Chat (`routers/chat.py`)
*   **`GET /chat/history?caso_id={id}`:**
    Resgata o histórico de mensagens salvas e criptografadas em banco, filtrando de forma restrita ao workspace do advogado e escopo de caso judicial (se aplicável).
*   **`POST /chat/quick`:**
    Interface padrão de mensagens. Envia o texto, roda o RAG e orquestra a resposta final síncrona da Maia.
*   **`POST /chat/stream`:**
    Conexão SSE (*Server-Sent Events*). Roda o fluxo de processamento de RAG e transmite os blocos de caracteres em tempo real para o usuário final, calculando telemetrias de tokens consumidos no encerramento.
*   **`POST /chat/analyze`:**
    Endpoint de upload dinâmico. Recebe um arquivo (.pdf, .docx, .txt), extrai seu texto temporariamente, gera chunks de RAG e injeta a instrução do advogado para fornecer uma auditoria documental estruturada (Pontos Fortes, Atenção, Erros e Sugestões).

### B. Módulo de Lógica de Negócio (`services/chat_service.py`)
*   **`_prepare_chat_context(...)` (Async):**
    Prepara todo o contexto da conversa:
    1.  Criptografa a mensagem do usuário com AES-256 e persiste no MongoDB.
    2.  Carrega as últimas 10 interações decodificadas.
    3.  Resgata o perfil do caso (dados do cliente, prazos).
    4.  Executa a função de desvio rápido de saudações (`_is_greeting`): se for apenas conversa fiada ("Bom dia!"), pula a busca do RAG para diminuir a latência do primeiro chunk em até 95%.
    5.  Aciona a busca híbrida vetorial.
*   **`_process_maia_save_tag(...)` (Async):**
    Varre a resposta da IA em busca de comandos especiais (ex: `<!-- MAIA_SAVE: peticao_inicial -->` delimitados por `[INICIO_PECA]` e `[FIM_PECA]`). Caso identificados, cria e salva automaticamente o documento na base estruturada de **Peças Jurídicas** do advogado.
