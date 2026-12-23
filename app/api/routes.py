# FastAPI
# A modern Python web framework used to build APIs quickly.
# Imagine you have built an AI assistant that can answer IT questions.
#  But how does someone actually send it a question?
# You need a communication interface between the user and your Python backend.
# That's what FastAPI provides.


#We create 3 API endpoints :

#  Endpoint	     |HTTP method |	Purpose
# /api/health    |     	GET   |	Checks whether the application is running.
# /api/chat      |   	POST  |	Sends a question to your Agentic RAG workflow.
# /api/ingest	 |      POST  |	Uploads and indexes a company document in Pinecone.


# Setting that question a user sends should have min_length =2 and max_length=3000



"""
API Routes for Enterprise IT Support Agentic RAG Copilot.

This module exposes three REST API endpoints:

1. GET  /api/health
   Checks whether the application is running.

2. POST /api/chat
   Accepts a user question and executes the Agentic RAG workflow.

3. POST /api/ingest
   Allows an authenticated administrator to upload documents
   and index them in the Pinecone vector database.
"""

import logging
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Header,
)
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.rag.workflow import ask
from app.rag.vectorstore import add_documents
from app.services.ingestion import (
    load_file,
    chunk_documents,
    SUPPORTED,
)
from app.services.audit import write_audit


# --------------------------------------------------
# 1. Initialize Logger, Router and Application Settings
# --------------------------------------------------

logger = logging.getLogger(__name__)

# APIRouter groups related API endpoints together.
# Every endpoint in this router will start with /api.
router = APIRouter(prefix="/api")

# Load application configuration and environment variables.
settings = get_settings()

# Maximum document upload size: 10 MB.
# Adjust this limit based on application requirements.
MAX_UPLOAD_SIZE = 10 * 1024 * 1024


# --------------------------------------------------
# 2. Define Request Models
# --------------------------------------------------

class ChatRequest(BaseModel):
    """
    Validates the JSON request received by the chat endpoint.

    The user must provide a question containing between
    2 and 3000 characters.
    """

    question: str = Field(
        min_length=2,
        max_length=3000,
        description="Question submitted to the IT support copilot",
    )


# --------------------------------------------------
# 3. Health Check Endpoint
# --------------------------------------------------

@router.get("/health")
def health():
    """
    Checks whether the FastAPI application is responding.

    Returns:
        Application status and service name.
    """

    return {
        "status": "ok",
        "service": settings.app_name,
    }


# --------------------------------------------------
# 4. Chat Endpoint
# --------------------------------------------------

@router.post("/chat")
def chat(payload: ChatRequest):
    """
    Processes a user question using the Agentic RAG workflow.

    Workflow:
        1. Receive and validate the question.
        2. Execute the LangGraph Agentic RAG workflow.
        3. Generate an answer using the selected evidence source.
        4. Save the execution details in the SQLite audit database.
        5. Return the answer, source, trace and citations.

    Args:
        payload: Validated ChatRequest containing the user question.

    Returns:
        Generated answer and workflow execution information.
    """

    try:
        # Execute the Agentic RAG workflow.
        # The ask() function invokes the compiled LangGraph.
        result = ask(payload.question)

        # Record the question, answer source and execution trace.
        # This helps maintain an audit history of user interactions.
        write_audit(
            question=payload.question,
            source_used=result["source_used"],
            trace=result.get("trace", []),
        )

        # Return the response to the frontend or API client.
        return {
            "answer": result["answer"],
            "source_used": result["source_used"],
            "trace": result.get("trace", []),
            "citations": result.get("citations", []),
            "rewritten_query": result.get(
                "current_query",
                payload.question,
            ),
        }

    except Exception:
        # Log the full exception internally for debugging.
        logger.exception("Error while processing chat request")

        # Avoid exposing internal exception details to API users.
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your question.",
        )


# --------------------------------------------------
# 5. Document Ingestion Endpoint
# --------------------------------------------------

@router.post("/ingest")
async def ingest(
    file: UploadFile = File(...),
    x_admin_key: str = Header(default=""),
):
    """
    Allows an authenticated administrator to upload a document
    and add its content to the private company knowledge base.

    Supported formats:
        PDF, TXT, MD and DOCX.

    Workflow:
        1. Validate administrator API key.
        2. Validate uploaded file extension.
        3. Check file size.
        4. Save the file in the uploads directory.
        5. Load and extract document content.
        6. Split content into smaller chunks.
        7. Generate embeddings and upload chunks to Pinecone.
        8. Return ingestion details.

    Args:
        file: Document uploaded by the administrator.
        x_admin_key: Administrator API key supplied in the HTTP header.

    Returns:
        Upload status, filename, chunk count and vector IDs.
    """

    # ----------------------------------------------
    # Step 1: Validate Administrator Authentication
    # ----------------------------------------------

    if (
        not settings.admin_api_key
        or settings.admin_api_key == "change-me"
        or x_admin_key != settings.admin_api_key
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or unconfigured admin key",
        )

    # ----------------------------------------------
    # Step 2: Validate Uploaded File Extension
    # ----------------------------------------------

    original_filename = Path(file.filename or "").name

    if not original_filename:
        raise HTTPException(
            status_code=400,
            detail="No valid filename provided",
        )

    suffix = Path(original_filename).suffix.lower()

    if suffix not in SUPPORTED:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file format. "
                f"Supported formats: {', '.join(sorted(SUPPORTED))}"
            ),
        )

    # ----------------------------------------------
    # Step 3: Create Upload Directory
    # ----------------------------------------------

    upload_dir = Path(settings.upload_dir)

    # Create the directory if it does not already exist.
    upload_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Generate a unique server-side filename.
    # This prevents two uploaded files with the same name
    # from accidentally overwriting one another.
    stored_filename = f"{uuid4().hex}{suffix}"

    destination = upload_dir / stored_filename

    # ----------------------------------------------
    # Step 4: Save Uploaded File with Size Validation
    # ----------------------------------------------

    file_size = 0

    try:
        with destination.open("wb") as destination_file:

            while True:
                # Read the uploaded document in small chunks.
                content = await file.read(1024 * 1024)

                # Stop when the complete file has been read.
                if not content:
                    break

                file_size += len(content)

                # Reject files exceeding the configured limit.
                if file_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size exceeds the 10 MB upload limit",
                    )

                destination_file.write(content)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty",
            )

        # ------------------------------------------
        # Step 5: Load and Extract Document Content
        # ------------------------------------------

        # load_file() supports PDF, TXT, MD and DOCX.
        docs = load_file(destination)

        if not docs or not any(
            doc.page_content.strip() for doc in docs
        ):
            raise HTTPException(
                status_code=400,
                detail="No readable text found in the uploaded document",
            )

        # ------------------------------------------
        # Step 6: Split Document into Smaller Chunks
        # ------------------------------------------

        # Smaller chunks improve retrieval precision
        # when searching the private knowledge base.
        chunks = chunk_documents(docs)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No document chunks were generated",
            )

        # ------------------------------------------
        # Step 7: Generate Embeddings and Index in Pinecone
        # ------------------------------------------

        # add_documents() generates embeddings using the configured
        # Hugging Face model and uploads vectors to Pinecone.
        vector_ids = add_documents(chunks)

        # ------------------------------------------
        # Step 8: Return Ingestion Result
        # ------------------------------------------

        logger.info(
            "Document indexed successfully: %s | Chunks: %s",
            stored_filename,
            len(chunks),
        )

        return {
            "message": "Document indexed successfully",
            "original_filename": original_filename,
            "stored_filename": stored_filename,
            "file_size_bytes": file_size,
            "chunks_created": len(chunks),
            "vectors_created": len(vector_ids),
        }

    except HTTPException:
        # Preserve intentional HTTP errors such as 400 and 413.
        raise

    except Exception:
        # Log unexpected errors for internal debugging.
        logger.exception(
            "Document ingestion failed: %s",
            original_filename,
        )

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the uploaded document.",
        )

    finally:
        # Close the uploaded file handle after processing.
        await file.close()
