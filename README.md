# CreatorShield

**Cryptographic provenance, blockchain timestamping, and similarity detection for creative works.**

Defend against AI companies training on your work without consent or compensation.

---

## What it does

| Feature | How |
|---------|-----|
| **Fingerprint** | SHA-256 + perceptual hash (images) + normalised text hash |
| **Register** | Local SQLite registry with full metadata |
| **Timestamp** | Anchors your work's hash to the Bitcoin blockchain via OpenTimestamps |
| **Certificate** | Generates a PDF Certificate of Creative Origin (court-admissible) |
| **Detect** | Checks if a suspect file matches any of your registered works |
| **Export** | JSON/CSV export for submission to rights organisations |

---

## Quickstart

```bash
# One-time setup
creatorshield setup

# Register your work (fingerprint + OTS timestamp + PDF cert)
creatorshield register my_painting.png --title "Untitled No. 3" --tags "digital,art"
creatorshield register my_novel_draft.txt --title "The Glass Sphere"

# List everything you've registered
creatorshield list

# Check if a suspect file matches your registered works
creatorshield detect suspect_image.jpg

# Check Bitcoin confirmation status
creatorshield verify <sha256>

# Export registry for your PRO or lawyer
creatorshield export --format json
```

---

## How the timestamp works

```
Your file → SHA-256 hash → OpenTimestamps calendars → Bitcoin blockchain
```

- Your file content **never leaves your machine** — only the hash is sent
- The Bitcoin blockchain provides a globally trusted, tamper-proof timestamp
- Confirmation takes ~1 hour; the proof is permanent and verifiable by anyone
- Verify any registration at: `https://opentimestamps.org`

---

## The four-layer strategy

See [POLICY_BRIEF.md](POLICY_BRIEF.md) for the full plan covering:
1. **Provenance** (this tool)
2. **Training data disclosure** (legislation)
3. **Collective licensing** (compulsory licence + PRO distribution)
4. **Enforcement** (litigation + class actions)

---

## Files created

| Path | Contents |
|------|----------|
| `~/.creatorshield/identity.json` | Your Ed25519 keypair (keep private) |
| `~/.creatorshield/registry.db` | SQLite registry of all registered works |
| `~/.creatorshield/certificates/` | PDF certificates |

---

## Requirements

- Python 3.11+
- Internet connection (for OTS submission only)

```bash
pip install -e .
```
