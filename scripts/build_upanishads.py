"""Build work and mantra URLs from the Upanishads data repository."""

import re

from build_api import read_record, write_index


def build_upanishads(dataset, output):
    files = sorted((dataset / "texts").glob("*.json"))
    if not files:
        raise ValueError(f"No Upanishad records found in {dataset / 'texts'}")

    catalog = []
    for path in files:
        work = read_record(path)
        slug = work["id"]
        if slug != path.stem or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"Invalid work identifier in {path}")
        mantras = work.pop("mantras")
        if not mantras or len(mantras) != work["mantra_count"]:
            raise ValueError(f"Incorrect mantra count in {path}")
        source = work["source"]
        for key in ("attribution", "url", "license", "license_url"):
            if not source.get(key):
                raise ValueError(f"Missing source {key} in {path}")

        for number, mantra in enumerate(mantras, start=1):
            if type(mantra["number"]) is not int or mantra["number"] != number or not mantra["text"].strip():
                raise ValueError(f"Expected mantra {number} in {path}")
            record = {"work": slug, "language": work["language"], **mantra, "source": source}
            write_index(output / slug / str(number), record)
        write_index(output / slug, work)
        catalog.append({key: work[key] for key in ("id", "title", "name", "language", "mantra_count")})

    write_index(output, catalog)
    print(f"Generated {len(catalog)} Upanishad work(s) and {sum(w['mantra_count'] for w in catalog)} mantras")
