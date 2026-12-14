"""Publish the Shaunaka edition at kanda, sukta and individual mantra URLs."""

from build_api import numbered, read_record, write_index
from dataset_tree import numbered_indexes, read_tree


def build_atharvaveda(dataset, output):
    split = (dataset / "data").is_dir()
    directory = dataset / ("data" if split else "editions") / "shaunaka"
    edition = read_record(directory / ("index.json" if split else "edition.json"))
    paths = (
        numbered_indexes(directory)
        if split
        else sorted((directory / "kandas").glob("*.json"))
    )
    if edition["id"] != directory.name or edition["kanda_count"] != 20:
        raise ValueError("Expected the 20 kandas of the Shaunaka edition")
    if len(paths) != 20 or (
        not split and [p.stem for p in paths] != [f"{n:02d}" for n in range(1, 21)]
    ):
        raise ValueError(f"Expected twenty numbered kandas in {directory}")
    edition_dir = output / edition["id"]
    index = []
    for kanda, path in enumerate(paths, start=1):
        book = read_tree(path, ("suktas", "mantras")) if split else read_record(path)
        if split:
            # Keep the serialized kanda response in the original field order.
            for hymn in book["suktas"]:
                if "alternate_sukta" in hymn:
                    hymn["alternate_sukta"] = hymn.pop("alternate_sukta")
        if type(book["number"]) is not int or book["number"] != kanda:
            raise ValueError(f"Incorrect kanda number in {path}")
        context = {
            "work": "atharvaveda",
            "edition": edition["id"],
            "language": edition["language"],
            "script": edition["script"],
            "kanda": kanda,
        }
        book_dir = edition_dir / str(kanda)
        total = 0
        for sukta, hymn in numbered(book["suktas"], f"sukta in {path}"):
            detail = {**context, "sukta": sukta}
            if "alternate_sukta" in hymn:
                detail["alternate_sukta"] = hymn["alternate_sukta"]
            hymn_dir = book_dir / str(sukta)
            for number, verse in numbered(
                hymn["mantras"], f"mantra in {kanda}.{sukta}"
            ):
                if not isinstance(verse["text"], str) or not verse["text"].strip():
                    raise ValueError(
                        f"Empty Atharvaveda mantra at {kanda}.{sukta}.{number}"
                    )
                printed = verse["printed_number"]
                if printed is not None and (type(printed) is not int or printed < 1):
                    raise ValueError(
                        f"Invalid printed number at {kanda}.{sukta}.{number}"
                    )
                write_index(hymn_dir / str(number), {**detail, **verse})
            count = len(hymn["mantras"])
            write_index(
                hymn_dir, {**detail, "mantra_count": count, "mantras": hymn["mantras"]}
            )
            total += count
        if len(book["suktas"]) != book["sukta_count"] or total != book["mantra_count"]:
            raise ValueError(f"Incorrect totals in {path}")
        write_index(book_dir, {**context, **book})
        index.append(
            {"number": kanda, "sukta_count": book["sukta_count"], "mantra_count": total}
        )

    if any(
        edition[key] != sum(book[key] for book in index)
        for key in ("sukta_count", "mantra_count")
    ):
        raise ValueError("Shaunaka edition totals disagree with the kanda records")
    write_index(edition_dir, {**edition, "kandas": index})
    summary = {
        key: edition[key]
        for key in (
            "id",
            "name",
            "title",
            "language",
            "script",
            "kanda_count",
            "sukta_count",
            "mantra_count",
        )
    }
    write_index(
        output,
        {
            "id": "atharvaveda",
            "name": "अथर्ववेदः",
            "title": "Atharvaveda",
            "editions": [summary],
        },
    )
    print(
        f"Generated {len(index)} Atharvaveda kandas, {edition['sukta_count']} suktas and {edition['mantra_count']} mantras"
    )
