# Agentic RAG Copilot Architecture

## 1. Frontend Website
- HTML
- CSS
- JavaScript
- Sends HTTP requests to the backend.

## 2. Amazon API Gateway
- Receives HTTP requests.
- Routes requests to the appropriate AWS Lambda function.

## 3. AWS Lambda
- Runs the FastAPI application.
- Processes incoming API requests.

## 4. Agentic RAG Workflow
- **LangGraph:** Orchestrates the agentic workflow.
- **Pinecone:** Stores and retrieves document embeddings.
- **Groq:** Generates AI-powered responses.
- **Tavily:** Provides web search when required.
- **DynamoDB:** Stores audit logs.

## Overall Request Flow

Frontend Website  
        ↓  
Amazon API Gateway  
        ↓  
AWS Lambda (FastAPI)  
        ↓  
Agentic RAG Workflow  
        ↓  
LangGraph → Pinecone → Groq → Tavily → DynamoDB



### API Overview (`AgenticRAG`)

HTTP API backed by the `agentic-rag-copilot` AWS Lambda function over IPv4, deployed to the `$default` stage with auto-deploy enabled.

| Method | Endpoint | Target |
| :--- | :--- | :--- |
| `POST` | `/api/chat` | `agentic-rag-copilot` (Lambda) |
| `POST` | `/api/ingest` | `agentic-rag-copilot` (Lambda) |
| `GET` | `/api/health` | `agentic-rag-copilot` (Lambda) |[cite: 1]
