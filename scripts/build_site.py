"""Assemble the HTML site and the static API into dist for GitHub Pages."""

import argparse
import json
import shutil
from html.parser import HTMLParser
from pathlib import Path

from build_api import build_api
from build_library import build_library
from build_atharvaveda import build_atharvaveda
from build_rigveda import build_rigveda
from build_samaveda import build_samaveda
from build_upanishads import build_upanishads
from build_yajurveda import build_yajurveda


class SearchText(HTMLParser):
    """Extract searchable text from the main content of a documentation page."""

    def __init__(self):
        super().__init__()
        self.in_main = False
        self.words = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.in_main = True

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False

    def handle_data(self, data):
        if self.in_main:
            self.words.extend(data.split())


def build_site(dataset, upanishads, rigveda, yajurveda, samaveda, atharvaveda):
    root = Path(__file__).resolve().parents[1]
    output = root / "dist"
    build_api(dataset, output)
    build_upanishads(upanishads, output / "upanishads")
    build_rigveda(rigveda, output / "rigveda")
    build_yajurveda(yajurveda, output / "yajurveda")
    build_samaveda(samaveda, output / "samaveda")
    build_atharvaveda(atharvaveda, output / "atharvaveda")
    shutil.copytree(root / "public", output, dirs_exist_ok=True)
    for name in ("LICENSE", "CODE_OF_CONDUCT.md"):
        shutil.copyfile(root / name, output / name)

    for spec in (root / "openapi").glob("*.yaml"):
        shutil.copyfile(spec, output / spec.stem / "openapi.yaml")
    gita_spec = dataset / "openapi.yaml"
    published_gita_spec = output / "bhagavad-gita" / "openapi.yaml"
    if gita_spec.is_file():
        shutil.copyfile(gita_spec, published_gita_spec)
    else:
        published_gita_spec.unlink(missing_ok=True)

    docs = output / "docs"
    if docs.exists():
        shutil.rmtree(docs)
    library = build_library(output)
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
    locations = "\n".join(f'  <url><loc>https://vedicscriptures.github.io{entry["url"]}</loc></url>' for entry in index)
    (output / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + locations + '\n</urlset>\n', encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Path to the bhagavad-gita checkout")
    parser.add_argument("--upanishads", type=Path, help="Upanishads checkout (defaults to a sibling of the Gita checkout)")
    parser.add_argument("--rigveda", type=Path, help="Rigveda checkout (defaults to a sibling of the Gita checkout)")
    parser.add_argument("--yajurveda", type=Path, help="Yajurveda checkout (defaults to a sibling of the Gita checkout)")
    parser.add_argument("--samaveda", type=Path, help="Samaveda checkout (defaults to a sibling of the Gita checkout)")
    parser.add_argument("--atharvaveda", type=Path, help="Atharvaveda checkout (defaults to a sibling of the Gita checkout)")
    args = parser.parse_args()
    siblings = args.dataset.resolve().parent
    build_site(
        args.dataset, args.upanishads or siblings / "upanishads",
        args.rigveda or siblings / "rigveda", args.yajurveda or siblings / "yajurveda",
        args.samaveda or siblings / "samaveda", args.atharvaveda or siblings / "atharvaveda",
    )
