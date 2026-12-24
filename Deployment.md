# Agentic RAG Copilot Architecture

## 1. Frontend Website

**Technologies:** HTML, CSS, JavaScript, Jinja2

- Provides the interactive chat interface.
- Allows employees to submit IT support questions.
- Displays AI-generated answers, sources, citations, and execution traces.
- Provides an admin interface for document uploads.
- Sends HTTP requests to the backend through Amazon API Gateway.

## 2. Amazon API Gateway

**Service:** AWS API Gateway (HTTP API)

- Receives HTTP requests from the frontend.
- Routes requests to the appropriate AWS Lambda integration.
- Exposes the application's chat, ingestion, and health-check endpoints.
- Uses the `$default` stage with automatic deployment enabled.

## 3. AWS Lambda

**Service:** AWS Lambda (Container Image)

- Runs the FastAPI application inside a Docker container.
- Processes incoming API requests.
- Executes the Agentic RAG workflow.
- Connects to external services such as Groq, Pinecone, and Tavily.
- Uses its IAM execution role to access AWS services such as DynamoDB and CloudWatch.

## 4. Agentic RAG Workflow

**Orchestration:** LangGraph and LangChain

The workflow intelligently determines how each question should be answered.

| Component | Responsibility |
|---|---|
| LangGraph | Orchestrates question routing, retrieval, evidence grading, and response generation. |
| Pinecone | Stores document embeddings and retrieves relevant knowledge-base chunks. |
| Hugging Face | Generates 384-dimensional document and query embeddings using `all-MiniLM-L6-v2`. |
| Groq | Provides LLM inference for question routing, evidence evaluation, and answer generation. |
| Tavily | Performs external web searches when private knowledge is insufficient. |
| DynamoDB | Stores application audit records, including questions, sources, timestamps, and execution information. |

## Overall Request Flow

```text
                  USER
                    |
                    v
             FRONTEND WEBSITE
              HTML / CSS / JS
                    |
                  HTTP
                    |
                    v
             AMAZON API GATEWAY
                 (HTTP API)
                    |
                    v
               AWS LAMBDA
              (FastAPI App)
                    |
                    v
            AGENTIC RAG WORKFLOW
                 (LangGraph)
                    |
                    v
               QUESTION ROUTING
                    |
          +---------+----------+
          |                    |
          v                    v
      Direct Answer       Private KB Retrieval
          |                    |
          |              +-----+------+
          |              |            |
          |              v            v
          |           Pinecone    Hugging Face
          |           Vector DB    Embeddings
          |              |
          |              v
          |         Evidence Grading
          |              |
          |         +----+----+
          |         |         |
          |         v         v
          |       GOOD      WEAK
          |         |         |
          |         v         v
          |     Private KB  Tavily Search
          |      Answer         |
          |         |           v
          |         |       Web Answer
          |         |           |
          +---------+-----------+
                    |
                    v
              FINAL RESPONSE
                    |
                    v
                 FRONTEND

        DYNAMODB AUDIT LOGGING
        (Execution and Request Records)
```

*Note: This diagram represents the logical architecture. Actual execution is conditional. LangGraph determines whether a question requires direct answering or private knowledge retrieval. Tavily is invoked when private knowledge is insufficient. DynamoDB audit logging is performed by the application's audit service during request execution.*

---

## API Overview: AgenticRAG

The application uses an AWS API Gateway HTTP API named `AgenticRAG`, integrated with the `agentic-rag-copilot` Lambda function.

### API Configuration

| Property | Configuration |
|---|---|
| API Name | `AgenticRAG` |
| API Type | HTTP API |
| Integration Type | AWS Lambda Proxy |
| Lambda Function | `agentic-rag-copilot` |
| Payload Format Version | `2.0` |
| Deployment Stage | `$default` |
| Auto Deploy | Enabled |
| IP Address Type | IPv4 |
| AWS Region | `ap-south-1` |

### API Routes

| Method | Endpoint | Purpose | Integration |
|---|---|---|---|
| `GET` | `/` | Serves the frontend application | AWS Lambda |
| `POST` | `/api/chat` | Processes user questions | AWS Lambda |
| `POST` | `/api/ingest` | Uploads and indexes documents | AWS Lambda |
| `GET` | `/api/health` | Checks application health | AWS Lambda |
| `GET` | `/static/{proxy+}` | Serves frontend static assets | AWS Lambda |

All routes are integrated with the `agentic-rag-copilot` Lambda function. FastAPI handles the corresponding HTTP paths.

### Production URLs

**Live Application:**

https://jkdqd4m2yf.execute-api.ap-south-1.amazonaws.com/

**Health Check:**

https://jkdqd4m2yf.execute-api.ap-south-1.amazonaws.com/api/health

**API Documentation (when enabled):**

https://jkdqd4m2yf.execute-api.ap-south-1.amazonaws.com/docs

### Request Lifecycle

1. An employee submits a question through the frontend.
2. API Gateway forwards the HTTP request to AWS Lambda.
3. FastAPI receives the request and invokes the Agentic RAG workflow.
4. LangGraph determines whether the question requires direct answering or private knowledge retrieval.
5. When retrieval is required, Hugging Face generates query embeddings and Pinecone retrieves relevant document chunks.
6. Groq evaluates the retrieved evidence and generates an answer.
7. If private knowledge is insufficient, Tavily performs an external web search and the workflow generates a web-grounded answer.
8. The application records request and execution information in DynamoDB through its audit service.
9. FastAPI returns the response to the frontend.
10. The frontend displays the answer, source, citations, and execution trace.