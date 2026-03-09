# KiPilot

An AI assistant that lives inside KiCad. You describe a circuit in plain
English -- "add a 3.3V LDO with input and output caps" -- and it returns a
structured **schematic plan**: which components to place, how to wire them,
and any design warnings to watch out for.

The plan is displayed as a preview inside KiCad. It is *not* raw KiCad file
text; it is a machine-readable intermediate representation (IR) that a future
step could use to automatically place symbols and draw wires.

> **Status:** Early prototype. The mock provider returns a hardcoded LDO
> circuit for any prompt. OpenAI and Ollama providers are stubbed out but
> not yet implemented.

## How it works

```
 KiCad (plugin)                         WSL / server
 +---------------------------+          +-------------------------+
 | 1. User clicks toolbar    |          |                         |
 |    button, types prompt   |          |                         |
 |                           |   HTTP   |                         |
 | 2. Plugin collects board  +--------->| 3. Backend receives     |
 |    context (existing      |   POST   |    prompt + context,    |
 |    components, nets,      |  /plan   |    calls LLM provider   |
 |    KiCad version)         |          |                         |
 |                           |<---------+ 4. Returns structured   |
 | 5. Plugin shows preview   |   JSON   |    SchematicPlan        |
 |    dialog with the plan   |          |                         |
 +---------------------------+          +-------------------------+
```

The plugin runs inside KiCad on Windows. The backend runs anywhere Python
runs (tested on WSL/Linux). They communicate over HTTP on `localhost:8000`.

## What the output looks like

The backend returns a JSON response with four sections:

| Section        | Description                                                  |
|----------------|--------------------------------------------------------------|
| `summary`      | One-sentence description of the planned circuit              |
| `components`   | List of parts: reference, value, symbol, footprint, notes    |
| `nets`         | Named electrical connections with pin-level membership       |
| `warnings`     | Design notes the user should review before proceeding        |

Example (abbreviated):

```json
{
  "plan": {
    "summary": "3.3 V LDO regulator (AMS1117-3.3) with input/output decoupling",
    "components": [
      { "ref": "U1", "value": "AMS1117-3.3", "symbol": "Regulator_Linear:AMS1117-3.3" },
      { "ref": "C1", "value": "10uF",        "symbol": "Device:C" },
      { "ref": "C2", "value": "22uF",        "symbol": "Device:C" }
    ],
    "nets": [
      { "name": "VIN",  "members": [{"ref": "C1", "pin": "1"}, {"ref": "U1", "pin": "3"}] },
      { "name": "VOUT", "members": [{"ref": "U1", "pin": "2"}, {"ref": "C2", "pin": "1"}] },
      { "name": "GND",  "members": [{"ref": "C1", "pin": "2"}, {"ref": "U1", "pin": "1"}, {"ref": "C2", "pin": "2"}] }
    ],
    "warnings": ["Verify AMS1117 dropout voltage suits your input range"]
  },
  "provider": "mock"
}
```

## Project structure

This is a Python monorepo managed by [uv](https://docs.astral.sh/uv/)
workspaces.

```
kipilot/
  pyproject.toml              # workspace root
  .env.example                # backend config template

  packages/
    schemas/                  # Pydantic models (shared between backend + plugin)
      src/kipilot_schemas/
        ir.py                 #   SchematicPlan, Component, Net, NetMember
        api.py                #   PlanRequest, PlanResponse, KiCadContext

    backend/                  # FastAPI server
      src/kipilot_backend/
        main.py               #   app factory, /health endpoint
        config.py             #   pydantic-settings (env vars / .env)
        routes/plan.py        #   POST /plan
        providers/
          mock.py             #   hardcoded LDO plan (working)
          openai_provider.py  #   stub
          ollama_provider.py  #   stub
      tests/
        test_plan_route.py    #   7 tests (health, plan shape, validation)

    plugin/                   # KiCad plugin (dual KiCad 8 + 9 support)
      plugin.json             #   KiCad 9 IPC plugin manifest
      metadata.json           #   KiCad 8 PCM metadata
      requirements.txt        #   deps installed by KiCad 9 into its venv
      run_kipilot.py          #   KiCad 9 IPC flat entrypoint
      src/kipilot/
        __init__.py           #   KiCad 8 ActionPlugin auto-register
        action.py             #   KiCad 8 ActionPlugin (wx, pcbnew API)
        ipc_runner.py         #   KiCad 9 IPC orchestrator (wx.App subprocess)
        client.py             #   HTTP client (urllib for KiCad 8, httpx for 9)
        dialog_wx.py          #   prompt dialog (wxPython)
        preview_wx.py         #   plan preview dialog (wxPython)
```

## Quick start

### Prerequisites

- **Python 3.12+**
- **[uv](https://docs.astral.sh/uv/)** (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- **KiCad 8 or 9** (for the plugin side)

### 1. Clone and install

```bash
git clone https://github.com/<you>/kipilot.git
cd kipilot
uv sync
```

### 2. Start the backend

```bash
# mock provider (no API keys needed)
uv run kipilot-backend
```

The server starts on `http://127.0.0.1:8000`. Verify:

```bash
curl http://localhost:8000/health
# {"status":"ok","provider":"mock"}
```

If KiCad is running on a different machine or in Windows while the backend
runs in WSL, bind to all interfaces:

```bash
BACKEND_HOST=0.0.0.0 uv run kipilot-backend
```

### 3. Install the plugin

#### KiCad 9 (IPC plugin -- recommended)

Copy the plugin directory to KiCad's user plugins path:

| Platform | Destination |
|----------|-------------|
| Windows  | `%USERPROFILE%\Documents\KiCad\9.0\plugins\kipilot\` |
| Linux    | `~/.local/share/KiCad/9.0/plugins/kipilot/` |
| macOS    | `~/Documents/KiCad/9.0/plugins/kipilot/` |

The directory must contain:

```
kipilot/
  plugin.json
  requirements.txt
  run_kipilot.py
  kipilot/
    __init__.py
    __main__.py
    client.py
    dialog_wx.py
    preview_wx.py
    ipc_runner.py
    icon.png
```

On next launch, KiCad creates a Python virtual environment for the plugin,
installs dependencies from `requirements.txt`, and adds a toolbar button
to pcbnew. This may take a minute the first time (wxPython is ~17 MB).

**Important:** The KiCad 9 IPC API server must be enabled. In KiCad,
go to **Preferences > Preferences > Common > API** and check
**Enable IPC API server**, then restart KiCad.

#### KiCad 8 (ActionPlugin -- legacy fallback)

Copy only the inner `kipilot/` package (plus `action.py` and the
wx dialogs) to KiCad's scripting plugins directory:

```
<Documents>/KiCad/9.0/scripting/plugins/kipilot/
  __init__.py
  action.py
  client.py
  dialog_wx.py
  preview_wx.py
  icon.png
```

The plugin auto-registers via `__init__.py` and appears in the **Tools**
menu and toolbar.

### 4. Run tests

```bash
uv run pytest
```

All 7 tests should pass (health check, plan shape, component fields, net
members, validation).

## Backend configuration

All settings can be set via environment variables or a `.env` file in the
project root. Copy `.env.example` to `.env` to get started.

| Variable          | Default              | Description                        |
|-------------------|----------------------|------------------------------------|
| `PROVIDER`        | `mock`               | LLM provider: `mock`, `openai`, `ollama` |
| `BACKEND_HOST`    | `127.0.0.1`          | Server bind address                |
| `BACKEND_PORT`    | `8000`               | Server port                        |
| `OPENAI_API_KEY`  | *(empty)*            | Required when `PROVIDER=openai`    |
| `OPENAI_MODEL`    | `gpt-4o`             | OpenAI model name                  |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL               |
| `OLLAMA_MODEL`    | `llama3`             | Ollama model name                  |

## Plugin configuration

The plugin stores its backend URL in `~/.config/kipilot/config.json`.
The default is `http://127.0.0.1:8000`. You can change it in the prompt
dialog each time you use the plugin -- the last-used URL is persisted.

## Roadmap

- [ ] OpenAI provider (structured output via function calling)
- [ ] Ollama provider (local LLM support)
- [ ] Translate SchematicPlan IR into actual KiCad schematic modifications
- [ ] Better prompt engineering with few-shot examples
- [ ] Plugin settings panel in KiCad preferences

## License

MIT
