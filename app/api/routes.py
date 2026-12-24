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

import os
#from app.core.config import get_settings
import logging
import secrets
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
from app.rag.vectorstore import add_documents, get_embeddings
from app.services.ingestion import (
    load_file,
    chunk_documents,
    SUPPORTED,
)
from app.services.audit import write_audit


# --------------------------------------------------
# 1. Initialize Logger, Router and Settings
# --------------------------------------------------

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

settings = get_settings()

MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB


# --------------------------------------------------
# 2. Request Models
# --------------------------------------------------

class ChatRequest(BaseModel):
    question: str = Field(
        min_length=2,
        max_length=3000,
        description="Question submitted to the IT support copilot",
    )

# --------------------------------------------------
# TEMPORARY: Embedding Model Diagnostic
# --------------------------------------------------

@router.get("/debug/model")
def debug_model():

    model_path = settings.embedding_model

    return {
        "model_path": model_path,
        "directory_exists": os.path.isdir(model_path),
        "model_file_exists": os.path.isfile(
            os.path.join(model_path, "model.safetensors")
        ),
        "directory_contents": (
            os.listdir(model_path)
            if os.path.isdir(model_path)
            else []
        ),
    }

    # --------------------------------------------------
# TEMPORARY: Actual Embedding Loader Test
# --------------------------------------------------

@router.get("/debug/embedding")
def debug_embedding():

    try:
        embeddings = get_embeddings()

        test_vector = embeddings.embed_query(
            "Test embedding from AWS Lambda"
        )

        return {
            "status": "success",
            "model_path": settings.embedding_model,
            "embedding_dimension": len(test_vector),
            "model_loaded": True,
        }

    except Exception:
        logger.exception("Embedding loader diagnostic failed")

        return {
            "status": "failed",
            "model_path": settings.embedding_model,
            "model_loaded": False,
            "error": "Embedding model loading failed. Check CloudWatch logs."
        }
# --------------------------------------------------
# 3. Health Check Endpoint
# --------------------------------------------------

@router.get("/health")
def health():

    current_settings = get_settings()

    return {
        "status": "ok",
        "service": current_settings.app_name,
    }


# --------------------------------------------------
# 4. Chat Endpoint
# --------------------------------------------------

@router.post("/chat")
def chat(payload: ChatRequest):

    try:
        # Execute the Agentic RAG workflow.
        result = ask(payload.question)

        # Store audit information in DynamoDB.
        write_audit(
            question=payload.question,
            source_used=result["source_used"],
            trace=result.get("trace", []),
        )

        # Return the generated answer.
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
        logger.exception("Error while processing chat request")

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
    x_admin_key: str = Header(
        default="",
        alias="x-admin-key",
    ),
):

    current_settings = get_settings()
    configured_key = current_settings.admin_api_key or ""

    # ----------------------------------------------
    # Step 1: Validate Administrator Authentication
    # ----------------------------------------------

    # Temporary debugging information.
    # Never print the actual API key.

    keys_match = (
        bool(configured_key)
        and bool(x_admin_key)
        and secrets.compare_digest(
            x_admin_key,
            configured_key,
        )
    )

    logger.info("========== ADMIN AUTH DEBUG ==========")
    logger.info("Configured key length: %s", len(configured_key))
    logger.info("Received key length: %s", len(x_admin_key))
    logger.info("Keys match: %s", keys_match)
    logger.info(
        "Default key active: %s",
        configured_key == "change-me",
    )
    logger.info("======================================")

    if (
        not configured_key
        or configured_key == "change-me"
        or not keys_match
    ):
        logger.warning("Document upload rejected: invalid admin key")

        raise HTTPException(
            status_code=401,
            detail="Invalid or unconfigured admin key",
        )

    # ----------------------------------------------
    # Step 2: Validate Uploaded File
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

    upload_dir = Path(current_settings.upload_dir)

    upload_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Generate a unique server-side filename.
    stored_filename = f"{uuid4().hex}{suffix}"

    destination = upload_dir / stored_filename

    # ----------------------------------------------
    # Step 4: Save File and Validate File Size
    # ----------------------------------------------

    file_size = 0

    try:

        with destination.open("wb") as destination_file:

            while True:

                content = await file.read(1024 * 1024)

                if not content:
                    break

                file_size += len(content)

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

        docs = load_file(destination)

        if not docs or not any(
            doc.page_content.strip() for doc in docs
        ):
            raise HTTPException(
                status_code=400,
                detail="No readable text found in the uploaded document",
            )

        # ------------------------------------------
        # Step 6: Split Documents into Chunks
        # ------------------------------------------

        chunks = chunk_documents(docs)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No document chunks were generated",
            )

        # ------------------------------------------
        # Step 7: Generate Embeddings and Index
        # ------------------------------------------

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
        raise

    except Exception:

        logger.exception(
            "Document ingestion failed: %s",
            original_filename,
        )

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the uploaded document.",
        )

    finally:
        await file.close()


