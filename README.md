# Enterprise IT Support Agentic RAG Copilot

An AI-powered **Enterprise IT Support Copilot** that answers employee questions using a private company knowledge base first, evaluates retrieved evidence, and falls back to live web search when internal documentation is insufficient.

Built with **LangGraph, LangChain, Groq, Pinecone, Hugging Face, Tavily, FastAPI, and AWS Lambda**, the application provides source transparency, execution traces, document ingestion, and cloud audit logging.

## At a Glance

| Feature | Description |
|---|---|
| Private Knowledge First | Retrieves relevant company documents from Pinecone before considering external sources. |
| Agentic Workflow | Uses LangGraph to route, retrieve, grade, rewrite, and decide how to answer questions. |
| Evidence Evaluation | Evaluates retrieved context using the LLM before generating an answer. |
| Web Fallback | Uses Tavily when private knowledge is insufficient. |
| Source Transparency | Displays the selected source, citations, and execution trace. |
| Document Ingestion | Allows authenticated administrators to upload PDF, DOCX, TXT, and MD documents. |
| Audit Logging | Records questions, selected sources, timestamps, and execution traces in DynamoDB. |
| Cloud Deployment | Runs as a Docker container on AWS Lambda behind API Gateway. |

## How It Works

```mermaid
flowchart TD
    Q["User Question"] --> R["1. Route Question"]
    R --> D["Direct Answer"]
    R --> KB["2. Retrieve Private KB"]
    KB --> G["3. Grade KB Evidence"]
    G -->|Good| A["Generate Private KB Answer"]
    G -->|Weak| W["4. Tavily Web Search"]
    W --> WG["Grade Web Evidence"]
    WG -->|Good| WA["Generate Web Answer"]
    WG -->|Weak| RW["5. Rewrite Query"]
    RW --> KB
    WG -->|Retries Exhausted| I["Insufficient Evidence"]
    D --> L["Audit Logging"]
    A --> L
    WA --> L
    I --> L
    L --> DB["AWS DynamoDB"]
```

## Key Features

### 1. Private Knowledge First
- Uses Pinecone as the vector database.
- Retrieves the top `k` semantically relevant document chunks.
- Uses `sentence-transformers/all-MiniLM-L6-v2` embeddings.
- Embedding dimension: 384.
- Default retrieval count: `TOP_K=4`.

### 2. Evidence Grading and Self-Correction
- Uses LangGraph to orchestrate the RAG workflow.
- Evaluates whether retrieved evidence is sufficient to answer the question.
- Uses plain-text `GOOD` / `WEAK` grading responses.
- Rewrites queries and retries retrieval when evidence is insufficient.
- Default maximum retries: `MAX_RETRIES=2`.

### 3. Controlled Web Fallback
- Uses Tavily Search API.
- Invokes web search when private knowledge does not provide sufficient evidence.
- Evaluates web evidence before generating the final answer.
- Returns an insufficient-evidence response when reliable evidence cannot be found.

### 4. Admin-Secured Document Ingestion
- Supports PDF, DOCX, TXT, and MD files.
- Maximum upload size: 10 MB.
- Splits documents into chunks of approximately 900 characters with 120-character overlap.
- Generates embeddings and stores document vectors in Pinecone.
- Protects ingestion using the `x-admin-key` HTTP header.

### 5. Cloud Audit Logging
Stores execution information in AWS DynamoDB, including:
- User question.
- Selected answer source.
- UTC timestamp.
- Execution trace.
- Request status.

### 6. Interactive Web Studio
- FastAPI and Jinja2 frontend.
- Responsive chat interface.
- Markdown answer rendering.
- DOMPurify sanitization.
- Live Agent Trace inspector.
- Drag-and-drop document upload.
- Mocha Brown, Champagne Gold, and Burnt Amber visual theme.

## Tech Stack

| Layer | Technology |
|---|---|
| Agent Orchestration | LangGraph, LangChain |
| LLM | Groq (`openai/gpt-oss-20b`) |
| Embeddings | Hugging Face Sentence Transformers |
| Vector Database | Pinecone Serverless |
| Web Search | Tavily |
| Backend | FastAPI, Uvicorn, Pydantic Settings |
| Document Processing | PyPDF, python-docx, TextLoader |
| Audit Database | AWS DynamoDB |
| Cloud Compute | AWS Lambda |
| Container Registry | AWS ECR |
| API Gateway | AWS API Gateway HTTP API |
| Frontend | HTML5, CSS3, JavaScript, Jinja2 |
| Markdown Rendering | Marked, DOMPurify |

## Project Structure

```text
Agentic_RAG_Project/
│
├── app/
│   ├── main.py
│   ├── api/
│   │   └── routes.py
│   ├── core/
│   │   ├── config.py
│   │   └── logging.py
│   ├── rag/
│   │   ├── state.py
│   │   ├── vectorstore.py
│   │   └── workflow.py
│   └── services/
│       ├── ingestion.py
│       └── audit.py
│
├── data/
│   └── sample_kb/
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
├── templates/
│   └── index.html
│
├── ingest_sample_kb.py
├── upload_document.py
├── aws_lambda_tests.py
├── test_dynamodb.py
├── run.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .env
└── README.md
```

## Quick Start: Local Development

### 1. Clone the Repository

```powershell
git clone https://github.com/DHRUVRAJPUTTT/Production-Ready-End-to-End-Agentic-RAG-Project.git

cd Production-Ready-End-to-End-Agentic-RAG-Project
```

### 2. Create and Activate a Virtual Environment

```powershell
python -m venv .venv

.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root.

| Variable | Description | Default |
|---|---|---|
| `GROQ_API_KEY` | Groq API key | Required |
| `GROQ_MODEL` | Groq model identifier | `openai/gpt-oss-20b` |
| `TAVILY_API_KEY` | Tavily API key | Required |
| `PINECONE_API_KEY` | Pinecone API key | Required |
| `PINECONE_INDEX_NAME` | Pinecone index | `fde-it-support-rag` |
| `PINECONE_NAMESPACE` | Pinecone namespace | `company-it-kb` |
| `ADMIN_API_KEY` | Admin authentication secret | Must be changed |
| `DYNAMODB_AUDIT_TABLE` | DynamoDB audit table | `enterprise-copilot-audit` |
| `TOP_K` | Number of retrieved chunks | `4` |
| `MAX_RETRIES` | Maximum retrieval retries | `2` |
| `EMBEDDING_MODEL` | Embedding model identifier or local model path | `sentence-transformers/all-MiniLM-L6-v2` |
| `UPLOAD_DIR` | Document upload directory | `uploads` |
| `APP_ENV` | Application environment | `development` |

**Important:** Never commit `.env` or expose API keys in source code, screenshots, logs, or GitHub.

AWS credentials should be configured through the standard AWS credential chain or an appropriate IAM execution role.

### 4. Index the Sample Knowledge Base

```powershell
python ingest_sample_kb.py
```

This loads the sample documents, splits them into chunks, generates embeddings, and uploads vectors to Pinecone.

### 5. Start the Application

```powershell
python run.py
```

Open:

- Application: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

## Docker Deployment

### 1. Build the Docker Image

```powershell
docker build -t agentic-rag-copilot:latest .
```

### 2. Run the Container Locally

```powershell
docker run --rm -p 8080:8080 --env-file .env agentic-rag-copilot:latest
```

Verify the health endpoint:

```powershell
Invoke-WebRequest -Uri "http://localhost:8080/api/health" -UseBasicParsing
```

## AWS Deployment

The production application is deployed using:

- AWS ECR for Docker image storage.
- AWS Lambda for container execution.
- AWS API Gateway for HTTP routing.
- AWS DynamoDB for audit logging.
- Pinecone for vector storage.

### 1. Create an ECR Repository

Create a private ECR repository named:

```text
agentic-rag-copilot
```

Configure repository tag mutability according to your deployment strategy. If using immutable tags, publish a new version tag for each image rather than overwriting `latest`.

### 2. Authenticate Docker with ECR

Replace the account ID and region if deploying to another AWS account.

```powershell
aws ecr get-login-password `
  --region ap-south-1 `
  --profile agenticrag |
docker login `
  --username AWS `
  --password-stdin 111200748159.dkr.ecr.ap-south-1.amazonaws.com
```

### 3. Build the Lambda-Compatible Image

For AWS Lambda x86_64:

```powershell
docker build `
  --platform linux/amd64 `
  --provenance=false `
  --sbom=false `
  -t agentic-rag-copilot:latest .
```

### 4. Tag the Image

```powershell
docker tag agentic-rag-copilot:latest `
  111200748159.dkr.ecr.ap-south-1.amazonaws.com/agentic-rag-copilot:latest
```

For immutable repositories, use a unique version tag instead of `latest`.

### 5. Push the Image to ECR

```powershell
docker push `
  111200748159.dkr.ecr.ap-south-1.amazonaws.com/agentic-rag-copilot:latest
```

### 6. Create and Configure AWS Lambda

Create a Lambda function with:

| Configuration | Value |
|---|---|
| Function name | `agentic-rag-copilot` |
| Package type | Container image |
| Architecture | `x86_64` |
| Timeout | 120 seconds |
| Memory | 3008 MB |
| Ephemeral storage | 2048 MB |

Configure the Lambda execution role with the required permissions, including DynamoDB access and CloudWatch logging. Ensure the ECR repository policy permits Lambda to retrieve the container image.

### 7. Configure Lambda Environment Variables

Navigate to:

`AWS Console → Lambda → agentic-rag-copilot → Configuration → Environment variables`

Configure:

| Key | Value |
|---|---|
| `GROQ_MODEL` | `openai/gpt-oss-20b` |
| `PINECONE_INDEX_NAME` | `fde-it-support-rag` |
| `PINECONE_NAMESPACE` | `company-it-kb` |
| `EMBEDDING_MODEL` | `/var/task/models/all-MiniLM-L6-v2` |
| `DYNAMODB_AUDIT_TABLE` | `enterprise-copilot-audit` |
| `UPLOAD_DIR` | `/tmp/uploads` |
| `APP_ENV` | `production` |
| `GROQ_API_KEY` | Your Groq API key |
| `TAVILY_API_KEY` | Your Tavily API key |
| `PINECONE_API_KEY` | Your Pinecone API key |
| `ADMIN_API_KEY` | Your strong admin secret |

The Lambda execution role should provide AWS permissions. Do not hardcode AWS credentials in the application.

### 8. Update Lambda After Publishing a New Image

```powershell
aws lambda update-function-code `
  --function-name agentic-rag-copilot `
  --image-uri 111200748159.dkr.ecr.ap-south-1.amazonaws.com/agentic-rag-copilot:latest `
  --region ap-south-1 `
  --profile agenticrag
```

Wait for deployment completion:

```powershell
aws lambda wait function-updated `
  --function-name agentic-rag-copilot `
  --region ap-south-1 `
  --profile agenticrag
```

## Production Application

**Live Application:**

https://jkdqd4m2yf.execute-api.ap-south-1.amazonaws.com/

**Health Endpoint:**

https://jkdqd4m2yf.execute-api.ap-south-1.amazonaws.com/api/health

## API Reference

### GET `/api/health`

Checks whether the application is running.

Example response:

```json
{
  "status": "ok",
  "service": "Enterprise IT Support Agentic RAG Copilot"
}
```

### POST `/api/chat`

Submits a question to the Agentic RAG workflow.

Request:

```json
{
  "question": "How do I connect to the company VPN?"
}
```

Example response:

```json
{
  "answer": "Answer generated from retrieved evidence...",
  "source_used": "private_kb",
  "trace": [
    "Router → KB",
    "Private KB retrieval → 4 chunks",
    "KB evidence grade → GOOD",
    "Answer generation → PRIVATE KB"
  ],
  "citations": [
    {
      "title": "company_it_handbook.md",
      "url": "",
      "type": "private_kb"
    }
  ],
  "rewritten_query": "How do I connect to the company VPN?"
}
```

### POST `/api/ingest`

Uploads and indexes a company document.

Header:

```text
x-admin-key: YOUR_ADMIN_API_KEY
```

Request body:

`multipart/form-data` containing a `file` field.

Supported extensions:

- `.pdf`
- `.docx`
- `.txt`
- `.md`

Maximum file size: 10 MB.

Example response:

```json
{
  "message": "Document indexed successfully",
  "original_filename": "vpn_guide.pdf",
  "stored_filename": "generated-file-id.pdf",
  "file_size_bytes": 124830,
  "chunks_created": 14,
  "vectors_created": 14
}
```

## Testing

### Local Testing

Run the application:

```powershell
python run.py
```

### AWS Lambda Testing

Use:

```powershell
python aws_lambda_tests.py
```

### Verify CloudWatch Logs

```powershell
aws logs tail /aws/lambda/agentic-rag-copilot `
  --since 10m `
  --region ap-south-1 `
  --profile agenticrag
```

### Recommended Test Cases

| Test | Expected Behavior |
|---|---|
| Question answered by internal documentation | `private_kb` |
| Question not answered by internal documentation but supported online | `web_search` |
| Question with insufficient evidence | Insufficient-evidence response |
| Casual conversation | Direct response |
| Admin uploads a supported document | Document indexed successfully |
| Invalid admin key | Upload rejected |
| Health endpoint request | HTTP 200 |

## Security Considerations

- Never commit `.env` files or API keys to Git.
- Use strong, unique API keys and rotate exposed credentials.
- Keep the admin ingestion endpoint protected.
- Validate document extensions and file sizes.
- Use IAM roles for AWS service access.
- Restrict DynamoDB permissions to the resources required by the application.
- Sanitize rendered Markdown using DOMPurify.
- Avoid logging API keys, passwords, or other secrets.
- Use HTTPS for production API communication.

## Future Improvements

- Add authentication and role-based access control for employees.
- Add document-level access permissions.
- Improve retrieval using hybrid search and reranking.
- Add automated evaluation of answer quality and retrieval accuracy.
- Add monitoring, metrics, and alerting.
- Add CI/CD automation for Docker builds and Lambda deployments.

## Author

**Dhruv Rajput**

- LinkedIn: https://www.linkedin.com/in/dhruvrajput2007/
- GitHub: https://github.com/DHRUVRAJPUTTT

---

**Project:** Enterprise IT Support Agentic RAG Copilot  
**Architecture:** Agentic Retrieval-Augmented Generation  
**Deployment:** AWS Lambda + Docker + API Gateway