"""
rag_service.py
─────────────────────────────────────────────────────────────────
RAG Layer — Policy Document Retrieval

Pipeline:
  1. Ingest .txt/.pdf files from policy_documents/
  2. Chunk text (paragraph-based, 500 chars, 100-char overlap)
  3. Generate embeddings via Gemini text-embedding-004
  4. Store in ChromaDB (persistent vector store)
  5. At query time: embed query → cosine search in ChromaDB
  6. Fallback: keyword TF-overlap search if embeddings unavailable

Embedding fix: google-genai SDK uses `content=` (not `contents=`)
"""

import os
import re
import json
import numpy as np
from typing import List, Dict, Any, Optional
from app.backend.utils.logger import get_logger

logger = get_logger("rag_service")

BASE_DIR   = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
POLICY_DIR = os.path.join(BASE_DIR, "policy_documents")
CHROMA_DIR = os.path.join(BASE_DIR, "chroma_db")

os.makedirs(POLICY_DIR, exist_ok=True)
os.makedirs(CHROMA_DIR, exist_ok=True)

COLLECTION_NAME = "policy_documents"


# ─────────────────────────────────────────────────────────────────
class RAGService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key   = api_key or os.getenv("GEMINI_API_KEY")
        self.chunks: List[Dict[str, Any]] = []
        self._chroma_client = None
        self._collection    = None
        self._init_chroma()
        self._load_or_build()

    # ── ChromaDB Setup ────────────────────────────────────────────
    def _init_chroma(self):
        """Initialise ChromaDB persistent client and collection."""
        try:
            import chromadb
            self._chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
            self._collection = self._chroma_client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"ChromaDB ready. Collection '{COLLECTION_NAME}' has "
                        f"{self._collection.count()} documents.")
        except Exception as e:
            logger.error(f"ChromaDB init failed: {e}. Will use in-memory keyword fallback.")
            self._chroma_client = None
            self._collection    = None

    # ── Text Chunking ─────────────────────────────────────────────
    def _chunk_text(self, text: str, source: str,
                    chunk_size: int = 500, overlap: int = 100) -> List[Dict]:
        """Split text into overlapping chunks, preserving paragraph boundaries."""
        paragraphs = text.split("\n\n")
        chunks, current, idx = [], "", 0

        for p in paragraphs:
            p = p.strip()
            if not p:
                continue
            if len(current) + len(p) <= chunk_size:
                current += p + "\n\n"
            else:
                if current:
                    chunks.append({"id": f"{source}__{idx}", "source": source,
                                   "text": current.strip()})
                    idx += 1
                if len(p) > chunk_size:
                    for i in range(0, len(p), chunk_size - overlap):
                        sub = p[i:i + chunk_size].strip()
                        chunks.append({"id": f"{source}__{idx}", "source": source, "text": sub})
                        idx += 1
                    current = ""
                else:
                    current = p + "\n\n"

        if current.strip():
            chunks.append({"id": f"{source}__{idx}", "source": source, "text": current.strip()})
        return chunks

    # ── Gemini Embedding (FIXED: content= not contents=) ──────────
    def _embed_text(self, text: str) -> Optional[List[float]]:
        """Generate a single embedding vector using Gemini text-embedding-004."""
        if not self.api_key:
            return None
        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            # ✅ FIXED: use content= (singular) not contents=
            response = client.models.embed_content(
                model="models/text-embedding-004",
                content=text
            )
            if hasattr(response, "embedding") and response.embedding:
                return list(response.embedding.values)
            if hasattr(response, "embeddings") and response.embeddings:
                return list(response.embeddings[0].values)
        except Exception as e:
            logger.warning(f"Gemini embedding failed: {e}")
        return None

    def _embed_batch(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Embed a list of texts, one at a time (Gemini SDK is per-call)."""
        results = []
        for i, text in enumerate(texts):
            vec = self._embed_text(text)
            results.append(vec)
            if (i + 1) % 10 == 0:
                logger.info(f"  Embedded {i+1}/{len(texts)} chunks...")
        return results

    # ── Index Build ───────────────────────────────────────────────
    def build_index(self):
        """Scan policy_documents/, chunk files, embed, store in ChromaDB."""
        logger.info("Building RAG index from policy documents...")
        policy_files = [f for f in os.listdir(POLICY_DIR)
                        if f.lower().endswith((".txt", ".md", ".pdf"))]

        if not policy_files:
            logger.warning("No policy documents found. RAG index is empty.")
            return

        all_chunks = []
        for filename in policy_files:
            path = os.path.join(POLICY_DIR, filename)
            try:
                if filename.lower().endswith(".pdf"):
                    from app.backend.services.document_service import extract_pdf_text
                    text = extract_pdf_text(path)
                else:
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                file_chunks = self._chunk_text(text, source=filename)
                all_chunks.extend(file_chunks)
                logger.info(f"  Chunked '{filename}' → {len(file_chunks)} chunks")
            except Exception as e:
                logger.error(f"Failed to read {filename}: {e}")

        self.chunks = all_chunks

        if not all_chunks:
            return

        # ── Store in ChromaDB with embeddings ─────────────────────
        if self._collection is not None:
            # Clear existing and re-add
            try:
                existing_ids = self._collection.get()["ids"]
                if existing_ids:
                    self._collection.delete(ids=existing_ids)
            except Exception:
                pass

            ids       = [c["id"]     for c in all_chunks]
            documents = [c["text"]   for c in all_chunks]
            metadatas = [{"source": c["source"]} for c in all_chunks]

            if self.api_key:
                logger.info(f"Generating embeddings for {len(all_chunks)} chunks...")
                embeddings = self._embed_batch(documents)
                valid = [(i, e) for i, e in enumerate(embeddings) if e is not None]

                if valid:
                    v_ids  = [ids[i]       for i, _ in valid]
                    v_docs = [documents[i] for i, _ in valid]
                    v_mets = [metadatas[i] for i, _ in valid]
                    v_embs = [e            for _, e  in valid]
                    self._collection.add(
                        ids=v_ids, documents=v_docs,
                        metadatas=v_mets, embeddings=v_embs
                    )
                    logger.info(f"Stored {len(valid)} chunks with embeddings in ChromaDB.")
                else:
                    # Store without embeddings (ChromaDB keyword fallback)
                    self._collection.add(ids=ids, documents=documents, metadatas=metadatas)
                    logger.info("Stored chunks in ChromaDB without embeddings (keyword mode).")
            else:
                self._collection.add(ids=ids, documents=documents, metadatas=metadatas)
                logger.info("Stored chunks in ChromaDB (no API key — keyword mode).")

        logger.info(f"RAG index built: {len(all_chunks)} total chunks.")

    # ── Load or Build ─────────────────────────────────────────────
    def _load_or_build(self):
        """Load existing ChromaDB collection or build fresh."""
        if self._collection is not None:
            count = self._collection.count()
            if count > 0:
                # Load chunks from ChromaDB into memory for keyword fallback
                try:
                    result = self._collection.get(include=["documents", "metadatas"])
                    self.chunks = [
                        {"id": rid, "text": doc, "source": meta.get("source", "")}
                        for rid, doc, meta in zip(
                            result["ids"], result["documents"], result["metadatas"]
                        )
                    ]
                    logger.info(f"Loaded {len(self.chunks)} chunks from ChromaDB.")
                    return
                except Exception as e:
                    logger.error(f"Failed to load from ChromaDB: {e}")

        # Build fresh
        self.build_index()

    # ── Keyword Fallback Search ───────────────────────────────────
    def _keyword_search(self, query: str, top_k: int = 3) -> List[Dict]:
        """TF-overlap keyword matching when vector search is unavailable."""
        query_words = set(re.findall(r"\w+", query.lower()))
        scores = []
        for chunk in self.chunks:
            words = re.findall(r"\w+", chunk["text"].lower())
            overlap = sum(1 for w in words if w in query_words)
            scores.append(overlap / (len(query_words) + 1))

        top_indices = np.argsort(scores)[::-1][:top_k]
        return [{"chunk": self.chunks[i], "score": float(scores[i])}
                for i in top_indices if scores[i] > 0]

    # ── Main Retrieve ─────────────────────────────────────────────
    def retrieve(self, query: str, top_k: int = 3) -> List[Dict]:
        """Retrieve top-k relevant policy chunks using ChromaDB vector search."""
        if not self.chunks:
            logger.info("RAG: no chunks in index.")
            return []

        # ── Try ChromaDB vector search ────────────────────────────
        if self._collection is not None and self.api_key:
            try:
                q_vec = self._embed_text(query)
                if q_vec:
                    results = self._collection.query(
                        query_embeddings=[q_vec],
                        n_results=min(top_k, self._collection.count()),
                        include=["documents", "metadatas", "distances"]
                    )
                    chunks_out = []
                    for doc, meta, dist in zip(
                        results["documents"][0],
                        results["metadatas"][0],
                        results["distances"][0]
                    ):
                        similarity = 1 - dist  # cosine distance → similarity
                        chunks_out.append({
                            "chunk": {"text": doc, "source": meta.get("source", "")},
                            "score": round(similarity, 4)
                        })
                    logger.info(f"ChromaDB vector search returned {len(chunks_out)} results.")
                    return chunks_out
            except Exception as e:
                logger.warning(f"ChromaDB query failed: {e}. Falling back to keyword search.")

        # ── Keyword Fallback ──────────────────────────────────────
        logger.info("Using keyword search fallback for retrieval.")
        return self._keyword_search(query, top_k)

    def rebuild(self):
        """Force a full re-index of policy documents."""
        if self._collection:
            try:
                ids = self._collection.get()["ids"]
                if ids:
                    self._collection.delete(ids=ids)
            except Exception:
                pass
        self.build_index()
