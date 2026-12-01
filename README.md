# SUPER AI CHIP 0 — Ultimate Upgrade Edition

Windows-first, local-first AI engineering workbench for semiconductor research, RTL prototyping, software development and project planning.

## Included modules
- 21 specialist roles coordinated in a sequential workflow (not 21 independent models).
- AI task orchestration with offline template mode and optional OpenAI-compatible LLM.
- Chip Design Lab: CPU/GPU/NPU architecture planning, RTL workspace, Verilog save, Yosys and Verilator hooks.
- AI Developer / Project Builder for Python API, static website and chip RTL starters.
- arXiv research search and local PDF/TXT/MD indexing with SQLite full-text retrieval.
- Persistent local memory, heuristic source-code security scan, PC automation planner.
- Browser voice input (browser support and microphone permission required).
- Hardware monitor for OS, CPU/RAM and EDA tool availability.

Image generation, video understanding, full semantic vector RAG, GPU/NPU vendor telemetry and FPGA board control are integration points requiring additional services, drivers or hardware.

## Windows setup
1. Install Python 3.11 or 3.12 (64-bit).
2. Extract this project into a writable folder.
3. Double-click `run_windows.bat`.
4. Open http://127.0.0.1:8000.
5. Optional: install Ollama, download a model, and configure `.env`.
6. If no model is available, uncheck **Use configured LLM** for offline engineering checklists.

## Optional LLM configuration
Set `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` in `.env` or Render environment variables. API usage is billed by the model provider separately from a ChatGPT subscription. Never commit secrets.

## Render deployment
This repository includes a Dockerfile and `render.yaml`. Deploy the `main` branch as a Docker web service. Without an LLM provider key, use offline template mode. Render free services may sleep and their filesystem is ephemeral; local memory and uploaded knowledge are not durable.

## API
- `GET /api/health`, `/api/agents`, `/api/capabilities`, `/api/system/status`, `/api/eda/tools`, `/api/sources`
- `POST /api/tasks` — `{"goal":"...","mode":"discovery","use_llm":false}`
- `GET /api/research?q=chiplet`
- `POST /api/knowledge/upload` — PDF/TXT/MD multipart upload
- `GET /api/knowledge/search?q=memory`
- `POST /api/rtl` — `{"filename":"design.v","code":"..." }`
- `POST /api/eda/run/yosys?filename=design.v`
- `POST /api/eda/run/verilator?filename=design.v`
- `POST /api/memory`, `GET /api/memory?q=...`
- `POST /api/security/scan`
- `POST /api/projects/build`

## Engineering limits
This is a research and prototyping platform, not a tapeout-ready autonomous chip design system. It does not fabricate silicon or prove performance claims. The 21 roles are orchestrated sequentially. RAG is lexical SQLite search, security scanning is heuristic, and PC automation is planning-only. Full RTL-to-GDS requires a compatible PDK, libraries, constraints, physical design, DRC/LVS and independent signoff.
