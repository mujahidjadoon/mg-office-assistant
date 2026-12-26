import json
import os
import sys
import time
from pathlib import Path
import requests

BASE_DIR = Path.home() / "Desktop/MG-office assistant"
WORKSPACE = BASE_DIR / "workspace"
LOGS_DIR = BASE_DIR / "logs"
AUDIT_LOG = LOGS_DIR / "audit.jsonl"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

API_URL = os.getenv("MG_API_URL", "http://127.0.0.1:11434/api/chat")
MODEL = os.getenv("MG_MODEL", "llama3.1:latest")
ACTION_DELAY_SEC = float(os.getenv("MG_ACTION_DELAY", "1.0"))

def log_event(entry: dict):
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    entry["ts"] = time.time()
    with AUDIT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def require_approval(action_desc: str) -> bool:
    print(f"\n[APPROVAL REQUIRED] {action_desc}")
    choice = input("Approve? (y/n): ").strip().lower()
    approved = choice == "y"
    log_event({"event": "approval", "action": action_desc, "approved": approved, "model": MODEL})
    return approved

def create_note(filename: str, content: str) -> str:
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    target = WORKSPACE / safe_name

    if not require_approval(f"Write sandbox file '{safe_name}'"):
        return "Action cancelled by user."

    time.sleep(ACTION_DELAY_SEC)
    target.write_text(content, encoding="utf-8")
    log_event({"event": "file_written", "path": str(target), "model": MODEL})
    return f"Saved in sandbox: {target}"

def call_model(system_prompt: str, instruction: str) -> str:
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": instruction},
        ],
    }
    if "/v1/chat/completions" not in API_URL:
        payload["stream"] = False

    resp = requests.post(API_URL, json=payload, timeout=120)
    resp.raise_for_status()
    body = resp.json()

    if "choices" in body:
        return body["choices"][0]["message"]["content"].strip()
    return body["message"]["content"].strip()

def ask_agent(instruction: str) -> str:
    system_prompt = (
        "You are a local office assistant inside a strict harness. "
        "Reply ONLY with valid JSON using one of these shapes: "
        '{"tool":"list_originals"}, '
        '{"tool":"read_original","filename":"doc.txt"}, '
        '{"tool":"create_note","filename":"note.txt","content":"..."}, '
        '{"tool":"build_report","output_name":"office_report.md"}, '
        '{"tool":"export_csv","csv_name":"workspace_notes.csv"}, '
        'or {"tool":"reply","message":"..."}.'
    )
    raw = call_model(system_prompt, instruction)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        log_event({"event": "parse_fallback", "model": MODEL, "raw": raw[:500]})
        return raw

    tool = data.get("tool")
    if tool == "list_originals":
        from tools.office_bridge import list_originals
        files = list_originals()
        log_event({"event": "originals_listed", "count": len(files), "model": MODEL})
        return f"Originals ({len(files)}): {', '.join(files) if files else 'empty'}"
    if tool == "read_original":
        from tools.office_bridge import read_original_safe
        return read_original_safe(data.get("filename", ""))
    if tool == "create_note":
        return create_note(data.get("filename", "note.txt"), data.get("content", ""))
    if tool == "build_report":
        from tools.office_bridge import build_workspace_report
        return build_workspace_report(data.get("output_name", "office_report.md"))
    if tool == "export_csv":
        from tools.office_bridge import export_notes_csv
        return export_notes_csv(data.get("csv_name", "workspace_notes.csv"))
    return data.get("message", raw)

if __name__ == "__main__":
    print(f"[HARNESS] model={MODEL} endpoint={API_URL} delay={ACTION_DELAY_SEC}s")
    cmd = input("Command likhein: ").strip()
    if cmd:
        print(ask_agent(cmd))
