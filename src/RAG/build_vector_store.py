import pandas as pd
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.RAG.retriever import get_vector_store

JSON_PATH = "data/jsons/legislation/sfs-1970-994-k12.jsonl"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
LENGTH_FUNCTION = len


def main() -> None:
    data = pd.read_json(JSON_PATH, lines=True, dtype={"section": str})
    texts = (data["heading"].fillna("") + "\n" + data["text"]).tolist()
    metadatas = data[["id", "chapter", "section"]].to_dict(
        "records"
    )  # Vi behöver nog inte chapter/section i metadatas. De finns redan i id

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=LENGTH_FUNCTION,
        is_separator_regex=False,
    )
    chunks = splitter.create_documents(texts, metadatas=metadatas)

    ids = [f"{c.metadata['id']}-{i}" for i, c in enumerate(chunks)]

    store = get_vector_store()
    store.reset_collection()  # clear old
    store.add_documents(chunks, ids=ids)
    print(f"Indexed {len(chunks)} chunks")


if __name__ == "__main__":
    main()
