# Enterprise IT Support Agentic RAG Copilot

An AI-powered **IT Support Copilot** that answers employee questions from your **private company knowledge base first**, verifies whether the retrieved evidence is actually good enough, and falls back to **live web search only when needed**—with full step-by-step trace transparency, citations, and cloud audit logging.

---

## At a Glance

| Question | Answer |
| :--- | :--- |
| **What does it do?** | Answers enterprise IT support questions (VPN, MFA, password resets, laptops, vendor outages) using a self-correcting Agentic RAG pipeline. |
| **Why "Agentic"?** | Instead of blindly answering from retrieved chunks, a **LangGraph** agent *routes*, *grades*, *rewrites*, and *decides* whether to answer from private docs, search the web, or abstain. |
| **What makes it trustworthy?** | Every response shows its **source** (`Private KB`, `External Web`, or `Insufficient Evidence`), **citations**, **live reasoning trace**, and logs the execution to **AWS DynamoDB**. |
| **Can I add my own docs?** | Yes—authenticated admins can upload `PDF`, `DOCX`, `MD`, or `TXT` files (up to 10 MB) right from the web UI or `POST /api/ingest`. |

---

## How It Works (LangGraph Workflow)

```mermaid
flowchart TD
    Q["User Question"] --> R["1. Route Question"]
    R -- "Casual chat" --> D["Direct Answer"]
    R -- "IT / Policy" --> KB["2. Retrieve Private KB (Pinecone)"]
    KB --> G1["3. Grade KB Evidence"]
    G1 -- "Good" --> A1["Grounded Answer (Private KB)"]
    G1 -- "Weak" --> W["4. Web Fallback (Tavily Search)"]
    W --> G2["Grade Web Evidence"]
    G2 -- "Good" --> A2["Grounded Answer (Web Search)"]
    G2 -- "Weak & retries left" --> RW["5. Rewrite Query"]
    RW --> KB
    G2 -- "Max retries hit" --> INS["Insufficient Evidence"]
    D & A1 & A2 & INS --> LOG["Log Execution to AWS DynamoDB"]
```

---

## Key Features

- **Private Knowledge First** — Retrieves the top `k` (default `4`) semantically similar chunks from **Pinecone** using `sentence-transformers/all-MiniLM-L6-v2` (384-dim embeddings).
- **Evidence Grading & Self-Correction** — Uses **Groq** LLM structured JSON grading to filter weak context, rewrite queries, and retry (up to `MAX_RETRIES`, default `2`).
- **Controlled Web Fallback** — Calls **Tavily** web search only when internal documentation cannot answer the question.
- **Admin-Secured Document Ingestion** — Uploads `PDF`, `DOCX`, `TXT`, or `MD` files (max 10 MB), splits them into 900-char chunks (120-char overlap), embeds them, and indexes them into Pinecone via `x-admin-key`.
- **Cloud Audit Logging** — Records every query, chosen source, UTC timestamp, and execution trace in **AWS DynamoDB**.
- **Interactive Web Studio** — FastAPI + Jinja2 frontend featuring a Mocha Brown / Champagne Gold / Burnt Amber editorial design, Markdown rendering (sanitized with DOMPurify), live **Agent Trace** inspector, drag-and-drop upload modal, and responsive mobile layout.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Agent Orchestration** | LangGraph, LangChain |
| **LLM** | Groq (`openai/gpt-oss-20b` default, configurable) |
| **Embeddings & Vector DB** | Hugging Face `all-MiniLM-L6-v2` (384-dim), Pinecone (Serverless) |
| **Web Search Fallback** | Tavily Search API |
| **Backend API** | FastAPI, Uvicorn, Pydantic Settings |
| **Document Loaders** | PyPDF, python-docx, TextLoader, RecursiveCharacterTextSplitter |
| **Audit Database** | AWS DynamoDB (`boto3`) |
| **Frontend** | HTML5, CSS3, Vanilla JS, Jinja2, Marked, DOMPurify |

---

## Project Structure

```text
Agentic_RAG_Project/
├── app/
│   ├── main.py                 # FastAPI app, static/template mounting, DynamoDB startup check
│   ├── api/
│   │   └── routes.py           # /api/health, /api/chat, /api/ingest endpoints
│   ├── core/
│   │   ├── config.py           # Pydantic settings loaded from .env
│   │   └── logging.py          # Logging configuration
│   ├── rag/
│   │   ├── state.py            # LangGraph state & structured output schemas
│   │   ├── vectorstore.py      # Pinecone index setup, embeddings, retriever
│   │   └── workflow.py         # Full Agentic RAG graph & ask() entrypoint
│   └── services/
│       ├── ingestion.py        # File loading (.pdf, .docx, .md, .txt) & chunking
│       └── audit.py            # AWS DynamoDB audit table verification & writer
├── data/
│   └── sample_kb/              # Sample IT handbook & service desk runbook
├── static/
│   ├── css/style.css           # Editorial luxury design system
│   └── js/app.js               # Chat, trace inspector, health check & upload modal logic
├── templates/
│   └── index.html              # Single-page Copilot Studio UI
├── ingest_sample_kb.py         # One-command script to index data/sample_kb/ into Pinecone
├── run.py                      # Starts Uvicorn dev server on http://127.0.0.1:8000
├── test_dynamodb.py            # Standalone DynamoDB connectivity check
├── requirements.txt            # Python dependencies
└── .env                        # Environment variables (never commit!)
```

---

## Quick Start

### 1. Create & Activate a Virtual Environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file in the project root:

| Variable | Description | Default |
| :--- | :--- | :--- |
| `GROQ_API_KEY` | Groq API key for LLM routing, grading & generation | *(required)* |
| `GROQ_MODEL` | Groq model ID | `openai/gpt-oss-20b` |
| `TAVILY_API_KEY` | Tavily API key for web search fallback | *(required)* |
| `PINECONE_API_KEY` | Pinecone API key | *(required)* |
| `PINECONE_INDEX_NAME` | Pinecone index name (auto-created if missing) | `fde-it-support-rag` |
| `PINECONE_NAMESPACE` | Namespace for company KB vectors | `company-it-kb` |
| `ADMIN_API_KEY` | Secret required in `x-admin-key` header for `/api/ingest` | `change-me` *(must change)* |
| `AWS_REGION` | AWS region for DynamoDB | `ap-south-1` |
| `DYNAMODB_AUDIT_TABLE` | Existing DynamoDB table name for audit logs | `enterprise-copilot-audit` |
| `TOP_K` | Number of chunks retrieved per KB query | `4` |
| `MAX_RETRIES` | Max query-rewrite retries when evidence is weak | `2` |

> **AWS Credentials:** `boto3` uses the standard AWS credential chain (environment variables, `~/.aws/credentials`, or IAM role). Ensure the DynamoDB table exists with partition key `audit_id`.

### 3. Index the Sample Knowledge Base

```powershell
python ingest_sample_kb.py
```

This loads the markdown files in `data/sample_kb/`, chunks them, generates 384-dim embeddings, and uploads them to Pinecone.

### 4. Run the Application

```powershell
python run.py
```

Open **http://127.0.0.1:8000** in your browser. Interactive API docs are also available at **http://127.0.0.1:8000/docs**.

---

## API Reference

### `GET /api/health`
Checks whether the service is online.
```json
{
  "status": "ok",
  "service": "Enterprise IT Support Agentic RAG Copilot"
}
```

### `POST /api/chat`
Runs a question through the Agentic RAG workflow and logs the execution to DynamoDB.

**Request:**
```json
{
  "question": "How do I connect to the company VPN?"
}
```
*(Length: `2`–`3000` characters)*

**Response:**
```json
{
  "answer": "...",
  "source_used": "private_kb",
  "trace": ["Router → KB", "Private KB retrieval → 4 chunks", "KB evidence grade → GOOD", "Answer generation → PRIVATE KB"],
  "citations": [{ "title": "company_it_handbook.md", "url": "", "type": "private_kb" }],
  "rewritten_query": "How do I connect to the company VPN?"
}
```

### `POST /api/ingest`
Uploads, chunks, embeds, and indexes a company document into Pinecone.

- **Header:** `x-admin-key: <ADMIN_API_KEY>`
- **Body:** `multipart/form-data` with `file` (`.pdf`, `.txt`, `.md`, or `.docx`, max `10 MB`)

**Response:**
```json
{
  "message": "Document indexed successfully",
  "original_filename": "vpn_guide.pdf",
  "stored_filename": "<uuid>.pdf",
  "file_size_bytes": 124830,
  "chunks_created": 14,
  "vectors_created": 14
}
```

---

## Security Notes

- Never commit `.env` or API keys to Git.
- Always set a strong `ADMIN_API_KEY`—`/api/ingest` rejects requests while it remains `"change-me"` or empty.
- Upload filenames are replaced with server-generated UUIDs and validated by extension and size (10 MB limit).
- Markdown answers are sanitized client-side with **DOMPurify** before rendering.


# Pushing DOCKER Image to AWS ECR 
Building DockerFile (Docker Image) :  docker build -t agentic-rag-copilot .

After the Build Succeeds :
docker run --rm -p 8080:8080 --env-file .env agentic-rag-copilot

After the Container is Running : Check whether all components work.

ON AWS : Create a private , immutable , ECR repository:Successfully created private repository, agentic-rag-copilot(repository name) !

Open The Created repository and go on "View Push Commands" and paste the commands in your powershell
-> Check Whether the IAM user has the permissions to push the docker image to the ECR repository (Error: Unable to locate the credential provider ... -> Make sure you have logged in to ECR)

then TAG the image : docker push AWSACCOUNTID.dkr.ecr.ap-south-1.amazonaws.com/agentic-rag-copilot:latest

Push the Image to ECR: docker push AWSACCOUNTID.dkr.ecr.ap-south-1.amazonaws.com/agentic-rag-copilot:latest

# AWS LAMBDA
-> Create a Lambda EventFunction and choose "Container image" , name the function and select the Container Image URI with latest tag, create the function.

-> Configure the lambda execution role : give access to ECR and DynamoDB.

-> Configure General Lambda Configurations like:
What does Timeout = 2 minutes mean?
Timeout is the maximum time AWS Lambda allows your application to execute one invocation before AWS forcibly stops it.

### Next step: Configure environment variables :

Lambda → agentic-rag-copilot → Configuration → Environment variables → Edit

Add these variables:
Key	Value
GROQ_MODEL	openai/gpt-oss-20b
PINECONE_INDEX_NAME	fde-it-support-rag
PINECONE_NAMESPACE	company-it-kb
EMBEDDING_MODEL	sentence-transformers/all-MiniLM-L6-v2
DYNAMODB_AUDIT_TABLE	enterprise-copilot-audit
UPLOAD_DIR	/tmp/uploads
APP_ENV	production

### Test the LambdaFunction as given in file aws_lambda_tests.py





