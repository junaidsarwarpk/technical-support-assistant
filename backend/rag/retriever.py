import pickle
from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.tools import tool
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import FAISS_INDEX_DIR, POLICY_DOCUMENTS_DIR

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
_retriever = None


def _get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def _load_documents():
    loader = DirectoryLoader(
        str(POLICY_DOCUMENTS_DIR),
        glob="**/*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    return splitter.split_documents(docs)


def build_retriever(force_rebuild: bool = False):
    global _retriever
    if _retriever is not None and not force_rebuild:
        return _retriever

    index_path = FAISS_INDEX_DIR
    embeddings = _get_embeddings()

    if index_path.exists() and not force_rebuild:
        _retriever = FAISS.load_local(
            str(index_path),
            embeddings,
            allow_dangerous_deserialization=True,
        )
        return _retriever

    chunks = _load_documents()
    _retriever = FAISS.from_documents(chunks, embeddings)
    index_path.mkdir(parents=True, exist_ok=True)
    _retriever.save_local(str(index_path))
    with open(index_path / "meta.pkl", "wb") as f:
        pickle.dump({"chunk_count": len(chunks)}, f)

    return _retriever


@tool
def search_policy_docs(query: str) -> dict:
    """Search company policy documents for relevant information about returns, Care+ benefits, or troubleshooting."""
    try:
        retriever = build_retriever()
        docs = retriever.similarity_search(query, k=3)
        results = []
        for doc in docs:
            source = Path(doc.metadata.get("source", "unknown")).name
            results.append(
                {
                    "source": source,
                    "content": doc.page_content.strip(),
                }
            )
        return {"found": True, "query": query, "results": results}
    except Exception as exc:
        return {"found": False, "query": query, "error": str(exc), "results": []}
