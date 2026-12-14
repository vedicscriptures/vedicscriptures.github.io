"""Regenerate IAST in a canonical scripture checkout with indic-transliteration 2.3.110."""

import argparse
import json
from pathlib import Path
import unicodedata

from indic_transliteration import sanscript


PATTERNS = {
    "bhagavad-gita": ("slok/*.json", "chapter/*.json"),
    "rigveda": ("mandalas/*.json",),
    "yajurveda": ("editions/*/chapters/*.json",),
    "samaveda": ("editions/*/archikas/*.json",),
    "atharvaveda": ("editions/*/kandas/*.json",),
    "upanishads": ("texts/*.json",),
}


def romanize(text):
    # Both candrabindu spellings use m with chandrabindu in the Roman output.
    # Join controls select a Devanagari glyph and carry no phonetic value.
    text = text.translate(str.maketrans({"ँ": "ꣳ", "\u200c": None, "\u200d": None}))
    roman = sanscript.transliterate(text, sanscript.DEVANAGARI, sanscript.IAST)
    return unicodedata.normalize("NFC", roman)


def forms(record):
    if isinstance(record, list):
        for entry in record:
            yield from forms(entry)
        return
    if "slok" in record:
        yield record, "slok", "iast"
    elif "chapter_number" in record:
        yield record, "name", "name_iast"
    elif "text" in record and "number" in record:
        yield record, "text", "iast"
    else:
        for field in ("opening_invocation", "closing_invocation", "closing_formula"):
            if field in record:
                yield record, field, field + "_iast"
        for field in ("suktas", "mantras", "vallis"):
            if field in record:
                yield from forms(record[field])


def update(dataset, check):
    count = 0
    patterns = (
        ("data/**/index.json",)
        if (dataset / "data").is_dir()
        else PATTERNS[dataset.name]
    )
    for pattern in patterns:
        paths = sorted(dataset.glob(pattern))
        if not paths:
            raise ValueError(f"No files match {pattern} in {dataset}")
        for path in paths:
            data = json.loads(path.read_bytes())
            changed = False
            for row, source, field in forms(data):
                count += 1
                value = romanize(row[source])
                if row.get(field) != value:
                    if check:
                        raise ValueError(
                            f"{path}: missing or stale {field} at {row.get('number', source)}"
                        )
                    row[field] = value
                    changed = True
            if changed:
                path.write_text(
                    json.dumps(data, ensure_ascii=False, indent=4) + "\n",
                    encoding="utf-8",
                )
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "datasets", nargs="+", type=Path, help="Canonical dataset checkout(s)"
    )
    parser.add_argument(
        "--check", action="store_true", help="Fail on missing or out-of-date IAST"
    )
    args = parser.parse_args()
    for dataset in args.datasets:
        print(f"{dataset.name}: {update(dataset, args.check)} IAST fields")
