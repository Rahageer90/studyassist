"""
Constants for the StudyAssist application.
"""

# Document processing
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 250
ALLOWED_EXTENSIONS = (".pdf", ".docx")
MAX_UPLOAD_SIZE_MB = 200

# RAG and retrieval
DEFAULT_TOP_K = 5
SLIDES_TOP_K = 8

# LLM generation
SLIDES_MAX_TOKENS = 1500
SCRIPT_MAX_TOKENS = 2500

# Models
SENTENCE_TRANSFORMER_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Job statuses
JOB_STATUS_CREATED = "created"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_FINISHED = "finished"
JOB_STATUS_FAILED = "failed"
JOB_STATUS_GENERATING = "generating"
JOB_STATUS_SLIDES_READY = "slides_ready"
JOB_STATUS_SCRIPT_READY = "script_ready"
