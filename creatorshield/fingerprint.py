"""
Multi-modal content fingerprinting.
Produces cryptographic + perceptual hashes for provenance registration.
"""
import hashlib
import mimetypes
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def perceptual_hash(path: Path) -> str | None:
    """Return perceptual hash for images; None for non-image files."""
    mime, _ = mimetypes.guess_type(str(path))
    if not mime or not mime.startswith("image/"):
        return None
    try:
        import imagehash
        from PIL import Image
        img = Image.open(path)
        return str(imagehash.phash(img))
    except Exception:
        return None


def text_fingerprint(path: Path) -> dict | None:
    """For text/code files: hash normalised content to catch reformatting."""
    mime, _ = mimetypes.guess_type(str(path))
    text_types = {"text/", "application/json", "application/javascript"}
    if not mime or not any(mime.startswith(t) for t in text_types):
        # Try reading as text anyway
        try:
            text = path.read_text(errors="ignore")
        except Exception:
            return None
    else:
        try:
            text = path.read_text(errors="ignore")
        except Exception:
            return None

    normalised = " ".join(text.split())  # collapse whitespace
    h = hashlib.sha256(normalised.encode()).hexdigest()
    word_count = len(text.split())
    char_count = len(text)
    return {"normalised_hash": h, "word_count": word_count, "char_count": char_count}


def fingerprint_file(path: Path) -> dict:
    path = Path(path)
    result = {
        "sha256": sha256(path),
        "size_bytes": path.stat().st_size,
        "filename": path.name,
        "suffix": path.suffix.lower(),
    }
    phash = perceptual_hash(path)
    if phash:
        result["perceptual_hash"] = phash

    tf = text_fingerprint(path)
    if tf:
        result.update(tf)

    return result
