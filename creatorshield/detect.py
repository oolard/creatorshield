"""
Similarity detection — check if a suspect file matches any registered work.
Uses SHA-256 exact match and perceptual hash Hamming distance for images.
"""
import json
from pathlib import Path

from .fingerprint import fingerprint_file
from .registry import list_works


def hamming_distance(h1: str, h2: str) -> int:
    """Hamming distance between two hex perceptual hashes."""
    try:
        i1 = int(h1, 16)
        i2 = int(h2, 16)
        return bin(i1 ^ i2).count("1")
    except ValueError:
        return 999


def detect_matches(suspect_path: Path, threshold: int = 10) -> list[dict]:
    """
    Compare a suspect file against all registered works.
    Returns list of matches with similarity scores.

    threshold: max Hamming distance for perceptual hash match (lower = stricter)
    """
    suspect_path = Path(suspect_path)
    suspect_fp = fingerprint_file(suspect_path)
    works = list_works()
    matches = []

    for work in works:
        fingerprints = json.loads(work.get("fingerprints", "{}"))
        match_result = {
            "sha256": work["sha256"],
            "title": work.get("title"),
            "creator": work.get("creator"),
            "registered_at": work.get("registered_at"),
            "match_type": None,
            "similarity": 0.0,
        }

        # Exact cryptographic match
        if suspect_fp["sha256"] == fingerprints.get("sha256"):
            match_result["match_type"] = "exact"
            match_result["similarity"] = 1.0
            matches.append(match_result)
            continue

        # Normalised text match (catches reformatting)
        if (suspect_fp.get("normalised_hash")
                and suspect_fp["normalised_hash"] == fingerprints.get("normalised_hash")):
            match_result["match_type"] = "text_normalised"
            match_result["similarity"] = 0.98
            matches.append(match_result)
            continue

        # Perceptual hash match for images
        s_phash = suspect_fp.get("perceptual_hash")
        r_phash = fingerprints.get("perceptual_hash")
        if s_phash and r_phash:
            dist = hamming_distance(s_phash, r_phash)
            if dist <= threshold:
                similarity = max(0.0, 1.0 - dist / 64.0)
                match_result["match_type"] = "perceptual"
                match_result["similarity"] = round(similarity, 3)
                match_result["hamming_distance"] = dist
                matches.append(match_result)

    matches.sort(key=lambda x: x["similarity"], reverse=True)
    return matches
