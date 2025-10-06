import re
from typing import List


def simple_chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> List[str]:
    """
    Splits input text into chunks of approximately `chunk_size` characters,
    with optional overlap between chunks.
    """
    text = re.sub(r'\s+', ' ', text).strip()
    if not text:
        return []

    sentences = re.split(r'(?<=[\.\?\!])\s+', text)
    chunks = []
    cur = ""
    for s in sentences:
        if len(cur) + len(s) + 1 <= chunk_size:
            cur = (cur + " " + s).strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)

    if overlap <= 0 or len(chunks) == 1:
        return chunks

    merged = []
    for i in range(len(chunks)):
        start = max(0, i - 1)
        combo = " ".join(chunks[start:i + 1])
        merged.append(combo)
    return merged


# ✅ Alias so worker.py can import it
def chunk_documents(documents: List[str], chunk_size: int = 1200, overlap: int = 200) -> List[str]:
    """
    Splits a list of documents into chunks using `simple_chunk_text`.
    """
    all_chunks = []
    for doc in documents:
        all_chunks.extend(simple_chunk_text(doc, chunk_size=chunk_size, overlap=overlap))
    return all_chunks
