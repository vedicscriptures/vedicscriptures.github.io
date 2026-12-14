"""Serve dist locally with the same JSON directory indexes as GitHub Pages."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urljoin


class PagesHandler(SimpleHTTPRequestHandler):
    def list_directory(self, path):
        if (Path(path) / "index.json").is_file():
            self.path = urljoin(self.path, "index.json")
            return self.send_head()
        self.send_error(404)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--directory", type=Path, default=Path(__file__).resolve().parents[1] / "dist")
    args = parser.parse_args()
    port = args.port
    site = args.directory.resolve()
    handler = partial(PagesHandler, directory=str(site))
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"Preview at http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
