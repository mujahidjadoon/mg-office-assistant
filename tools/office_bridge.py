import csv
import json
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from harness.agent_loop import (
    ACTION_DELAY_SEC,
    WORKSPACE,
    log_event,
    require_approval,
)

ORIGINALS_DIR = BASE_DIR / "originals"

def list_originals() -> list[str]:
    ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(p.name for p in ORIGINALS_DIR.iterdir() if p.is_file())

def build_workspace_report(output_name: str = "office_report.md") -> str:
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    safe_name = Path(output_name).name
    target = WORKSPACE / safe_name

    notes = sorted(
        p for p in WORKSPACE.iterdir()
        if p.is_file() and p.suffix.lower() == ".txt"
    )
    originals = list_originals()

    if not require_approval(f"Generate sandbox report '{safe_name}' from {len(notes)} notes"):
        return "Report cancelled by user."

    time.sleep(ACTION_DELAY_SEC)

    lines = [
        "# MG-Office Assistant — Sandbox Report",
        "",
        f"- Read-only originals count: {len(originals)}",
        f"- Workspace notes included: {len(notes)}",
        "",
    ]
    for note in notes:
        lines.append(f"## {note.name}")
        lines.append("")
        lines.append(note.read_text(encoding="utf-8").strip())
        lines.append("")

    target.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    log_event({"event": "report_generated", "path": str(target), "sources": [n.name for n in notes]})
    return f"Report saved: {target}"

def export_notes_csv(csv_name: str = "workspace_notes.csv") -> str:
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    safe_name = Path(csv_name).name
    target = WORKSPACE / safe_name

    notes = sorted(
        p for p in WORKSPACE.iterdir()
        if p.is_file() and p.suffix.lower() == ".txt"
    )

    if not require_approval(f"Export CSV summary '{safe_name}'"):
        return "CSV export cancelled by user."

    time.sleep(ACTION_DELAY_SEC)

    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["filename", "bytes", "preview"])
        for note in notes:
            preview = " ".join(note.read_text(encoding="utf-8").split())[:120]
            writer.writerow([note.name, note.stat().st_size, preview])

    log_event({"event": "csv_exported", "path": str(target), "rows": len(notes)})
    return f"CSV saved: {target}"

if __name__ == "__main__":
    print(build_workspace_report())
    print(export_notes_csv())

def list_originals() -> list[str]:
    originals_dir = BASE_DIR / "originals"
    if not originals_dir.exists():
        return []
    return sorted(
        p.name for p in originals_dir.iterdir()
        if p.is_file() and not p.name.startswith(".")
    )

def read_original_safe(filename: str, max_chars: int = 4000) -> str:
    originals_dir = BASE_DIR / "originals"
    safe_name = Path(filename).name
    target = originals_dir / safe_name

    if not target.exists() or not target.is_file():
        return f"Original file not found: {safe_name}"

    if not require_approval(f"Read-only access to original '{safe_name}'"):
        return "Read cancelled by user."

    time.sleep(ACTION_DELAY_SEC)
    content = target.read_text(encoding="utf-8", errors="replace")[:max_chars]
    log_event({
        "event": "original_read",
        "path": str(target),
        "chars_read": len(content),
    })
    return content
