from __future__ import annotations

import logging
import os
from typing import List, Dict

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from langchain_huggingface import HuggingFaceEndpoint
from langchain_huggingface import ChatHuggingFace

logger = logging.getLogger(__name__)

HF_TOKEN: str = os.getenv("HUGGINGFACE_API_TOKEN", "")

_embeddings: HuggingFaceEndpointEmbeddings | None = None
_llm: HuggingFaceEndpoint | None = None


def _get_embeddings():
    global _embeddings
    if _embeddings is None:
        logger.info("Initialising HuggingFace embeddings model…")
        _embeddings = HuggingFaceEndpointEmbeddings(
            model="BAAI/bge-base-en-v1.5",
            huggingfacehub_api_token=HF_TOKEN,
        )
    return _embeddings


def _get_llm():
    global _llm
    if _llm is None:
        logger.info("Initialising HuggingFace LLM (Qwen chat)…")

        base_llm = HuggingFaceEndpoint(
            repo_id="Qwen/Qwen3-Coder-Next",
            huggingfacehub_api_token=HF_TOKEN,
            temperature=0.5,
            max_new_tokens=512,
        )

        _llm = ChatHuggingFace(llm=base_llm)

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
        logger.info("RAGEngine ready (top_k=%d, transcript_length=%d)", top_k, len(transcript_text))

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
        if chunks:
            logger.debug("First chunk preview: %s...", chunks[0].page_content[:200])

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
            "You are a helpful AI assistant that answers questions about video transcripts. "
            "Use the context provided below to answer the user's question.\n\n"
            "IMPORTANT RULES:\n"
            "- Answer based on the context provided\n"
            "- Be specific and cite relevant details from the context\n"
            "- If the context clearly contains the answer, provide it\n"
            "- Only say you cannot find information if it's truly absent from the context\n"
            "- Be helpful and informative\n\n"
            f"{history_text}"
            f"=== VIDEO TRANSCRIPT CONTEXT ===\n{context}\n"
            f"=== END CONTEXT ===\n\n"
            f"User Question: {question}\n\n"
            "Please provide a helpful answer based on the context above:\n"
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
        logger.info("Processing question: %s", question)
        try:
            docs = await self._retriever.ainvoke(question)
            logger.info("Retrieved %d document chunks", len(docs))
        except Exception as exc:
            logger.error("Retrieval failed: %s", exc, exc_info=True)
            raise RuntimeError(f"Retrieval error: {exc}") from exc

        if not docs:
            logger.warning("No documents retrieved for question")
            return "I couldn't retrieve any relevant information from the transcript. Please try rephrasing your question."

        context = "\n\n".join(doc.page_content for doc in docs)
        logger.debug("Context length: %d chars", len(context))
        logger.debug("Context preview: %s...", context[:200])

        # 2. Generate
        prompt = self._build_prompt(question, context, history)
        logger.debug("Prompt length: %d chars", len(prompt))
        
        try:
            logger.info("Calling LLM...")
            raw_answer: str = _get_llm().invoke(prompt).content
            logger.info("LLM response received (length: %d)", len(raw_answer))
            logger.debug("Raw answer: %s", raw_answer[:200])
        except Exception as exc:
            logger.error("LLM generation failed: %s", exc, exc_info=True)
            raise RuntimeError(f"LLM error: {exc}") from exc

        # Trim anything before "Answer:" or similar markers if the model echoes the prompt
        for marker in ["Please provide a helpful answer", "Answer:", "ANSWER:", "A:"]:
            if marker in raw_answer:
                parts = raw_answer.split(marker)
                if len(parts) > 1:
                    raw_answer = parts[-1]
                    break

        answer = raw_answer.strip()
        
        if not answer or len(answer) < 3:
            logger.warning("Generated answer is too short or empty")
            return "I'm sorry, I couldn't generate a proper answer. Please try asking your question differently."
        
        logger.info("Successfully generated answer (length: %d)", len(answer))
        return answer
