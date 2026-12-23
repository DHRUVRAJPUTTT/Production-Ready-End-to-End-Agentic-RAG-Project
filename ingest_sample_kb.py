
# will be loading load_file and chunk_documents functions from app.services.ingestion
# and loading add_documents function from app.rag.vectorstore import add_documents

# The execution flow is:

# 1. Read configuration and Loads the sample knowledge-base directory and Pinecone settings.


# 2. Discover files ie Finds the files inside data/sample_kb/.


# 3.  Load documents and Extracts text from each supported document.


# 4. Create chunks AND Splits the extracted text using your configured chunking logic.


# 5. Generate embeddings & Hugging Face converts each chunk into a 384-dimensional vector.


# 6.Store in Pinecone & Uploads vectors to fde-it-support-rag, namespace company-it-kb.
from pathlib import Path
from app.core.config import get_settings
from app.services.ingestion import load_file, chunk_documents
from app.rag.vectorstore import add_documents

settings = get_settings()

folder = Path(settings.sample_kb_dir)
files = [p for p in folder.iterdir() if p.is_file()]

all_docs = []

for path in files:
    all_docs.extend(load_file(path))

chunks = chunk_documents(all_docs)
ids = add_documents(chunks)

print(f"Indexed {len(files)} files -> {len(chunks)} chunks -> {len(ids)} Pinecone vectors")