# Vedic Scriptures MCP server

This Python MCP server exposes the 23 read-only endpoints for Bhagavad Gita, Rigveda, Yajurveda, Samaveda, Atharvaveda and the Upanishads. On startup, it reads the six published OpenAPI specs and turns each GET operation into a tool. The tools fetch live JSON and return the response under `data` in structured MCP results.

## Install

Use Python 3.11 or newer. From the website repository checkout, run

```sh
cd mcp-server
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The server uses stdio. It needs internet access to load the contracts at startup and retrieve API responses. The APIs are public and require no key.

## Connect an MCP client

In a client that uses the `mcpServers` JSON format, add the following entry. Use the absolute paths to the virtual environment's Python executable and `server.py`.

```json
{
  "mcpServers": {
    "vedic-scriptures": {
      "command": "/absolute/path/to/vedicscriptures.github.io/mcp-server/.venv/bin/python",
      "args": ["/absolute/path/to/vedicscriptures.github.io/mcp-server/server.py"]
    }
  }
}
```

For other stdio clients, use the same executable and script path as the server command and argument. On Windows, the executable is under `.venv/Scripts/python.exe`.

## Example calls

| Collection | Tool | Arguments |
| --- | --- | --- |
| Bhagavad Gita | `bhagavad_gita_get_slok` | `{"ch": 2, "sl": 47}` |
| Rigveda | `rigveda_get_mantra` | `{"mandala": 1, "sukta": 1, "mantra": 1}` |
| Yajurveda | `yajurveda_get_mantra` | `{"adhyaya": 1, "mantra": 1}` |
| Samaveda | `samaveda_get_mantra` | `{"archika": "uttararchika", "mantra": 651}` |
| Atharvaveda | `atharvaveda_get_mantra` | `{"kanda": 1, "sukta": 1, "mantra": 1}` |
| Upanishads | `upanishads_get_passage` | `{"work": "isha", "passage": 1}` |

Clients can list all tools after connecting. Catalog tools take no arguments and return collection metadata and identifiers. Full chapters and divisions can contain many verses. Use an individual verse or passage tool to retrieve a smaller response.

## Verify the server

```sh
.venv/bin/python smoke_test.py
```

The test starts the server as a subprocess, discovers all 23 tools over MCP, calls them with live examples, and compares their results with direct HTTPS responses. It also checks how the server handles an invalid identifier and a missing passage.
