<div align="center">
  <img src="./client/public/maia-avatar.png" alt="Maia" width="110" />
  <h1>Maia · Project Themis</h1>
  <p><strong>An AI workspace for law firms: chat grounded in your own documents, legal research, case and deadline management, and document generation.</strong></p>

  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/React_18-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" />
  <img src="https://img.shields.io/badge/MongoDB-4EA94B?style=for-the-badge&logo=mongodb&logoColor=white" />
  <img src="https://img.shields.io/badge/ChromaDB-RAG-FF6F00?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" />
  <img src="https://img.shields.io/badge/Rust-000000?style=for-the-badge&logo=rust&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" />
</div>

---

## The problem it solves

Generic chatbots invent case law. Lawyers need answers that point back to the documents and statutes they actually rely on, plus the boring parts of practice (deadlines, clients, cases, drafts) in one place. Maia is an MVP that tackles both:

- **Grounded answers:** the assistant retrieves passages from the firm's own PDFs and from a legal knowledge base before answering, instead of relying on the model's memory.
- **Practice management:** cases, clients, deadlines, legal drafts, team and audit trail in the same app.
- **Data protection first:** sensitive fields are encrypted at rest and a DLP proxy (experimental) masks personal data before it leaves the network.

## Highlights

- **Hybrid RAG (dense + BM25 with Reciprocal Rank Fusion):** `server/core/rag/pipeline.py` combines ChromaDB semantic search with BM25 keyword search and merges the rankings with RRF, both for workspace documents and for the global legal base. Legal texts are chunked by structure (articles), not just by size.
- **Local embeddings, zero API cost:** `paraphrase-multilingual-MiniLM-L12-v2` via `sentence-transformers`.
- **Resilient LLM layer:** a provider factory plus a `ResilientLLM` wrapper that falls back across providers, streaming support, and a preset-answers provider as a last-resort contingency for live demos.
- **Legal data sources:** scrapers for Brazilian federal legislation, a DataJud client and a jurisprudence search module, with a background updater.
- **Documents out:** DOCX and PDF generation for drafts (`python-docx`, WeasyPrint).
- **Security:** JWT auth with bcrypt, AES-GCM field encryption, Redis-backed rate limiting, audit log.
- **RPA (experimental):** a Playwright engine with page objects for the PJe court portal.
- **E-signature:** pluggable providers (Clicksign and a mock).
- **Vetta Shield DLP proxy (experimental):** a Rust (hyper/tokio) HTTP proxy that masks CPF numbers, with a Python OCR sidecar stub for files.
- **Desktop build:** Tauri wrapper for the React client and a Rust launcher.
- **Tests:** pytest suites for auth, RAG, regex and telemetry, plus stress tests (memory, RAG precision, RPA boundaries); Vitest on the client.

> **Demo mode:** by default `OAB_DEMO_MODE=True`, which exposes only health, chat and documents (the AI core). Set it to `False` to enable the full platform (auth, cases, clients, deadlines, drafts, dashboard, audit, workspaces, templates, websockets).

## Architecture

```mermaid
flowchart LR
    U((Lawyer)) --> FE[React 18 + Vite + Tailwind<br/>web or Tauri desktop]
    FE -->|REST / WebSocket| API[FastAPI backend]
    API --> DB[(MongoDB<br/>Motor async)]
    API --> RAG[Hybrid RAG<br/>dense + BM25 + RRF]
    RAG --> VEC[(ChromaDB)]
    RAG --> EMB[Local embeddings<br/>MiniLM multilingual]
    API --> LLM[ResilientLLM<br/>Gemini + fallbacks]
    API --> LEGAL[Legal sources<br/>legislation · DataJud · jurisprudence]
    API --> DOCS[DOCX / PDF generator]
    API --> SIGN[E-signature<br/>Clicksign / mock]
    API --> RPA[Playwright RPA<br/>PJe - experimental]
    API -. outbound traffic .-> DLP[Vetta Shield<br/>Rust DLP proxy - experimental]
    DLP --> REDIS[(Redis)]
    DLP --> OCR[File masker sidecar]
```

## Run it in one command

Requirements: Docker with Docker Compose v2 and a Google Gemini API key.

```bash
cp .env.example .env    # then set GEMINI_API_KEY and the secrets
docker compose up -d --build
```

Or generate strong secrets automatically and use them directly:

```bash
python generate_secrets.py && docker compose --env-file .env.production up -d --build
```

| Service | URL |
|---|---|
| Web app | http://localhost:5173 |
| API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

A `render.yaml` blueprint is included for deploying the backend on Render; environment variables are set in the Render dashboard, never in the repository.

## Screenshots

> 📌 **Screenshot placeholder:** chat with cited sources.
>
> 📌 **Screenshot placeholder:** dashboard / cases.
>
> 📌 **GIF placeholder:** uploading a PDF and asking a question about it.

## Project structure

```text
project-maia/
├── server/            # FastAPI: routers, services, models, core (ai, rag, legal, documents, rpa, security, signatures)
│   ├── rust_core/     # Rust crates: DLP bindings, sign bridge, launcher, monitor
│   └── tests/         # pytest + stress tests
├── client/            # React 18 + Vite + Tailwind + React Query
├── dlp-proxy/         # Vetta Shield (Rust) + OCR file-masker sidecar
├── src-tauri/         # desktop wrapper
├── docker-compose.yml # MongoDB, ChromaDB, backend, frontend, Redis, DLP proxy
└── render.yaml        # Render blueprint
```

## Tech stack

**Backend:** Python, FastAPI, Pydantic, Motor/MongoDB, ChromaDB, sentence-transformers, rank-bm25, Google Generative AI, PyMuPDF, python-docx, WeasyPrint, Playwright, cryptography (AES-GCM), PyJWT, bcrypt, Redis  
**Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Query, Framer Motion, Recharts  
**Systems:** Rust (hyper, tokio), Tauri, Docker Compose, GitHub Actions, Render

## Status

MVP. The AI core (grounded chat and documents) is the most mature part; RPA, the DLP proxy and the OCR sidecar are experimental.

| Metric | Value |
|---|---|
| Firms / users | _to be filled in_ |
| Documents indexed | _to be filled in_ |

## License

[MIT](LICENSE) © Samuel Miranda · built at [Vetta Hub](https://www.vettahub.com.br/)

---

## 🇧🇷 Resumo em português

**Maia (Projeto Themis)** é um MVP de plataforma jurídica com IA: chat que responde com base nos documentos do escritório e na base legal (RAG híbrido com busca semântica + BM25), gestão de casos, clientes e prazos, geração de peças em DOCX/PDF e criptografia de dados sensíveis. Backend em FastAPI, frontend em React, MongoDB e ChromaDB, tudo subindo com `docker compose up -d --build`. RPA no PJe e o proxy DLP em Rust ainda são experimentais.