"""Build work and mantra URLs from the Upanishads data repository."""

import re

from build_api import numbered, read_record, write_index


def validate_khandas(khandas, mantras, path):
    offset = 0
    for number, khanda in numbered(khandas, "khanda"):
        count = khanda["mantra_count"]
        if type(count) is not int or count < 1 or offset + count > len(mantras):
            raise ValueError(f"Invalid size for khanda {number} in {path}")
        for local, mantra in enumerate(mantras[offset:offset + count], start=1):
            if (mantra["khanda"], mantra["number_in_khanda"]) != (number, local):
                raise ValueError(f"Expected khanda {number}, mantra {local} in {path}")
        offset += count
    if offset != len(mantras):
        raise ValueError(f"Khandas do not cover every mantra in {path}")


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
        if "khandas" in work:
            validate_khandas(work["khandas"], mantras, path)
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
