# SUPER AI CHIP 0 — Chat & Task Workbench

## v2.0 additions
- ChatGPT-style chat UI, client-side conversation history, responsive layout and specialist sidebar.
- Image attachments passed to an OpenAI-compatible vision model.
- Optional image generation provider integration (API key and supported image model required; provider charges may apply).
- Local SVG flowchart/architecture diagram generation.
- Task Mode: plan → execute allow-listed actions → report per-action status.
- Actions: create web/Python API/chip RTL starter, write RTL, create diagram, arXiv search, run available Yosys/Icarus/Verilator, heuristic code scan.
- No arbitrary shell execution, PC takeover, GitHub write, or deployment from agent-generated plans.

## Windows setup
Install Python 3.11/3.12, extract, double-click run_windows.bat, open http://127.0.0.1:8000.

## AI chat
Set LLM_BASE_URL, LLM_API_KEY, LLM_MODEL in .env or Render Environment. Use a vision-capable model for image understanding. ChatGPT subscription does not include API usage; API provider billing is separate.

## Image generation
Optional IMAGE_BASE_URL, IMAGE_API_KEY, IMAGE_MODEL. Defaults to LLM_BASE_URL, LLM_API_KEY and gpt-image-1. Must be a compatible image generation API returning b64_json. Generated files are local and Render Free storage is ephemeral.

## API
GET /api/health, /api/agents, /api/capabilities
POST /api/chat (chat, image attachments, or task mode)
POST /api/images/generate
POST /api/diagrams
POST /api/tasks
GET /api/research?q=...
POST /api/rtl, POST /api/eda/run/{tool}?filename=...
POST /api/projects/build, POST /api/security/scan
POST /api/knowledge/upload, GET /api/knowledge/search?q=...

## Limits
The 21 roles are specialist prompts, not 21 independent AI models. Task Mode runs only bounded allow-listed local actions. Starter scaffolds need review and additional implementation. RTL requires simulation and signoff; this is not a tapeout-ready autonomous chip design system. Image understanding needs a vision model; image generation needs a separately configured image API.