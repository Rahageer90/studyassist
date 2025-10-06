"""
Custom exceptions for the StudyAssist application.
"""

from typing import Optional


class StudyAssistError(Exception):
    """Base exception for StudyAssist application."""
    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class JobNotFoundError(StudyAssistError):
    """Raised when a job is not found."""
    def __init__(self, job_id: str):
        super().__init__(f"Job not found: {job_id}", status_code=404)


class DocumentProcessingError(StudyAssistError):
    """Raised when document processing fails."""
    def __init__(self, message: str, file_path: Optional[str] = None):
        full_message = f"Document processing failed: {message}"
        if file_path:
            full_message += f" (file: {file_path})"
        super().__init__(full_message, status_code=500)


class InvalidFileTypeError(StudyAssistError):
    """Raised when an unsupported file type is uploaded."""
    def __init__(self, file_type: str):
        super().__init__(f"Unsupported file type: {file_type}", status_code=400)


class LLMGenerationError(StudyAssistError):
    """Raised when LLM generation fails."""
    def __init__(self, message: str):
        super().__init__(f"LLM generation failed: {message}", status_code=500)


class SlideGenerationError(StudyAssistError):
    """Raised when slide generation fails."""
    def __init__(self, message: str):
        super().__init__(f"Slide generation failed: {message}", status_code=500)


class ScriptGenerationError(StudyAssistError):
    """Raised when script generation fails."""
    def __init__(self, message: str):
        super().__init__(f"Script generation failed: {message}", status_code=500)


class RenderingError(StudyAssistError):
    """Raised when slide rendering fails."""
    def __init__(self, message: str):
        super().__init__(f"Slide rendering failed: {message}", status_code=500)


class TTSError(StudyAssistError):
    """Raised when text-to-speech fails."""
    def __init__(self, message: str):
        super().__init__(f"Text-to-speech failed: {message}", status_code=500)


class VideoCompositionError(StudyAssistError):
    """Raised when video composition fails."""
    def __init__(self, message: str):
        super().__init__(f"Video composition failed: {message}", status_code=500)
