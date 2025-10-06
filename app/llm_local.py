import logging
from pathlib import Path
import threading
import torch
from transformers import pipeline
from app.config import settings

logger = logging.getLogger("studyassist.llm")
logger.setLevel(logging.INFO)

class LocalLLM:
    """
    Load and interface with a local LLaMA 3.2 model via Hugging Face Transformers.
    """

    _pipe = None
    _device = None
    _lock = threading.Lock()

    def __init__(self, model_path: Path = None, device: str = None):
        with LocalLLM._lock:
            if LocalLLM._pipe is None:
                model_path = model_path or settings.llm_model_path
                model_path = Path(model_path)

                if not model_path.exists():
                    raise FileNotFoundError(f"LLM model not found at {model_path}")

                logger.info("Loading LLaMA model from %s", model_path)

                # Detect device
                LocalLLM._device = device or ("cuda" if torch.cuda.is_available() else "cpu")

                # Initialize the Transformers pipeline
                LocalLLM._pipe = pipeline(
                    "text-generation",
                    model=str(model_path),
                    torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
                    device_map="auto" if torch.cuda.is_available() else None,
                )

        self.pipe = LocalLLM._pipe

    def generate(self, prompt: str, max_tokens: int = 512, temperature: float = 0.7) -> str:
        """
        Generate text from the local LLaMA model.
        """
        try:
            messages = [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ]
            outputs = self.pipe(
                messages,
                max_new_tokens=max_tokens,
                temperature=temperature,
            )
            # Extract generated text
            return outputs[0]["generated_text"][-1]["content"]
        except Exception:
            logger.exception("LLM generation failed")
            raise
