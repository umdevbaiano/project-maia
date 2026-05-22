from datetime import datetime, timezone
import logging
import time
import re
from typing import Optional, AsyncGenerator
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from core.ai.base import AIProvider
from core.ai.orchestrator import MaiaOrchestrator
from core.rag import pipeline as rag
from core.security.encryption import encrypt_field, decrypt_field
from models.peca import TipoPeca
from services import peca_service

logger = logging.getLogger(__name__)

COLLECTION_NAME = "chat_history"

def _serialize_message(doc: dict) -> dict:
    if not doc:
        return {}
    
    doc["id"] = str(doc.pop("_id"))
    if isinstance(doc.get("timestamp"), datetime):
        doc["timestamp"] = doc["timestamp"].isoformat()
    
    if doc.get("content"):
        doc["content"] = decrypt_field(doc["content"])
        
    doc.pop("workspace_id", None)
    doc.pop("user_id", None)
    return doc

async def _process_maia_save_tag(
    reply: str,
    db: AsyncIOMotorDatabase,
    workspace_id: str,
    user_id: str,
    caso_id: Optional[str] = None,
) -> tuple[str, Optional[str]]:
    match = re.search(r'<!--\s*MAIA_SAVE:\s*(.*?)\s*-->', reply)
    if not match:
        return reply, None

    tag_value = match.group(1).strip()
    try:
        tipo = TipoPeca(tag_value)
        payload_match = re.search(r'\[INICIO_PECA\](.*?)\[FIM_PECA\]', reply, re.DOTALL)
        clean_payload = (
            payload_match.group(1).strip() if payload_match
            else re.sub(r'<!--\s*MAIA_SAVE:\s*.*?\s*-->', '', reply).strip()
        )
        
        await peca_service.save_peca_direct(
            db, workspace_id, user_id, tipo,
            titulo=tipo.value.replace('_', ' ').title(),
            conteudo=clean_payload, caso_id=caso_id
        )
        
        success_msg = "\n\n\u2705 *Peça salva automaticamente no sistema em **Peças Jurídicas**.*"
        clean_reply = reply.replace('[INICIO_PECA]', '').replace('[FIM_PECA]', '')
        clean_reply = re.sub(r'<!--\s*MAIA_SAVE:\s*.*?\s*-->', '', clean_reply).strip()
        
        return clean_reply + success_msg, success_msg
    except ValueError:
        return reply, None

async def get_chat_history(
    db: AsyncIOMotorDatabase,
    workspace_id: str,
    caso_id: Optional[str] = None,
) -> list[dict]:
    query = {"workspace_id": workspace_id, "caso_id": caso_id} if caso_id else {"workspace_id": workspace_id, "caso_id": {"$exists": False}}
    cursor = db[COLLECTION_NAME].find(query).sort("timestamp", 1)
    return [_serialize_message(doc) async for doc in cursor]

async def _get_case_context(db: AsyncIOMotorDatabase, caso_id: str, workspace_id: str) -> str:
    try:
        caso = await db["casos"].find_one({"_id": ObjectId(caso_id), "workspace_id": workspace_id})
        if not caso:
            return ""

        context = [
            "📋 CONTEXTO DO PROCESSO (chat vinculado):",
            f"- Título: {caso.get('titulo', 'N/A')}",
            f"- Número: {caso.get('numero', 'N/A')}",
            f"- Tipo: {caso.get('tipo', 'N/A')}",
            f"- Status: {caso.get('status', 'N/A')}",
            f"- Descrição: {caso.get('descricao', 'N/A')}"
        ]

        if caso.get("cliente_id"):
            cliente = await db["clientes"].find_one({"_id": ObjectId(caso["cliente_id"])})
            if cliente:
                context.append(f"- Cliente: {cliente.get('nome', 'N/A')}")
                context.append(f"- Documento: {cliente.get('documento', 'N/A')}")

        prazos = db["prazos"].find({"caso_id": caso_id, "workspace_id": workspace_id}).sort("data_limite", 1).limit(5)
        prazos_list = [f"  • {p.get('titulo', 'N/A')} — {p.get('data_limite', 'N/A')} ({p.get('status', 'N/A')})" async for p in prazos]
        
        if prazos_list:
            context.append("- Prazos vinculados:")
            context.extend(prazos_list)

        return "\n".join(context) + "\n\nResponda SEMPRE considerando os dados deste processo. Se o advogado perguntar algo genérico, relacione ao caso quando possível.\n"

    except Exception as e:
        logger.warning("Error building case context: %s", e)
        return ""

def _is_greeting(message: str) -> bool:
    """Check if the message is a simple greeting or smalltalk to short-circuit RAG retrieval."""
    msg = message.strip().lower()
    
    # Ignore empty or punctuation-only messages
    if not msg or re.match(r'^[\s?!.,;:\-_]+$', msg):
        return True
        
    # Remove common punctuation for greeting classification (e.g. "olá, tudo bem?" -> "olá tudo bem")
    msg_clean = re.sub(r'[,;.!\-_?]', ' ', msg)
    msg_clean = re.sub(r'\s+', ' ', msg_clean).strip()
    
    # If the normalized message is longer than 60 characters, it is likely not a simple greeting/small talk
    if len(msg_clean) > 60:
        return False
        
    # Common conversational / greeting patterns in Portuguese & English
    greetings_patterns = [
        r'^(oi|ol[aá]|bom\s+dia|boa\s+tarde|boa\s+noite)$',
        r'^(como\s+vai|tudo\s+bem|tudo\s+bom|e\s+a[ií])$',
        r'^(est[aá]\s+tudo\s+bem\s+por\s+a[ií])$',
        r'^(ol[aá]\s+como\s+vai)$',
        r'^(oi\s+tudo\s+bem)$',
        r'^(quem\s+[eé]\s+voc?[eê])$',
        r'^(o\s+que\s+voc?[eê]\s+faz)$',
        r'^(ajuda)$',
        r'^help$',
        r'^hello$',
        r'^hi$'
    ]
    
    # Check if the message matches any of the patterns
    for pattern in greetings_patterns:
        if re.search(pattern, msg_clean):
            return True
            
    return False

async def _prepare_chat_context(
    db: AsyncIOMotorDatabase,
    message: str,
    workspace_id: str,
    user_id: str,
    caso_id: Optional[str] = None,
):
    start_time = time.perf_counter()
    collection = db[COLLECTION_NAME]

    user_message = {
        "role": "user",
        "content": encrypt_field(message),
        "timestamp": datetime.now(timezone.utc),
        "workspace_id": workspace_id,
        "user_id": user_id,
    }
    if caso_id:
        user_message["caso_id"] = caso_id
    await collection.insert_one(user_message)

    history_query = {"workspace_id": workspace_id, "caso_id": caso_id} if caso_id else {"workspace_id": workspace_id, "caso_id": {"$exists": False}}
    cursor = collection.find(history_query).sort("timestamp", -1).limit(10)
    
    context = []
    async for doc in cursor:
        content = decrypt_field(doc["content"]) if doc.get("content") else ""
        context.append({"role": doc["role"], "content": content})
    context.reverse()
    
    db_history_time = time.perf_counter() - start_time

    case_context_start = time.perf_counter()
    case_context_str = await _get_case_context(db, caso_id, workspace_id) if caso_id else ""
    case_context_time = time.perf_counter() - case_context_start

    rag_chunks, legal_chunks = [], []
    rag_start = time.perf_counter()
    is_greeting_msg = _is_greeting(message)
    if is_greeting_msg:
        logger.info("Message classified as greeting/smalltalk. Bypassing RAG retrieval to minimize latency.")
    else:
        try:
            search_query = f"{case_context_str[:200]} {message}" if case_context_str else message
            result = await rag.retrieve_hybrid(workspace_id, search_query)
            rag_chunks = result.get("workspace", [])
            legal_chunks = result.get("legal", [])
        except Exception as e:
            logger.warning("RAG retrieval failed: %s", e)
    rag_time = time.perf_counter() - rag_start

    full_prompt = f"{case_context_str}\n{message}" if case_context_str else message
    
    total_prep_time = time.perf_counter() - start_time
    logger.info(
        "[_prepare_chat_context] Bypassed RAG: %s | DB History: %.2fms | Case Context: %.2fms | RAG retrieval: %.2fms | Total prep: %.2fms",
        is_greeting_msg, db_history_time * 1000, case_context_time * 1000, rag_time * 1000, total_prep_time * 1000
    )
    return collection, context, full_prompt, rag_chunks, legal_chunks

async def send_message(
    db: AsyncIOMotorDatabase,
    message: str,
    ai_provider: AIProvider,
    workspace_id: str,
    user_id: str,
    caso_id: Optional[str] = None,
) -> str:
    collection, context, full_prompt, rag_chunks, _ = await _prepare_chat_context(
        db, message, workspace_id, user_id, caso_id
    )

    orchestrator = MaiaOrchestrator(ai_provider)
    ai_reply = await orchestrator.chat(full_prompt, context, rag_context=rag_chunks)
    ai_reply, _ = await _process_maia_save_tag(ai_reply, db, workspace_id, user_id, caso_id)

    ai_message = {
        "role": "ai",
        "content": encrypt_field(ai_reply),
        "timestamp": datetime.now(timezone.utc),
        "workspace_id": workspace_id,
        "user_id": "maia",
    }
    if caso_id:
        ai_message["caso_id"] = caso_id
    await collection.insert_one(ai_message)

    return ai_reply

async def send_message_stream(
    db: AsyncIOMotorDatabase,
    message: str,
    ai_provider: AIProvider,
    workspace_id: str,
    user_id: str,
    caso_id: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    start_total = time.perf_counter()
    collection, context, full_prompt, rag_chunks, legal_chunks = await _prepare_chat_context(
        db, message, workspace_id, user_id, caso_id
    )

    from services.saas_service import record_ai_telemetry
    async def usage_cb(in_t, out_t):
        await record_ai_telemetry(db, workspace_id, in_t, out_t, route="chat_stream")

    full_reply = ""
    chunk_count = 0
    first_chunk_time = None
    stream_start = time.perf_counter()
    
    async for chunk in ai_provider.generate_stream(
        full_prompt, context, rag_context=rag_chunks, legal_context=legal_chunks, usage_callback=usage_cb
    ):
        if first_chunk_time is None:
            first_chunk_time = time.perf_counter() - stream_start
        full_reply += chunk
        chunk_count += 1
        yield chunk

    stream_duration = time.perf_counter() - stream_start
    save_tag_start = time.perf_counter()
    full_reply, success_msg = await _process_maia_save_tag(full_reply, db, workspace_id, user_id, caso_id)
    if success_msg:
        yield success_msg
    save_tag_time = time.perf_counter() - save_tag_start

    db_save_start = time.perf_counter()
    ai_message = {
        "role": "ai",
        "content": encrypt_field(full_reply),
        "timestamp": datetime.now(timezone.utc),
        "workspace_id": workspace_id,
        "user_id": "maia",
    }
    if caso_id:
        ai_message["caso_id"] = caso_id
    await collection.insert_one(ai_message)
    db_save_time = time.perf_counter() - db_save_start

    total_duration = time.perf_counter() - start_total
    logger.info(
        "[send_message_stream] First chunk: %.2fms | Stream total: %.2fms (%d chunks) | Save tag processing: %.2fms | DB Save: %.2fms | Total request time: %.2fms",
        (first_chunk_time or 0.0) * 1000, stream_duration * 1000, chunk_count, save_tag_time * 1000, db_save_time * 1000, total_duration * 1000
    )

async def clear_chat_history(
    db: AsyncIOMotorDatabase,
    workspace_id: str,
    caso_id: Optional[str] = None,
) -> int:
    query = {"workspace_id": workspace_id, "caso_id": caso_id} if caso_id else {"workspace_id": workspace_id, "caso_id": {"$exists": False}}
    result = await db[COLLECTION_NAME].delete_many(query)
    return result.deleted_count


async def analyze_document_stream(
    db: AsyncIOMotorDatabase,
    file_bytes: bytes,
    file_type: str,
    filename: str,
    instruction: str,
    ai_provider,
    workspace_id: str,
    user_id: str,
) -> AsyncGenerator[str, None]:
    """
    Analyze an uploaded document with a specific instruction.
    Extracts text, chunks it, and passes as temporary RAG context.
    Does NOT permanently index the document — it's an on-the-fly analysis.
    """
    collection = db[COLLECTION_NAME]

    # Save user message to history
    user_content = f"📄 [{filename}] {instruction}"
    user_message = {
        "role": "user",
        "content": encrypt_field(user_content),
        "timestamp": datetime.now(timezone.utc),
        "workspace_id": workspace_id,
        "user_id": user_id,
    }
    await collection.insert_one(user_message)

    # Extract and chunk the document text
    text = rag.extract_text(file_bytes, file_type)
    if not text.strip():
        error_msg = "Não foi possível extrair texto deste documento. Verifique se o arquivo não está protegido ou corrompido."
        yield error_msg
        return

    chunks = rag.chunk_text(text, chunk_size=1500)

    # Build the analysis prompt with document context
    analysis_prompt = (
        f"O usuário enviou o documento '{filename}' ({file_type.upper()}, {len(text)} caracteres, "
        f"{len(chunks)} fragmentos) com a seguinte instrução:\n\n"
        f"📋 INSTRUÇÃO DO USUÁRIO: {instruction}\n\n"
        f"Analise o documento conforme solicitado. Siga o protocolo de ANÁLISE DE DOCUMENTOS "
        f"definido nas suas diretrizes."
    )

    # Get conversation history for context
    cursor = collection.find({"workspace_id": workspace_id, "caso_id": {"$exists": False}}).sort("timestamp", -1).limit(5)
    context = []
    async for doc in cursor:
        content = decrypt_field(doc["content"]) if doc.get("content") else ""
        context.append({"role": doc["role"], "content": content})
    context.reverse()

    # Also retrieve relevant legislation for cross-referencing
    legal_chunks = []
    try:
        result = await rag.retrieve_hybrid(workspace_id, instruction)
        legal_chunks = result.get("legal", [])
    except Exception:
        pass

    # Format document chunks as RAG context
    doc_chunks = [f"[Doc: {filename}] {chunk}" for chunk in chunks[:20]]  # Cap at 20 chunks

    full_reply = ""
    async for chunk in ai_provider.generate_stream(
        analysis_prompt, context, rag_context=doc_chunks, legal_context=legal_chunks,
    ):
        full_reply += chunk
        yield chunk

    # Save AI reply to history
    ai_message = {
        "role": "ai",
        "content": encrypt_field(full_reply),
        "timestamp": datetime.now(timezone.utc),
        "workspace_id": workspace_id,
        "user_id": "maia",
    }
    await collection.insert_one(ai_message)
