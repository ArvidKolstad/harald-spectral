import os
import sys
from functools import lru_cache
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

# PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_DIR = Path(__file__).resolve().parent / "Chroma_vector_store"
MODEL_NAME = "KBLab/sentence-bert-swedish-cased"


@lru_cache(maxsize=1)  # load the model only once
def get_vector_store() -> Chroma:
    embeddings = HuggingFaceEmbeddings(
        model_name=MODEL_NAME,
        encode_kwargs={"normalize_embeddings": True},
    )
    return Chroma(
        collection_name="legislation",
        embedding_function=embeddings,
        persist_directory=str(DB_DIR),
    )


def retrieve(query: str, k: int = 3) -> list[Document]:
    """Return the k most relevant pieces of legislation."""
    return get_vector_store().similarity_search(query, k=k)
