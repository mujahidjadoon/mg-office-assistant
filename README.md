# MG-Office Assistant (Local Harness POC)

Local-first office agent harness on Apple Silicon (Mac mini M4, 16GB RAM), keeping model reasoning separate from deterministic file/report execution.

## Security Boundaries
- `originals/`: read-only source boundary (never modified by harness).
- `workspace/`: sandboxed output directory for notes, reports, and CSV exports.
- `require_approval()`: human-in-the-loop gate before writes/exports.
- Action pacing: configurable delay (`MG_ACTION_DELAY`, default `1.0s`).
- Audit log: append-only JSONL trail at `logs/audit.jsonl`.

## Verified Gates
- Core harness (`harness/agent_loop.py`) with env-driven `MG_MODEL` and `MG_API_URL` (baseline `llama3.1:latest`; Muse Glimmer 1.5 pending local endpoint).
- Voice bridge (`harness/voice_input.py`) implemented; hardware mic absent on Mac mini M4 (`0 in, 2 out`), WAV fallback ready.
- Sandbox office bridge (`tools/office_bridge.py`) + agent routing for `create_note`, `build_report`, and `export_csv`.
