from src.RAG.retriever import get_vector_store, retrieve

retrieved_docs = retrieve(
    "har jag rätt till att få ersättning för min skada om jag hyr i andrahand?", k=5
)

print(f"Retrieved {len(retrieved_docs)} documents:")
for i, doc in enumerate(retrieved_docs):
    print(f"Document {i + 1}:")
    print(f"doc_id : {doc.id}")
    print(f"Content: {doc.page_content}")
    print(f"Metadata: {doc.metadata}")
    print()

