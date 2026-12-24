
import time

from pinecone import Pinecone, ServerlessSpec
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore

from app.core.config import get_settings


settings = get_settings()


# Cache initialized objects
_embeddings = None
_vectorstore = None


# Embedding dimensions supported by this project
EMBEDDING_DIMENSIONS = {
    "sentence-transformers/all-minilm-l6-v2": 384,
}


def get_embedding_dimension(model_name: str | None = None) -> int:
    """
    Return the vector dimension for the configured embedding model.
    """

    name = (model_name or settings.embedding_model or "").strip().lower()

    if not name:
        raise RuntimeError("Embedding model is not configured")

    if name in EMBEDDING_DIMENSIONS:
        return EMBEDDING_DIMENSIONS[name]

    if "all-minilm" in name:
        return 384

    raise ValueError(
        f"Unsupported embedding model: {name}. "
        "Add its dimension to EMBEDDING_DIMENSIONS."
    )


def get_embeddings():
    """
    Initialize and cache the Hugging Face embedding model.
    """

    global _embeddings

    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

    return _embeddings


def ensure_index():
    """
    Connect to the configured Pinecone index.
    Create it only if it does not already exist.
    """

    if not settings.pinecone_api_key:
        raise RuntimeError("PINECONE_API_KEY is missing")

    desired_dimension = get_embedding_dimension()

    pc = Pinecone(api_key=settings.pinecone_api_key)

    index_names = [index["name"] for index in pc.list_indexes()]

    if settings.pinecone_index_name not in index_names:

        pc.create_index(
            name=settings.pinecone_index_name,
            dimension=desired_dimension,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1",
            ),
        )

        while not pc.describe_index(
            settings.pinecone_index_name
        ).status["ready"]:
            time.sleep(1)

    else:
        index_info = pc.describe_index(settings.pinecone_index_name)
        current_dimension = getattr(index_info, "dimension", None)

        if current_dimension != desired_dimension:
            raise RuntimeError(
                f"Pinecone dimension mismatch. "
                f"Existing index: {current_dimension}, "
                f"configured embedding model: {desired_dimension}. "
                "Do not delete the existing index automatically."
            )

    return pc.Index(
        name=settings.pinecone_index_name,
        pool_threads=1,
    )


def get_vectorstore():
    """
    Initialize and cache the Pinecone vector store.
    """

    global _vectorstore

    if _vectorstore is None:

        index = ensure_index()

        _vectorstore = PineconeVectorStore(
            index=index,
            embedding=get_embeddings(),
            namespace=settings.pinecone_namespace,
        )

    return _vectorstore
       
def get_retriever():
    """
    Return a retriever configured with the project's top-k setting.
    """
# get_vectorstore func is defined just above, we are calling it using ".as_retriever()" method of PineconeVectorStore which returns a retriever object.
    return get_vectorstore().as_retriever(
        search_kwargs={"k": settings.top_k} #top_k in our config.py is 4 ie top 4 chunks with highest similarity will be extracted!
    )


def add_documents(chunks):
    """
    Add document chunks to the configured Pinecone namespace.
    """
  #IN FUTURE IF WE WANT TO ADD ANY NEW DOCUMENTS IN OUR DOCUMENTATION , WE CAN USE THIS FUNCTION : "add_documents"
    store = get_vectorstore()

    return store.add_documents(chunks, async_req=False)
