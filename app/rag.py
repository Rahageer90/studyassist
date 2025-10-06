"""
RAG module for retrieving relevant chunks.
"""

import json
from pathlib import Path
from typing import List, Tuple

from .config import settings
from .constants import DEFAULT_TOP_K, SENTENCE_TRANSFORMER_MODEL
from .exceptions import JobNotFoundError


class RAGService:
    """Service for retrieval-augmented generation."""

    def __init__(self, settings):
        self.settings = settings
        self._faiss = None
        self._np = None
        self._sentence_transformer = None

    def _lazy_faiss(self):
        if self._faiss is None:
            import faiss
            self._faiss = faiss
        if self._np is None:
            import numpy as np
            self._np = np
        return self._faiss, self._np

    def _lazy_sentence_transformer(self):
        if self._sentence_transformer is None:
            from transformers import AutoTokenizer, AutoModel
            import torch
            self._tokenizer = AutoTokenizer.from_pretrained(SENTENCE_TRANSFORMER_MODEL)
            self._model = AutoModel.from_pretrained(SENTENCE_TRANSFORMER_MODEL)
            self._torch = torch
        return self._tokenizer, self._model, self._torch

    def _mean_pooling(self, model_output, attention_mask):
        """Mean pooling for sentence embeddings."""
        _, _, torch = self._lazy_sentence_transformer()
        token_embeddings = model_output[0]  # First element of model_output contains all token embeddings
        input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
        return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(input_mask_expanded.sum(1), min=1e-9)

    def retrieve_chunks(self, job_id: str, query: str, top_k: int = DEFAULT_TOP_K) -> List[Tuple[str, float]]:
        """
        Load FAISS index and chunks for a job, embed the query, return top_k chunks with scores.
        """
        faiss, np = self._lazy_faiss()
        tokenizer, model, torch = self._lazy_sentence_transformer()

        model_out_dir = self.settings.models_dir / job_id
        index_path = model_out_dir / "index.faiss"
        chunks_path = model_out_dir / "chunks.json"

        if not index_path.exists() or not chunks_path.exists():
            raise JobNotFoundError(job_id)

        index = faiss.read_index(str(index_path))
        with open(chunks_path, "r", encoding="utf-8") as f:
            chunks = json.load(f)

        # Encode query
        encoded_input = tokenizer([query], padding=True, truncation=True, return_tensors='pt')
        with torch.no_grad():
            model_output = model(**encoded_input)
        q_emb = self._mean_pooling(model_output, encoded_input['attention_mask'])
        q_emb = torch.nn.functional.normalize(q_emb, p=2, dim=1)
        q_emb = q_emb.numpy().astype("float32")

        D, I = index.search(q_emb, top_k)
        results = [(chunks[i], float(D[0][j])) for j, i in enumerate(I[0])]
        return results


# Global instance for backward compatibility
_rag_service = RAGService(settings)


def retrieve_chunks(job_id: str, query: str, top_k: int = DEFAULT_TOP_K) -> List[Tuple[str, float]]:
    """Retrieve chunks - delegates to RAGService."""
    return _rag_service.retrieve_chunks(job_id, query, top_k)
