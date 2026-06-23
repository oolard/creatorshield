"""
Generates a PDF Certificate of Creative Origin.
Includes fingerprints, creator identity, OTS proof reference, and QR code.
"""
import json
import qrcode
import io
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable
)

CERT_DIR = Path.home() / ".creatorshield" / "certificates"


def _qr_image(data: str, size: int = 80) -> Image:
    qr = qrcode.QRCode(box_size=4, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return Image(buf, width=size, height=size)


def generate_certificate(work: dict, identity: dict, signature: str) -> Path:
    CERT_DIR.mkdir(parents=True, exist_ok=True)
    sha = work["sha256"][:16]
    cert_path = CERT_DIR / f"cert_{sha}.pdf"

    doc = SimpleDocTemplate(
        str(cert_path),
        pagesize=A4,
        leftMargin=20*mm, rightMargin=20*mm,
        topMargin=15*mm, bottomMargin=15*mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=22, textColor=colors.HexColor("#1a1a2e"), spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        "Sub", parent=styles["Normal"],
        fontSize=10, textColor=colors.HexColor("#555"), spaceAfter=12
    )
    label_style = ParagraphStyle(
        "Label", parent=styles["Normal"],
        fontSize=8, textColor=colors.HexColor("#888"), spaceBefore=6
    )
    value_style = ParagraphStyle(
        "Value", parent=styles["Normal"],
        fontSize=9, textColor=colors.HexColor("#111"), fontName="Courier"
    )
    section_style = ParagraphStyle(
        "Section", parent=styles["Normal"],
        fontSize=11, textColor=colors.HexColor("#1a1a2e"),
        fontName="Helvetica-Bold", spaceBefore=12, spaceAfter=4
    )

    fingerprints = json.loads(work.get("fingerprints", "{}"))
    registered_at = work.get("registered_at", "")
    ots_url = f"https://opentimestamps.org/cgi-bin/stamp.cgi?sha256={fingerprints.get('sha256','')}"

    story = []

    # Header
    story.append(Paragraph("CreatorShield", title_style))
    story.append(Paragraph("Certificate of Creative Origin", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1a1a2e")))
    story.append(Spacer(1, 8))

    # Work info + QR side by side
    qr = _qr_image(ots_url, size=90)
    work_rows = [
        [Paragraph("WORK TITLE", label_style), Paragraph(work.get("title", "—"), value_style)],
        [Paragraph("CREATOR", label_style), Paragraph(identity.get("name", "—"), value_style)],
        [Paragraph("EMAIL", label_style), Paragraph(identity.get("email", "—"), value_style)],
        [Paragraph("REGISTERED", label_style), Paragraph(registered_at, value_style)],
    ]
    if work.get("description"):
        work_rows.append([
            Paragraph("DESCRIPTION", label_style),
            Paragraph(work["description"][:200], value_style)
        ])

    info_table = Table(work_rows, colWidths=[35*mm, 110*mm])
    info_table.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))

    outer = Table([[info_table, qr]], colWidths=[150*mm, 30*mm])
    outer.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "TOP")]))
    story.append(outer)
    story.append(Spacer(1, 10))

    # Fingerprints section
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#ccc")))
    story.append(Paragraph("Cryptographic Fingerprints", section_style))

    fp_rows = [[Paragraph("FIELD", label_style), Paragraph("VALUE", label_style)]]
    for key, val in fingerprints.items():
        fp_rows.append([
            Paragraph(key.upper().replace("_", " "), label_style),
            Paragraph(str(val), value_style),
        ])
    fp_table = Table(fp_rows, colWidths=[45*mm, 130*mm])
    fp_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#f0f0f0")),
        ("GRID", (0,0), (-1,-1), 0.25, colors.HexColor("#ddd")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(fp_table)
    story.append(Spacer(1, 8))

    # Identity & signature
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#ccc")))
    story.append(Paragraph("Creator Identity (Ed25519)", section_style))
    id_rows = [
        [Paragraph("PUBLIC KEY", label_style), Paragraph(identity.get("public_key","—"), value_style)],
        [Paragraph("SIGNATURE", label_style), Paragraph(signature, value_style)],
    ]
    id_table = Table(id_rows, colWidths=[35*mm, 140*mm])
    id_table.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(id_table)

    # OTS section
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#ccc")))
    story.append(Paragraph("Blockchain Timestamp (OpenTimestamps)", section_style))
    ots_status = work.get("ots_status", "not submitted")
    story.append(Paragraph(f"STATUS: {ots_status.upper()}", label_style))
    story.append(Paragraph(ots_url, value_style))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "The SHA-256 digest of this work has been submitted to the Bitcoin blockchain "
        "via OpenTimestamps calendar servers. Once confirmed (~1 hour), the existence "
        "of this work at the registered timestamp is cryptographically provable without "
        "trusting any central authority.",
        subtitle_style
    ))

    # Footer
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#1a1a2e")))
    story.append(Paragraph(
        f"Generated by CreatorShield v0.1.0 · {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} · "
        "This certificate is machine-verifiable. Verify at: https://github.com/creatorshield",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=7,
                       textColor=colors.HexColor("#888"), spaceBefore=4)
    ))

    doc.build(story)
    return cert_path
