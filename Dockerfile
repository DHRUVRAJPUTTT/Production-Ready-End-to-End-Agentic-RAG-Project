# ==============================================================================
# Enterprise IT Support Agentic RAG Copilot
# Compatible with: AWS Lambda (Container + Web Adapter), AWS App Runner, Docker
# ==============================================================================

FROM public.ecr.aws/awsguru/aws-lambda-adapter:0.9.1 AS lambda-adapter

FROM python:3.13-slim AS runtime

# Install AWS Lambda Web Adapter (ignored outside Lambda, enables uvicorn on Lambda)
COPY --from=lambda-adapter /lambda-adapter /opt/extensions/lambda-adapter

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080 \
    AWS_LWA_PORT=8080 \
    AWS_LWA_READINESS_CHECK_PATH=/api/health \
    AWS_LWA_INVOKE_MODE=buffered \
    UPLOAD_DIR=/tmp/uploads \
    EMBEDDING_MODEL=/var/task/models/all-MiniLM-L6-v2

WORKDIR /var/task

# Install CPU-only PyTorch first to avoid ~2GB of unused CUDA libraries
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-bake the 384-dim embedding model into the image so cold starts never hit HF Hub
# and read-only Lambda filesystems never fail on cache lock files.
# chmod: the weights are saved as root-only (0600), but Lambda runs as a non-root user.
# rm: drops the duplicate download cache, which is not read at runtime.
RUN python -c "from sentence_transformers import SentenceTransformer; \
    m = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); \
    m.save('/var/task/models/all-MiniLM-L6-v2')" \
    && chmod -R a+rX /var/task/models \
    && rm -rf /root/.cache/huggingface

# Copy application source
COPY app ./app
COPY static ./static
COPY templates ./templates

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]