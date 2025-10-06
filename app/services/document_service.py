"""
Document service for processing documents and building indexes.
"""

import json
from pathlib import Path
from typing import List, Dict, Any

from .base_service import BaseService
from ..constants import CHUNK_SIZE, CHUNK_OVERLAP, SENTENCE_TRANSFORMER_MODEL
from ..exceptions import DocumentProcessingError
from ..utils import write_json
from .job_service import JobService


class DocumentService(BaseService):
    """Service for document processing and indexing."""

    def __init__(self, settings):
        super().__init__(settings)
        self._faiss = None
        self._np = None
        self._sentence_transformer = None
        self.job_service = JobService(settings)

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
            from sentence_transformers import SentenceTransformer
            self._sentence_transformer = SentenceTransformer(SENTENCE_TRANSFORMER_MODEL)
        return self._sentence_transformer

    def extract_text(self, file_path: str) -> str:
        p = Path(file_path)
        if not p.exists():
            raise DocumentProcessingError(f"File not found: {file_path}")

        suffix = p.suffix.lower()
        try:
            if suffix == ".pdf":
                import fitz  # PyMuPDF
                texts = []
                with fitz.open(str(p)) as pdf:
                    for page in pdf:
                        text = page.get_text()
                        if text.strip():
                            texts.append(text)
                if not texts:
                    raise DocumentProcessingError(f"No extractable text found in PDF: {file_path}")
                return "\n\n".join(texts)

            elif suffix == ".docx":
                import docx
                doc = docx.Document(str(p))
                return "\n".join([para.text for para in doc.paragraphs])

            elif suffix == ".doc":
                import subprocess
                result = subprocess.run(["antiword", str(p)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if result.returncode != 0:
                    raise DocumentProcessingError(f"antiword failed: {result.stderr.decode()}")
                return result.stdout.decode()

            else:
                raise DocumentProcessingError(f"Unsupported file type: {suffix}")
        except Exception as e:
            raise DocumentProcessingError(str(e), file_path=file_path) from e

    def build_index_and_chunks(self, job_id: str, chunks: List[str]) -> Dict[str, Any]:
        faiss, np = self._lazy_faiss()
        em = self._lazy_sentence_transformer()

        embeddings = em.encode(chunks, convert_to_numpy=True, show_progress_bar=False).astype("float32")
        dim = embeddings.shape[1]
        index = faiss.IndexFlatL2(dim)
        index.add(embeddings)

        model_out_dir = self.settings.models_dir / job_id
        model_out_dir.mkdir(parents=True, exist_ok=True)
        index_path = str(model_out_dir / "index.faiss")
        faiss.write_index(index, index_path)

        chunks_path = model_out_dir / "chunks.json"
        with chunks_path.open("w", encoding="utf-8") as fh:
            json.dump(chunks, fh, ensure_ascii=False, indent=2)
        self.logger.info("Chunks written to %s", chunks_path)

        return {
            "index_path": index_path,
            "chunks_path": str(chunks_path),
            "dim": dim,
            "n_chunks": len(chunks)
        }

    def process_documents(self, paths: List[str], job_id: str = None) -> Dict[str, Any]:
        if job_id is None:
            job_id = self.job_service.create_job(paths)

        self.logger.info("Starting job %s", job_id)
        self.job_service.update_job_status(job_id, status="running")

        try:
            all_texts = []
            for p in paths:
                txt = self.extract_text(p)
                if not txt.strip():
                    raise DocumentProcessingError(f"No text extracted from {p}")
                self.logger.info("Extracted %d chars from %s", len(txt), p)
                all_texts.append(txt)

            full_text = "\n\n".join([t for t in all_texts if t])
            if not full_text.strip():
                raise DocumentProcessingError("No text extracted from inputs")

            from ..textchunker import chunk_documents
            chunks = chunk_documents([full_text], chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
            self.logger.info("Created %d chunks", len(chunks))

            index_meta = self.build_index_and_chunks(job_id, chunks)

            result = {
                "job_id": job_id,
                "n_chunks": len(chunks),
                "index_meta": index_meta
            }
            self.job_service.update_job_status(job_id, status="finished", result=result)
            self.logger.info("Job %s finished", job_id)
            return result

        except Exception as exc:
            self.logger.exception("Job %s failed: %s", job_id, exc)
            self.job_service.update_job_status(job_id, status="failed", error=str(exc))
            return {"error": str(exc)}
