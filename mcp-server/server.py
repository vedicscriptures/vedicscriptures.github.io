"""Expose the six published Vedic Scriptures OpenAPI contracts over MCP stdio."""

import asyncio
from dataclasses import dataclass
import json
import re
import ssl
from urllib.parse import quote

import httpx
from jsonschema import Draft202012Validator
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
import truststore
import yaml


ORIGIN = "https://vedicscriptures.github.io"
COLLECTIONS = (
    "bhagavad-gita", "rigveda", "yajurveda", "samaveda", "atharvaveda", "upanishads",
)
PARAMETER = re.compile(r"\{([a-z][a-z0-9_]*)\}")
PATH_TEMPLATE = re.compile(r"/(?:[a-z0-9-]+/|\{[a-z][a-z0-9_]*\}/)*")
SLUG_PATTERN = "^[a-z0-9]+(?:-[a-z0-9]+)*$"


@dataclass(frozen=True)
class Operation:
    tool: types.Tool
    base_url: str
    template: str


async def load_operations(http, collection):
    base_url = f"{ORIGIN}/{collection}"
    response = await http.get(f"{base_url}/openapi.yaml")
    response.raise_for_status()
    spec = yaml.safe_load(response.content)
    if [server["url"] for server in spec["servers"]] != [base_url]:
        raise ValueError(f"Unexpected OpenAPI server for {collection}")

    operations = []
    for template, path_item in spec["paths"].items():
        if not PATH_TEMPLATE.fullmatch(template):
            raise ValueError(f"Unsupported path in {collection}: {template}")
        get = path_item["get"]
        parameters = path_item.get("parameters", []) + get.get("parameters", [])
        properties = {}
        for param in parameters:
            name = param["name"]
            if param["in"] != "path" or not param["required"] or name in properties:
                raise ValueError(f"Unsupported parameter in {collection}: {name}")
            schema = dict(param["schema"], description=param.get("description", name))
            if schema["type"] == "string":
                # Each string becomes one slug segment on the fixed API host.
                schema = {"allOf": [schema, {"type": "string", "pattern": SLUG_PATTERN}]}
            elif schema["type"] != "integer":
                raise ValueError(f"Unsupported parameter type in {collection}: {name}")
            properties[name] = schema

        if set(properties) != set(PARAMETER.findall(template)):
            raise ValueError(f"Path parameters do not match {collection}{template}")
        operation_id = re.sub(r"(?<!^)(?=[A-Z])", "_", get["operationId"]).lower()
        tool = types.Tool(
            name=f"{collection.replace('-', '_')}_{operation_id}",
            description=f"{spec['info']['title']}. {get['summary']}.",
            input_schema={
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
            annotations=types.ToolAnnotations(
                read_only_hint=True, destructive_hint=False, idempotent_hint=True,
                open_world_hint=True,
            ),
        )
        operations.append(Operation(tool, base_url, template))
    return operations


def message(text, *, is_error=False, data=None):
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=text)],
        structured_content=data,
        is_error=is_error,
    )


def create_server(http, operations):
    def input_schema(name):
        operation = operations.get(name)
        return operation.tool.input_schema if operation else None

    async def list_tools(_context, _params):
        return types.ListToolsResult(tools=[entry.tool for entry in operations.values()])

    async def call_tool(_context, params):
        entry = operations.get(params.name)
        if entry is None:
            return message(f"Unknown scripture tool: {params.name}", is_error=True)
        arguments = params.arguments or {}
        error = next(Draft202012Validator(entry.tool.input_schema).iter_errors(arguments), None)
        if error:
            return message(f"Invalid arguments: {error.message}", is_error=True)
        path = PARAMETER.sub(lambda match: quote(str(arguments[match[1]]), safe=""), entry.template)
        url = f"{entry.base_url}{path}"
        try:
            response = await http.get(url)
            if response.status_code == 404:
                return message(f"Scripture resource not found at {url}", is_error=True)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as error:
            return message(f"The scripture API returned HTTP {error.response.status_code}.", is_error=True)
        except httpx.RequestError:
            return message("The scripture API could not be reached.", is_error=True)
        except ValueError:
            return message("The scripture API returned invalid JSON.", is_error=True)
        return message(json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                       data={"data": payload})

    return Server(
        "vedic-scriptures",
        version="1.0.0",
        instructions="Read Sanskrit passages, English and Hindi translations where available, and collection metadata. Use the catalog tools to look up valid identifiers.",
        get_tool_input_schema=input_schema,
        on_list_tools=list_tools,
        on_call_tool=call_tool,
    )


async def main():
    tls = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    async with httpx.AsyncClient(timeout=20, verify=tls, follow_redirects=False) as http:
        groups = await asyncio.gather(*(load_operations(http, name) for name in COLLECTIONS))
        entries = [entry for group in groups for entry in group]
        operations = {entry.tool.name: entry for entry in entries}
        if len(operations) != len(entries):
            raise ValueError("Duplicate MCP tool names in the published OpenAPI specs")
        server = create_server(http, operations)
        async with stdio_server() as (read_stream, write_stream):
            await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
