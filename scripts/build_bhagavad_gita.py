"""Build a local Bhagavad Gita site from its dataset."""

import argparse
import json
import shutil
from pathlib import Path

from build_api import build_api
from build_library import build_library
from build_site import SearchText


def build_bhagavad_gita(dataset, output):
    root = Path(__file__).resolve().parents[1]

    build_api(dataset, output)
    shutil.copytree(root / "public", output, dirs_exist_ok=True)
    for name in ("LICENSE", "CODE_OF_CONDUCT.md"):
        shutil.copyfile(root / name, output / name)
    shutil.copyfile(root / "openapi" / "bhagavad-gita.yaml",
                    output / "bhagavad-gita" / "openapi.yaml")

    library = build_library(output, ["bhagavad-gita"])
    pages = [
        ("Vedic Scriptures Library", "index.html", "/"),
        ("Privacy Policy", "privacy-policy.html", "/privacy-policy.html"),
        ("Terms & Conditions", "terms-and-conditions.html", "/terms-and-conditions.html"),
    ]
    index = []
    for title, filename, url in pages:
        text = SearchText()
        text.feed((output / filename).read_text(encoding="utf-8"))
        index.append({"title": title, "url": url, "content": " ".join(text.words)})
    index.extend(sorted(library, key=lambda entry: entry["url"].count("/")))
    (output / "data.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    locations = "\n".join(
        f'  <url><loc>https://vedicscriptures.github.io{entry["url"]}</loc></url>'
        for entry in index
    )
    (output / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + locations + '\n</urlset>\n',
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Path to the bhagavad-gita checkout")
    parser.add_argument("output", type=Path, help="Directory for the generated Gita-only site")
    args = parser.parse_args()
    build_bhagavad_gita(args.dataset, args.output)
