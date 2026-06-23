# Policy Brief: Mandatory Creator Provenance for AI Training Data

**Author:** Oliver Janes · CreatorShield Project  
**Date:** June 2026  
**Audience:** Legislators, Rights Organisations, Collective Licensing Bodies

---

## The Problem

Large AI companies have trained foundation models on billions of copyrighted creative works —
images, music, text, code — without consent, attribution, or compensation. The economic value
extracted is asymmetric: a handful of corporations capture enormous wealth while the creators
whose work made that value possible receive nothing.

Current copyright law provides weak remedies because:
1. Training data ingestion is claimed as "fair use" / "text and data mining"
2. Causal attribution from training data to model output is technically disputed
3. Individual litigation is prohibitively expensive against trillion-dollar defendants

---

## The Four-Layer Solution

### Layer 1 — Provenance (Technical, Deployable Now)

- **What:** Creators cryptographically register their works before ingestion can occur.
  A SHA-256 hash + perceptual fingerprint is anchored to the Bitcoin blockchain via
  OpenTimestamps (free, open, tamper-proof, no central authority required).
- **Effect:** Creates an unforgeable prior-art record that predates any model training run.
- **Tool:** CreatorShield (open source) implements this today.

### Layer 2 — Disclosure (Legislative, 1-2 Year Horizon)

- **What:** Mandate that AI companies publish **training data manifests** — a cryptographic
  list of all content ingested. Analogous to ingredient lists on food packaging.
- **Precedent:** EU AI Act Article 53 (2025) already requires this for General Purpose AI.
  Enforcement mechanism is the missing piece.
- **Ask:** National legislation requiring manifest publication within 90 days of model release,
  with per-work fines for omission.

### Layer 3 — Collective Licensing (Structural, 2-3 Year Horizon)

- **What:** A statutory compulsory licence for AI training, modelled on music mechanical
  royalties (§115 in the US, s.66 in UK CDPA). AI companies pay into a central fund;
  creators receive payouts based on registry participation and usage signals.
- **Precedent:** The music industry solved an equivalent problem in 1909 (player pianos).
  The mechanism exists; it needs extending to AI.
- **Ask:** Legislation creating a compulsory AI Training Licence administered by an
  independent collective rights organisation (not industry-captured).

### Layer 4 — Enforcement (Legal, Parallel Track)

- **What:** Class action litigation using provenance records as evidence. CreatorShield
  certificates are machine-verifiable and court-admissible proof of prior creation.
- **Current cases:** NYT v. OpenAI, Getty v. Stability AI, Concord Music v. Anthropic.
  Each settlement or judgment sets royalty rate precedent.
- **Ask:** Legal aid funding for creator class actions; amicus briefs from rights organisations.

---

## Key Legislative Asks (Priority Order)

| # | Ask | Jurisdiction | Mechanism |
|---|-----|-------------|-----------|
| 1 | Training data manifest disclosure | EU (AI Act enforcement) | Regulatory guidance |
| 2 | Compulsory AI training licence | UK, Canada, Australia | Primary legislation |
| 3 | Creator registry for licence distribution | All | Delegated legislation |
| 4 | Membership inference as admissible evidence | All | Judicial guidance |
| 5 | Mandatory C2PA content credentials in AI tools | EU | Product regulation |

---

## What Creators Can Do Now

1. **Register your works** with CreatorShield before they appear in any public dataset
2. **Use C2PA content credentials** (built into Adobe Creative Cloud, coming to iOS)
3. **Join your national PRO** and ensure AI licensing is in your membership agreement
4. **Support collective litigation funds** (Authors Guild, NUJ, ALCS, etc.)
5. **Respond to government consultations** — the UK IPO, EU Commission, and US Copyright Office
   are all actively soliciting creator input in 2026

---

## Technical Appendix: How CreatorShield Provenance Works

```
Creator registers file
        │
        ▼
SHA-256 hash computed locally (file never leaves device)
        │
        ├──► Stored in local SQLite registry with timestamp
        │
        ├──► Signed with creator's Ed25519 private key
        │
        └──► Submitted to OpenTimestamps calendar servers
                    │
                    ▼
             Merkle root anchored to Bitcoin blockchain
             (~1 hour confirmation, permanent, trustless)
                    │
                    ▼
             PDF Certificate of Creative Origin generated
             (includes fingerprint, signature, OTS proof URL)
```

The resulting certificate constitutes **prima facie evidence** of:
- The work's existence at the registered time
- The creator's identity (via public key + signature)
- The work's cryptographic content (via SHA-256)

This evidence survives even if CreatorShield as an organisation ceases to exist —
the Bitcoin blockchain is the authority, not us.

---

## Contact

Oliver Janes · oejanes@gmail.com  
CreatorShield: https://github.com/creatorshield (forthcoming)
