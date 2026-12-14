"""Optional local NLP provider, enabled only when local model weights are present."""

import os
from pathlib import Path

from ..errors import ModelUnavailable
from .deterministic_provider import DeterministicProvider


class LocalProvider(DeterministicProvider):
    name = "local"

    def __init__(self):
        model_path = os.environ.get("RESEARCHMIND_EMBEDDING_MODEL_PATH", "").strip()
        if not model_path or not Path(model_path).is_dir():
            raise ModelUnavailable(
                "No approved local embedding model is configured.",
                category="local_model_missing",
                retryable=False,
            )
