from __future__ import annotations

import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ModelArtifact:
    filename: str
    url: str
    sha256: str


@dataclass(frozen=True)
class ApprovedModelSpec:
    id: str
    display_name: str
    version: str
    license: str
    runtime: str
    provenance: str
    subdir: str
    model_file: ModelArtifact
    voices_file: ModelArtifact


KOKORO_V1_INT8 = ApprovedModelSpec(
    id="kokoro-v1.0-int8",
    display_name="Kokoro-82M v1.0 (ONNX INT8)",
    version="1.0.0",
    license="Apache-2.0",
    runtime="onnxruntime-cpu",
    provenance="https://huggingface.co/hexgrad/Kokoro-82M",
    subdir="kokoro-v1.0",
    model_file=ModelArtifact(
        filename="kokoro-v1.0.int8.onnx",
        url="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
        sha256="6E742170D309016E5891A994E1CE1559C702A2CCD0075E67EF7157974F6406CB",
    ),
    voices_file=ModelArtifact(
        filename="voices-v1.0.bin",
        url="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
        sha256="BCA610B8308E8D99F32E6FE4197E7EC01679264EFED0CAC9140FE9C29F1FBF7D",
    ),
)

APPROVED_MODELS: tuple[ApprovedModelSpec, ...] = (KOKORO_V1_INT8,)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


class ModelManager:
    """Discovers, verifies (SHA-256), and explicitly provisions approved local TTS models.
    Never downloads silently without explicit operator action."""

    def __init__(self, model_root: Path) -> None:
        self._root = model_root

    @property
    def root(self) -> Path:
        return self._root

    def paths_for(self, spec: ApprovedModelSpec = KOKORO_V1_INT8) -> tuple[Path, Path]:
        base = self._root / spec.subdir
        return base / spec.model_file.filename, base / spec.voices_file.filename

    def verify(self, spec: ApprovedModelSpec = KOKORO_V1_INT8) -> tuple[bool, str]:
        model_path, voices_path = self.paths_for(spec)
        if not model_path.exists() or not voices_path.exists():
            return False, "not_installed"
        if sha256_file(model_path) != spec.model_file.sha256:
            return False, "model_checksum_mismatch"
        if sha256_file(voices_path) != spec.voices_file.sha256:
            return False, "voices_checksum_mismatch"
        return True, "verified"

    def list_models(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for spec in APPROVED_MODELS:
            model_path, voices_path = self.paths_for(spec)
            installed = model_path.exists() and voices_path.exists()
            verified, status = self.verify(spec)
            size_bytes = 0
            if model_path.exists():
                size_bytes += model_path.stat().st_size
            if voices_path.exists():
                size_bytes += voices_path.stat().st_size
            results.append(
                {
                    "id": spec.id,
                    "display_name": spec.display_name,
                    "version": spec.version,
                    "license": spec.license,
                    "runtime": spec.runtime,
                    "provenance": spec.provenance,
                    "installed": installed,
                    "verified": verified,
                    "status": status,
                    "size_mb": round(size_bytes / (1024 * 1024), 2),
                    "default": spec.id == KOKORO_V1_INT8.id,
                }
            )
        return results

    def download(self, spec: ApprovedModelSpec = KOKORO_V1_INT8) -> tuple[Path, Path]:
        """Explicit operator-requested download with atomic temp-file replacement and SHA-256 check."""
        model_path, voices_path = self.paths_for(spec)
        model_path.parent.mkdir(parents=True, exist_ok=True)
        for artifact, dest in ((spec.model_file, model_path), (spec.voices_file, voices_path)):
            if dest.exists() and sha256_file(dest) == artifact.sha256:
                continue
            tmp = dest.with_suffix(dest.suffix + ".part")
            urllib.request.urlretrieve(artifact.url, tmp)
            digest = sha256_file(tmp)
            if digest != artifact.sha256:
                tmp.unlink(missing_ok=True)
                raise ValueError(
                    f"Checksum mismatch for {artifact.filename}: expected {artifact.sha256}, got {digest}"
                )
            tmp.replace(dest)
        return model_path, voices_path
