"""Call each MCP tool over stdio and compare its result with the live API."""

import asyncio
from pathlib import Path
import ssl
import sys

import httpx
from mcp import Client, StdioServerParameters
import truststore


EXAMPLES = {
    "bhagavad_gita_get_chapters": ("/bhagavad-gita/", {}),
    "bhagavad_gita_get_chapter": ("/bhagavad-gita/1/", {"ch": 1}),
    "bhagavad_gita_get_slok": ("/bhagavad-gita/1/1/", {"ch": 1, "sl": 1}),
    "rigveda_get_catalog": ("/rigveda/", {}),
    "rigveda_get_mandala": ("/rigveda/1/", {"mandala": 1}),
    "rigveda_get_sukta": ("/rigveda/1/1/", {"mandala": 1, "sukta": 1}),
    "rigveda_get_mantra": ("/rigveda/1/1/1/", {"mandala": 1, "sukta": 1, "mantra": 1}),
    "yajurveda_get_catalog": ("/yajurveda/", {}),
    "yajurveda_get_edition": ("/yajurveda/madhyandina/", {}),
    "yajurveda_get_adhyaya": ("/yajurveda/madhyandina/1/", {"adhyaya": 1}),
    "yajurveda_get_mantra": ("/yajurveda/madhyandina/1/1/", {"adhyaya": 1, "mantra": 1}),
    "samaveda_get_catalog": ("/samaveda/", {}),
    "samaveda_get_edition": ("/samaveda/kauthuma/", {}),
    "samaveda_get_archika": ("/samaveda/kauthuma/purvarchika/", {"archika": "purvarchika"}),
    "samaveda_get_mantra": ("/samaveda/kauthuma/uttararchika/651/", {"archika": "uttararchika", "mantra": 651}),
    "atharvaveda_get_catalog": ("/atharvaveda/", {}),
    "atharvaveda_get_edition": ("/atharvaveda/shaunaka/", {}),
    "atharvaveda_get_kanda": ("/atharvaveda/shaunaka/1/", {"kanda": 1}),
    "atharvaveda_get_sukta": ("/atharvaveda/shaunaka/1/1/", {"kanda": 1, "sukta": 1}),
    "atharvaveda_get_mantra": ("/atharvaveda/shaunaka/1/1/1/", {"kanda": 1, "sukta": 1, "mantra": 1}),
    "upanishads_get_catalog": ("/upanishads/", {}),
    "upanishads_get_work": ("/upanishads/isha/", {"work": "isha"}),
    "upanishads_get_passage": ("/upanishads/isha/1/", {"work": "isha", "passage": 1}),
}


async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("server.py").resolve())],
        env={"PYTHONDONTWRITEBYTECODE": "1"},
    )
    tls = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    async with (
        httpx.AsyncClient(base_url="https://vedicscriptures.github.io", timeout=30, verify=tls) as http,
        Client(server, read_timeout_seconds=45) as client,
    ):
        tools = (await client.list_tools()).tools
        assert {tool.name for tool in tools} == EXAMPLES.keys()

        async def verify(name, path, arguments):
            result, response = await asyncio.gather(client.call_tool(name, arguments), http.get(path))
            response.raise_for_status()
            assert not result.is_error, (name, result.content)
            assert result.structured_content == {"data": response.json()}, name
            print(f"PASS {name}")

        for name, (path, arguments) in EXAMPLES.items():
            await verify(name, path, arguments)

        invalid = await client.call_tool("upanishads_get_work", {"work": "../bhagavad-gita"})
        assert invalid.is_error
        unknown = await client.call_tool("upanishads_get_passage", {"work": "isha", "passage": 999999})
        assert unknown.is_error
        assert "not found" in unknown.content[0].text.lower()
    print("Passed all 23 MCP tools, invalid input and missing resource.")


if __name__ == "__main__":
    asyncio.run(main())
