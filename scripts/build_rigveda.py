"""Publish the Rigveda catalog, mandalas, suktas and mantras from the data checkout."""

from build_api import read_record, write_index


def numbered(records, label):
    if not isinstance(records, list) or not records:
        raise ValueError(f"Expected a nonempty list of {label}")
    for number, record in enumerate(records, start=1):
        if type(record["number"]) is not int or record["number"] != number:
            raise ValueError(f"Expected {label} number {number}")
        yield number, record


def build_rigveda(dataset, output):
    directory = dataset / "mandalas"
    paths = sorted(directory.glob("*.json"))
    if [p.stem for p in paths] != [f"{number:02d}" for number in range(1, 11)]:
        raise ValueError(f"Expected mandala files 01 through 10 in {directory}")

    mandalas = []
    sources = []
    for number, path in enumerate(paths, start=1):
        book = read_record(path)
        if type(book["number"]) is not int or book["number"] != number:
            raise ValueError(f"Mandala number does not match {path}")

        source = book["source"]
        for key in ("title", "attribution", "revision_id", "url", "license", "license_url", "changes"):
            if not source.get(key):
                raise ValueError(f"Missing source {key} in {path}")
        if source not in sources:
            sources.append(source)

        book_dir = output / str(number)
        context = {"work": "rigveda", "language": "sa", "script": "Devanagari", "mandala": number}
        hymns = []
        for sukta, hymn in numbered(book["suktas"], f"sukta in {path}"):
            hymn_dir = book_dir / str(sukta)
            record = {**context, "sukta": sukta}
            verses = hymn["mantras"]
            for mantra, verse in numbered(verses, f"mantra in {number}.{sukta}"):
                if not isinstance(verse["text"], str) or not verse["text"].strip():
                    raise ValueError(f"Empty Rigveda mantra at {number}.{sukta}.{mantra}")
                write_index(hymn_dir / str(mantra), {**record, **verse, "source": source})
            write_index(hymn_dir, {**record, "mantra_count": len(verses), "mantras": verses, "source": source})
            hymns.append({"number": sukta, "mantra_count": len(verses)})

        mantra_count = sum(hymn["mantra_count"] for hymn in hymns)
        if len(hymns) != book["sukta_count"] or mantra_count != book["mantra_count"]:
            raise ValueError(f"Rigveda totals do not match {path}")
        counts = {"sukta_count": len(hymns), "mantra_count": mantra_count}
        write_index(book_dir, {**context, **counts, "suktas": hymns, "source": source})
        mandalas.append({"number": number, **counts})

    catalog = {
        "id": "rigveda", "title": "Rigveda", "name": "ऋग्वेदः", "language": "sa", "script": "Devanagari",
        "mandala_count": len(mandalas), "sukta_count": sum(book["sukta_count"] for book in mandalas),
        "mantra_count": sum(book["mantra_count"] for book in mandalas), "mandalas": mandalas, "sources": sources,
    }
    write_index(output, catalog)
    print(f"Generated {len(mandalas)} Rigveda mandalas, {catalog['sukta_count']} suktas and {catalog['mantra_count']} mantras")
