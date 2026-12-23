
from pathlib import Path

from app.services.ingestion import load_file, chunk_documents
from app.rag.vectorstore import add_documents, get_retriever


def main():

    print("\n===== ENTERPRISE IT COPILOT: INGESTION TEST =====")

    # 1. Load the handbook
    print("\n1. Loading knowledge-base document...")

    docs = load_file(
        Path("data/sample_kb/company_it_handbook.md")
    )

    print(f"Documents loaded: {len(docs)}")

    # 2. Split into chunks
    print("\n2. Splitting documents into chunks...")

    chunks = chunk_documents(docs)

    print(f"Chunks created: {len(chunks)}")

    # 3. Upload chunks to Pinecone
    print("\n3. Uploading chunks to Pinecone...")

    ids = add_documents(chunks)

    print(f"Successfully uploaded: {len(ids)} chunks")

    # 4. Test retrieval
    print("\n4. Testing retrieval from Pinecone...")

    retriever = get_retriever()

    results = retriever.invoke(
        "How can an employee reset their company password?"
    )

    print(f"Retrieved documents: {len(results)}")

    for i, doc in enumerate(results, start=1):
        print(f"\n--- Retrieved Document {i} ---")
        print(doc.page_content[:300])
        print("Metadata:", doc.metadata)

    print("\n===== INGESTION AND RETRIEVAL TEST COMPLETED =====")


if __name__ == "__main__":
    main()
#23713