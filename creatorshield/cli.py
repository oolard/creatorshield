"""
CreatorShield CLI
Commands: setup, register, list, detect, verify, cert, export
"""
import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.progress import Progress, SpinnerColumn, TextColumn

from . import __version__
from .fingerprint import fingerprint_file
from .registry import register_work, get_work, list_works, update_ots, update_cert_path, search_works
from .identity import load_or_create_identity, sign_data, get_identity
from .timestamp import submit_to_calendar, verify_from_calendar, opentimestamps_status_url
from .certificate import generate_certificate
from .detect import detect_matches

console = Console()


def _banner():
    console.print(Panel.fit(
        f"[bold #1a1a2e]CreatorShield[/] [dim]v{__version__}[/]\n"
        "[dim]Provenance · Fingerprinting · Blockchain Timestamps · Certificates[/]",
        border_style="#1a1a2e"
    ))


@click.group()
def cli():
    """CreatorShield — protect your creative work with cryptographic provenance."""
    pass


@cli.command()
@click.option("--name", prompt="Your full name", help="Creator name")
@click.option("--email", prompt="Your email", help="Creator email")
def setup(name, email):
    """Set up your creator identity (generates Ed25519 keypair)."""
    _banner()
    identity = load_or_create_identity(name=name, email=email)
    console.print(f"\n[green]✓[/] Identity configured for [bold]{identity['name']}[/]")
    console.print(f"  Public key: [dim]{identity['public_key'][:40]}...[/]")
    console.print(f"  Stored at:  [dim]{Path.home() / '.creatorshield' / 'identity.json'}[/]")
    console.print("\n[dim]Your private key never leaves this machine.[/]")


@cli.command()
@click.argument("files", nargs=-1, required=True, type=click.Path(exists=True))
@click.option("--title", "-t", default=None, help="Work title (defaults to filename)")
@click.option("--description", "-d", default="", help="Description of the work")
@click.option("--tags", default="", help="Comma-separated tags")
@click.option("--no-timestamp", is_flag=True, help="Skip OpenTimestamps submission")
@click.option("--no-cert", is_flag=True, help="Skip certificate generation")
def register(files, title, description, tags, no_timestamp, no_cert):
    """Register one or more creative works with cryptographic provenance."""
    _banner()

    identity = get_identity()
    if not identity:
        console.print("[red]✗[/] No identity found. Run [bold]creatorshield setup[/] first.")
        sys.exit(1)

    tag_list = [t.strip() for t in tags.split(",") if t.strip()]

    for file_path in files:
        path = Path(file_path)
        console.rule(f"[bold]{path.name}[/]")

        with Progress(SpinnerColumn(), TextColumn("{task.description}"),
                      console=console, transient=True) as p:

            t1 = p.add_task("Fingerprinting...", total=None)
            fp = fingerprint_file(path)
            p.remove_task(t1)

            meta = {
                "title": title or path.name,
                "creator": identity["name"],
                "email": identity["email"],
                "description": description,
                "tags": tag_list,
            }

            t2 = p.add_task("Registering...", total=None)
            result = register_work(fp, meta)
            p.remove_task(t2)

        sha = fp["sha256"]

        if result["status"] == "already_registered":
            console.print(f"[yellow]⚠[/]  Already registered on {result['registered_at']}")
        else:
            console.print(f"[green]✓[/] Registered at {result['registered_at']}")

        console.print(f"  SHA-256:  [dim]{sha}[/]")
        if fp.get("perceptual_hash"):
            console.print(f"  pHash:    [dim]{fp['perceptual_hash']}[/]")
        if fp.get("word_count"):
            console.print(f"  Words:    [dim]{fp['word_count']}[/]")

        # Sign the hash with creator private key
        sig = sign_data(bytes.fromhex(sha), identity)

        # OpenTimestamps
        if not no_timestamp:
            with Progress(SpinnerColumn(), TextColumn("{task.description}"),
                          console=console, transient=True) as p:
                t3 = p.add_task("Submitting to Bitcoin blockchain (OTS)...", total=None)
                ots = submit_to_calendar(sha)
                p.remove_task(t3)

            if "error" in ots:
                console.print(f"  [yellow]OTS:[/] {ots['error']} (will retry on next verify)")
                update_ots(sha, "", "failed")
            else:
                update_ots(sha, ots["proof_b64"], "pending")
                console.print(f"  [green]OTS:[/] Submitted to {len(ots['servers'])} calendar(s)")
                console.print(f"  Verify: {opentimestamps_status_url(sha)}")

        # Certificate
        if not no_cert:
            work = get_work(sha)
            with Progress(SpinnerColumn(), TextColumn("{task.description}"),
                          console=console, transient=True) as p:
                t4 = p.add_task("Generating certificate...", total=None)
                cert_path = generate_certificate(work, identity, sig)
                p.remove_task(t4)
            update_cert_path(sha, str(cert_path))
            console.print(f"  [green]Cert:[/] {cert_path}")

    console.print()


@cli.command("list")
@click.option("--search", "-s", default=None, help="Search title/creator/tags")
def list_cmd(search):
    """List all registered works."""
    _banner()

    works = search_works(search) if search else list_works()

    if not works:
        console.print("[dim]No works registered yet. Use [bold]creatorshield register <file>[/][/]")
        return

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold #1a1a2e")
    table.add_column("#", style="dim", width=4)
    table.add_column("Title", min_width=20)
    table.add_column("Creator", min_width=15)
    table.add_column("Registered", min_width=20)
    table.add_column("OTS", width=10)
    table.add_column("SHA-256 (short)", width=18)

    for i, w in enumerate(works, 1):
        ots = w.get("ots_status", "—")
        ots_style = "green" if ots == "confirmed" else ("yellow" if ots == "pending" else "dim")
        table.add_row(
            str(i),
            w.get("title", "—"),
            w.get("creator", "—"),
            (w.get("registered_at") or "")[:19],
            f"[{ots_style}]{ots}[/]",
            (w.get("sha256") or "")[:16] + "...",
        )

    console.print(table)
    console.print(f"\n[dim]{len(works)} work(s) registered[/]")


@cli.command()
@click.argument("suspect_file", type=click.Path(exists=True))
@click.option("--threshold", default=10, help="Perceptual hash Hamming distance threshold (0-64)")
def detect(suspect_file, threshold):
    """Check if a file matches any registered work (exact + perceptual similarity)."""
    _banner()
    path = Path(suspect_file)

    with Progress(SpinnerColumn(), TextColumn("Comparing against registry..."),
                  console=console, transient=True) as p:
        p.add_task("", total=None)
        matches = detect_matches(path, threshold=threshold)

    if not matches:
        console.print(f"[green]✓[/] No matches found for [bold]{path.name}[/]")
        return

    console.print(f"[red]⚠  {len(matches)} match(es) found for {path.name}[/]\n")
    table = Table(box=box.ROUNDED, header_style="bold red")
    table.add_column("Match Type", width=16)
    table.add_column("Similarity", width=12)
    table.add_column("Registered Work")
    table.add_column("Creator")
    table.add_column("Registered")

    for m in matches:
        sim_pct = f"{m['similarity']*100:.1f}%"
        table.add_row(
            m["match_type"],
            sim_pct,
            m.get("title") or m["sha256"][:16],
            m.get("creator") or "—",
            (m.get("registered_at") or "")[:19],
        )

    console.print(table)
    console.print(
        "\n[dim]An exact match means the file is identical to a registered work. "
        "A perceptual match means visual/structural similarity — potential derivation.[/]"
    )


@cli.command()
@click.argument("sha256_hex")
def verify(sha256_hex):
    """Check OTS blockchain confirmation status for a registered work."""
    _banner()
    work = get_work(sha256_hex)
    if not work:
        console.print(f"[red]✗[/] No work found with SHA-256: {sha256_hex[:16]}...")
        sys.exit(1)

    console.print(f"[bold]{work['title']}[/] by {work['creator']}")
    console.print(f"Registered: {work['registered_at']}\n")

    proof_b64 = work.get("ots_proof")
    if not proof_b64:
        console.print("[yellow]⚠[/]  No OTS proof on record. Re-register to submit.")
        return

    with Progress(SpinnerColumn(), TextColumn("Checking Bitcoin confirmation..."),
                  console=console, transient=True) as p:
        p.add_task("", total=None)
        status = verify_from_calendar(sha256_hex, proof_b64)

    if status["status"] == "confirmed":
        update_ots(sha256_hex, proof_b64, "confirmed")
        console.print(f"[green]✓ CONFIRMED[/] on Bitcoin blockchain")
        console.print(f"  Calendar: {status['calendar']}")
    else:
        console.print(f"[yellow]⏳ PENDING[/] — Bitcoin confirmation takes ~1 hour")
        console.print(f"  {status.get('note','')}")

    console.print(f"\n  Verify URL: {opentimestamps_status_url(sha256_hex)}")


@cli.command()
@click.argument("sha256_hex")
def cert(sha256_hex):
    """Regenerate or open the PDF certificate for a registered work."""
    _banner()
    work = get_work(sha256_hex)
    if not work:
        console.print(f"[red]✗[/] No work found with SHA-256: {sha256_hex[:16]}...")
        sys.exit(1)

    identity = get_identity()
    if not identity:
        console.print("[red]✗[/] No identity. Run setup first.")
        sys.exit(1)

    fp = json.loads(work.get("fingerprints", "{}"))
    sig = sign_data(bytes.fromhex(work["sha256"]), identity)

    with Progress(SpinnerColumn(), TextColumn("Generating certificate..."),
                  console=console, transient=True) as p:
        p.add_task("", total=None)
        cert_path = generate_certificate(work, identity, sig)

    update_cert_path(work["sha256"], str(cert_path))
    console.print(f"[green]✓[/] Certificate: {cert_path}")

    import subprocess, platform
    if platform.system() == "Darwin":
        subprocess.run(["open", str(cert_path)])


@cli.command()
@click.option("--format", "fmt", type=click.Choice(["json", "csv"]), default="json")
@click.option("--output", "-o", default=None, help="Output file path")
def export(fmt, output):
    """Export your registry for backup or submission to rights organisations."""
    works = list_works()
    if fmt == "json":
        data = json.dumps(works, indent=2)
        ext = "json"
    else:
        import csv, io
        buf = io.StringIO()
        if works:
            writer = csv.DictWriter(buf, fieldnames=works[0].keys())
            writer.writeheader()
            writer.writerows(works)
        data = buf.getvalue()
        ext = "csv"

    if output:
        Path(output).write_text(data)
        console.print(f"[green]✓[/] Exported {len(works)} works to {output}")
    else:
        out_path = Path.home() / ".creatorshield" / f"registry_export.{ext}"
        out_path.write_text(data)
        console.print(f"[green]✓[/] Exported {len(works)} works to {out_path}")


if __name__ == "__main__":
    cli()
