"""Publish the Kauthuma edition and its two continuously numbered archikas."""

from build_api import numbered, read_record, write_index
from dataset_tree import numbered_indexes


def build_samaveda(dataset, output):
    split = (dataset / "data").is_dir()
    directory = dataset / ("data" if split else "editions") / "kauthuma"
    edition = read_record(directory / ("index.json" if split else "edition.json"))
    if edition["id"] != directory.name or [p["id"] for p in edition["parts"]] != [
        "purvarchika",
        "uttararchika",
    ]:
        raise ValueError(
            "Expected the Purvarchika and Uttararchika of the Kauthuma edition"
        )
    edition_dir = output / edition["id"]
    first = 1
    for part in edition["parts"]:
        slug = part["id"]
        if split:
            records = [
                read_record(path) for path in numbered_indexes(directory / slug, first)
            ]
        else:
            records = read_record(directory / "archikas" / f"{slug}.json")
        if (
            part["first_mantra"] != first
            or part["mantra_count"] != len(records)
            or part["last_mantra"] != first + len(records) - 1
        ):
            raise ValueError(f"Mantra range disagrees with the {slug} records")
        part_dir = edition_dir / slug
        context = {
            "work": "samaveda",
            "edition": edition["id"],
            "part": slug,
            "language": edition["language"],
            "script": edition["script"],
        }
        for number, verse in numbered(records, slug, start=first):
            if not isinstance(verse["text"], str) or not verse["text"].strip():
                raise ValueError(f"Empty Samaveda mantra {number}")
            if slug == "uttararchika" and (
                type(verse.get("local_number")) is not int or verse["local_number"] < 1
            ):
                raise ValueError(
                    f"Missing printed local number for Samaveda mantra {number}"
                )
            write_index(part_dir / str(number), {**context, **verse})
        write_index(part_dir, {**context, **part, "mantras": records})
        first += len(records)
    if first - 1 != edition["mantra_count"]:
        raise ValueError("The two archikas disagree with the edition total")

    write_index(edition_dir, edition)
    summary = {
        key: edition[key]
        for key in ("id", "title", "name", "language", "script", "mantra_count")
    }
    write_index(
        output,
        {
            "id": "samaveda",
            "title": "Samaveda",
            "name": "सामवेदः",
            "editions": [summary],
        },
    )
    print(f"Generated two Samaveda archikas and {edition['mantra_count']} mantras")
