"""Publish the Rigveda catalog, mandalas, suktas and mantras from the data checkout."""

from build_api import numbered, read_record, write_index
from dataset_tree import numbered_indexes, read_tree


def build_rigveda(dataset, output):
    split = (dataset / "data").is_dir()
    directory = dataset / ("data" if split else "mandalas")
    paths = numbered_indexes(directory) if split else sorted(directory.glob("*.json"))
    if len(paths) != 10 or (
        not split and [p.stem for p in paths] != [f"{n:02d}" for n in range(1, 11)]
    ):
        raise ValueError(f"Expected ten numbered mandalas in {directory}")

    mandalas = []
    for number, path in enumerate(paths, start=1):
        book = read_tree(path, ("suktas", "mantras")) if split else read_record(path)
        if type(book["number"]) is not int or book["number"] != number:
            raise ValueError(f"Mandala number does not match {path}")

        book_dir = output / str(number)
        context = {
            "work": "rigveda",
            "language": "sa",
            "script": "Devanagari",
            "mandala": number,
        }
        hymns = []
        for sukta, hymn in numbered(book["suktas"], f"sukta in {path}"):
            hymn_dir = book_dir / str(sukta)
            record = {**context, "sukta": sukta}
            verses = hymn["mantras"]
            for mantra, verse in numbered(verses, f"mantra in {number}.{sukta}"):
                if not isinstance(verse["text"], str) or not verse["text"].strip():
                    raise ValueError(
                        f"Empty Rigveda mantra at {number}.{sukta}.{mantra}"
                    )
                write_index(hymn_dir / str(mantra), {**record, **verse})
            write_index(
                hymn_dir, {**record, "mantra_count": len(verses), "mantras": verses}
            )
            hymns.append({"number": sukta, "mantra_count": len(verses)})

        mantra_count = sum(hymn["mantra_count"] for hymn in hymns)
        if len(hymns) != book["sukta_count"] or mantra_count != book["mantra_count"]:
            raise ValueError(f"Rigveda totals do not match {path}")
        counts = {"sukta_count": len(hymns), "mantra_count": mantra_count}
        write_index(book_dir, {**context, **counts, "suktas": hymns})
        mandalas.append({"number": number, **counts})

    catalog = {
        "id": "rigveda",
        "title": "Rigveda",
        "name": "ऋग्वेदः",
        "language": "sa",
        "script": "Devanagari",
        "mandala_count": len(mandalas),
        "sukta_count": sum(book["sukta_count"] for book in mandalas),
        "mantra_count": sum(book["mantra_count"] for book in mandalas),
        "mandalas": mandalas,
    }
    write_index(output, catalog)
    print(
        f"Generated {len(mandalas)} Rigveda mandalas, {catalog['sukta_count']} suktas and {catalog['mantra_count']} mantras"
    )
