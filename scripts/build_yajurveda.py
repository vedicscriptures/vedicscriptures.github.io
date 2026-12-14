"""Build the Yajurveda edition catalog and Madhyandina chapter and mantra routes."""

from build_api import numbered, read_record, write_index
from dataset_tree import numbered_indexes, read_tree


def build_yajurveda(dataset, output):
    split = (dataset / "data").is_dir()
    directory = dataset / ("data" if split else "editions") / "madhyandina"
    edition = read_record(directory / ("index.json" if split else "edition.json"))
    if edition["id"] != directory.name or edition["chapter_count"] != 40:
        raise ValueError("Expected the 40 adhyayas of the Madhyandina edition")
    paths = (
        numbered_indexes(directory)
        if split
        else sorted((directory / "chapters").glob("*.json"))
    )
    if len(paths) != 40 or (
        not split and [p.stem for p in paths] != [f"{n:02d}" for n in range(1, 41)]
    ):
        raise ValueError(f"Expected forty numbered chapters in {directory}")

    chapters = []
    edition_dir = output / directory.name
    for chapter, path in enumerate(paths, 1):
        book = read_tree(path, ("mantras",)) if split else read_record(path)
        verses = book["mantras"]
        if (
            type(book["number"]) is not int
            or book["number"] != chapter
            or len(verses) != book["mantra_count"]
        ):
            raise ValueError(f"Incorrect chapter number or mantra count in {path}")
        context = {
            "work": "yajurveda",
            "edition": edition["id"],
            "language": edition["language"],
            "script": edition["script"],
            "adhyaya": chapter,
        }
        chapter_dir = edition_dir / str(chapter)
        for number, verse in numbered(verses, f"mantra in {path}"):
            if not isinstance(verse["text"], str) or not verse["text"].strip():
                raise ValueError(f"Empty mantra at {chapter}.{number}")
            write_index(chapter_dir / str(number), {**context, **verse})
        write_index(
            chapter_dir, {**context, "mantra_count": len(verses), "mantras": verses}
        )
        chapters.append({"number": chapter, "mantra_count": len(verses)})

    total = sum(chapter["mantra_count"] for chapter in chapters)
    if total != edition["mantra_count"]:
        raise ValueError("Chapter counts disagree with the Madhyandina edition total")
    write_index(edition_dir, {**edition, "chapters": chapters})
    write_index(
        output,
        {
            "id": "yajurveda",
            "title": "Yajurveda",
            "name": "यजुर्वेदः",
            "editions": [edition],
        },
    )
    print(f"Generated {len(chapters)} Madhyandina adhyayas and {total} mantras")
