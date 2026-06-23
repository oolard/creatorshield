"""
CreatorShield Web UI — FastAPI server
"""
import json
import os
import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from creatorshield.fingerprint import fingerprint_file
from creatorshield.registry import (
    register_work, list_works, get_work, search_works, update_ots, update_cert_path
)
from creatorshield.identity import load_or_create_identity, sign_data, get_identity
from creatorshield.timestamp import submit_to_calendar, opentimestamps_status_url
from creatorshield.certificate import generate_certificate
from creatorshield.detect import detect_matches

app = FastAPI(title="CreatorShield", version="0.1.0")

WEB_DIR = Path(__file__).parent
STATIC_DIR = WEB_DIR / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _serve_html(name: str) -> HTMLResponse:
    return HTMLResponse((WEB_DIR / "templates" / name).read_text())


@app.get("/", response_class=HTMLResponse)
async def index():
    return _serve_html("index.html")


@app.get("/register", response_class=HTMLResponse)
async def register_page():
    return _serve_html("register.html")


@app.get("/library", response_class=HTMLResponse)
async def library_page():
    return _serve_html("library.html")


@app.get("/detect", response_class=HTMLResponse)
async def detect_page():
    return _serve_html("detect.html")


@app.get("/settings", response_class=HTMLResponse)
async def settings_page():
    return _serve_html("settings.html")


# ── API ────────────────────────────────────────────────────────────────────────

@app.get("/api/stats")
async def api_stats():
    works = list_works()
    confirmed = sum(1 for w in works if w.get("ots_status") == "confirmed")
    pending   = sum(1 for w in works if w.get("ots_status") == "pending")
    identity  = get_identity()
    return {
        "total": len(works),
        "confirmed": confirmed,
        "pending": pending,
        "identity": {
            "name": identity.get("name") if identity else None,
            "email": identity.get("email") if identity else None,
            "public_key": identity.get("public_key") if identity else None,
        } if identity else None,
    }


@app.get("/api/works")
async def api_list(q: str = ""):
    works = search_works(q) if q else list_works()
    # Parse fingerprints json for the response
    for w in works:
        if isinstance(w.get("fingerprints"), str):
            try:
                w["fingerprints"] = json.loads(w["fingerprints"])
            except Exception:
                pass
        if isinstance(w.get("tags"), str):
            try:
                w["tags"] = json.loads(w["tags"])
            except Exception:
                pass
    return works


@app.get("/api/works/{sha256}")
async def api_get_work(sha256: str):
    work = get_work(sha256)
    if not work:
        raise HTTPException(404, "Work not found")
    if isinstance(work.get("fingerprints"), str):
        work["fingerprints"] = json.loads(work["fingerprints"])
    if isinstance(work.get("tags"), str):
        work["tags"] = json.loads(work["tags"])
    return work


@app.post("/api/register")
async def api_register(
    file: UploadFile = File(...),
    title: str = Form(""),
    description: str = Form(""),
    tags: str = Form(""),
    submit_ots: bool = Form(True),
    gen_cert: bool = Form(True),
):
    identity = get_identity()
    if not identity:
        raise HTTPException(400, "No identity configured. Go to Settings first.")

    # Save upload to temp file preserving original name
    suffix = Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = Path(tmp.name)

    try:
        fp = fingerprint_file(tmp_path)
        fp["filename"] = file.filename  # restore original name

        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        meta = {
            "title": title or file.filename,
            "creator": identity["name"],
            "email": identity["email"],
            "description": description,
            "tags": tag_list,
        }

        result = register_work(fp, meta)
        sha = fp["sha256"]
        sig = sign_data(bytes.fromhex(sha), identity)

        ots_result = None
        if submit_ots:
            ots = submit_to_calendar(sha)
            if "error" not in ots:
                update_ots(sha, ots["proof_b64"], "pending")
                ots_result = {"status": "submitted", "servers": ots["servers"]}
            else:
                ots_result = {"status": "failed", "error": ots["error"]}

        cert_path_str = None
        if gen_cert:
            work = get_work(sha)
            cert_path = generate_certificate(work, identity, sig)
            update_cert_path(sha, str(cert_path))
            cert_path_str = str(cert_path)

        return {
            "status": result["status"],
            "sha256": sha,
            "registered_at": result["registered_at"],
            "fingerprints": fp,
            "ots": ots_result,
            "cert_path": cert_path_str,
            "ots_verify_url": opentimestamps_status_url(sha),
        }
    finally:
        tmp_path.unlink(missing_ok=True)


@app.post("/api/detect")
async def api_detect(
    file: UploadFile = File(...),
    threshold: int = Form(10),
):
    suffix = Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = Path(tmp.name)

    try:
        matches = detect_matches(tmp_path, threshold=threshold)
        return {"filename": file.filename, "matches": matches}
    finally:
        tmp_path.unlink(missing_ok=True)


@app.get("/api/cert/{sha256}")
async def api_cert_download(sha256: str):
    work = get_work(sha256)
    if not work:
        raise HTTPException(404, "Work not found")
    cert_path = work.get("cert_path")
    if not cert_path or not Path(cert_path).exists():
        # Regenerate
        identity = get_identity()
        if not identity:
            raise HTTPException(400, "No identity")
        sig = sign_data(bytes.fromhex(sha256), identity)
        cert_path = str(generate_certificate(work, identity, sig))
        update_cert_path(sha256, cert_path)
    return FileResponse(cert_path, media_type="application/pdf",
                        filename=f"creatorshield_cert_{sha256[:12]}.pdf")


@app.post("/api/setup")
async def api_setup(name: str = Form(...), email: str = Form(...)):
    identity = load_or_create_identity(name=name, email=email)
    return {"name": identity["name"], "email": identity["email"],
            "public_key": identity["public_key"]}


@app.get("/api/export")
async def api_export(fmt: str = "json"):
    works = list_works()
    if fmt == "csv":
        import csv, io
        buf = io.StringIO()
        if works:
            writer = csv.DictWriter(buf, fieldnames=works[0].keys())
            writer.writeheader()
            writer.writerows(works)
        content = buf.getvalue()
        from fastapi.responses import Response
        return Response(content, media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=creatorshield_registry.csv"})
    content = json.dumps(works, indent=2)
    from fastapi.responses import Response
    return Response(content, media_type="application/json",
                    headers={"Content-Disposition": "attachment; filename=creatorshield_registry.json"})
