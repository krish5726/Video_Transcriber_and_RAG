"""
rag.py – RAG engine for Video Transcriber
==========================================
Builds a per-task FAISS vector store from the saved transcript markdown,
then answers natural-language questions using retrieved context + an LLM.

Usage (from main.py):
    from rag import RAGEngine
    engine = RAGEngine(transcript_text)
    answer = await engine.ask(question, chat_history)
"""

from __future__ import annotations

import logging
import os
from typing import List, Dict

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceInferenceAPIEmbeddings
from langchain_community.llms import HuggingFaceEndpoint

logger = logging.getLogger(__name__)

HF_TOKEN: str = os.getenv("HUGGINGFACE_API_TOKEN", "")

# ── Module-level singletons (shared across all engine instances) ──────────

_embeddings: HuggingFaceInferenceAPIEmbeddings | None = None
_llm: HuggingFaceEndpoint | None = None


def _get_embeddings() -> HuggingFaceInferenceAPIEmbeddings:
    global _embeddings
    if _embeddings is None:
        logger.info("Initialising HuggingFace embeddings model…")
        _embeddings = HuggingFaceInferenceAPIEmbeddings(
            api_key=HF_TOKEN,
            model_name="sentence-transformers/all-MiniLM-L6-v2",
        )
    return _embeddings


def _get_llm() -> HuggingFaceEndpoint:
    global _llm
    if _llm is None:
        logger.info("Initialising HuggingFace LLM (zephyr-7b-beta)…")
        _llm = HuggingFaceEndpoint(
            repo_id="HuggingFaceH4/zephyr-7b-beta",
            huggingfacehub_api_token=HF_TOKEN,
            temperature=0.3,
            max_new_tokens=512,
        )
    return _llm


# ── RAGEngine ─────────────────────────────────────────────────────────────

class RAGEngine:
    """
    One instance per task / transcript.

    Parameters
    ----------
    transcript_text : str
        The full transcript text to index (plain text or markdown).
    chunk_size : int
        Character size for each chunk (default 600).
    chunk_overlap : int
        Overlap between consecutive chunks (default 80).
    top_k : int
        Number of chunks to retrieve per query (default 4).
    """

    def __init__(
        self,
        transcript_text: str,
        chunk_size: int = 600,
        chunk_overlap: int = 80,
        top_k: int = 4,
    ) -> None:
        if not transcript_text or not transcript_text.strip():
            raise ValueError("transcript_text must not be empty")

        self._top_k = top_k
        self._retriever = self._build_retriever(transcript_text, chunk_size, chunk_overlap)
        logger.info("RAGEngine ready (top_k=%d)", top_k)

    # ── Private helpers ───────────────────────────────────────────────────

    def _build_retriever(
        self,
        text: str,
        chunk_size: int,
        chunk_overlap: int,
    ):
        """Split text → embed → FAISS index → return retriever."""
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        chunks: List[Document] = splitter.create_documents([text])
        logger.info("Transcript split into %d chunks", len(chunks))

        db = FAISS.from_documents(
            documents=chunks,
            embedding=_get_embeddings(),
        )
        return db.as_retriever(search_kwargs={"k": self._top_k})

    @staticmethod
    def _build_prompt(
        question: str,
        context: str,
        history: List[Dict[str, str]],
    ) -> str:
        """Construct the final prompt sent to the LLM."""
        history_text = ""
        if history:
            lines = []
            for msg in history:
                role = "User" if msg["role"] == "user" else "Assistant"
                lines.append(f"{role}: {msg['content']}")
            history_text = "\n".join(lines) + "\n\n"

        return (
            "You are a helpful assistant that answers questions ONLY based on the "
            "provided video transcript context. If the answer is not found in the "
            "context, say 'I could not find that information in the transcript.'\n\n"
            f"{history_text}"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Answer:"
        )

    # ── Public API ────────────────────────────────────────────────────────

    async def ask(
        self,
        question: str,
        chat_history: List[Dict[str, str]] | None = None,
    ) -> str:
        """
        Retrieve relevant chunks and generate an answer.

        Parameters
        ----------
        question : str
        chat_history : list of {"role": "user"|"assistant", "content": str}
            Recent conversation turns for context.

        Returns
        -------
        str – the generated answer.
        """
        if not question or not question.strip():
            return "Please enter a question."

        history = chat_history or []

        # 1. Retrieve
        try:
            docs = self._retriever.get_relevant_documents(question)
        except Exception as exc:
            logger.error("Retrieval failed: %s", exc)
            raise RuntimeError(f"Retrieval error: {exc}") from exc

        context = "\n\n".join(doc.page_content for doc in docs)

        # 2. Generate
        prompt = self._build_prompt(question, context, history)
        try:
            raw_answer: str = _get_llm().invoke(prompt)
        except Exception as exc:
            logger.error("LLM generation failed: %s", exc)
            raise RuntimeError(f"LLM error: {exc}") from exc

        # Trim anything before "Answer:" if the model echoes the prompt
        if "Answer:" in raw_answer:
            raw_answer = raw_answer.split("Answer:")[-1]

        return raw_answer.strip()
