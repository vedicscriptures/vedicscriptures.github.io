"""Build the Yajurveda edition catalog and Madhyandina chapter and mantra routes."""

from build_api import numbered, read_record, write_index


def build_yajurveda(dataset, output):
    directory = dataset / "editions" / "madhyandina"
    edition = read_record(directory / "edition.json")
    if edition["id"] != directory.name or edition["chapter_count"] != 40:
        raise ValueError("Expected the 40 adhyayas of the Madhyandina edition")
    paths = sorted((directory / "chapters").glob("*.json"))
    if [path.stem for path in paths] != [f"{i:02d}" for i in range(1, 41)]:
        raise ValueError(f"Expected chapter files 01 through 40 in {directory}")

    chapters = []
    edition_dir = output / directory.name
    for chapter, path in enumerate(paths, 1):
        book = read_record(path)
        verses = book["mantras"]
        if type(book["number"]) is not int or book["number"] != chapter or len(verses) != book["mantra_count"]:
            raise ValueError(f"Incorrect chapter number or mantra count in {path}")
        source = book["source"]
        for field in ("title", "attribution", "revision_id", "url", "license", "license_url", "changes"):
            if not source.get(field):
                raise ValueError(f"Missing source field {field} in {path}")
        context = {
            "work": "yajurveda", "edition": edition["id"], "language": edition["language"],
            "script": edition["script"], "adhyaya": chapter, "source": source,
        }
        chapter_dir = edition_dir / str(chapter)
        for number, verse in numbered(verses, f"mantra in {path}"):
            if not isinstance(verse["text"], str) or not verse["text"].strip():
                raise ValueError(f"Empty mantra at {chapter}.{number}")
            write_index(chapter_dir / str(number), {**context, **verse})
        write_index(chapter_dir, {**context, "mantra_count": len(verses), "mantras": verses})
        chapters.append({"number": chapter, "mantra_count": len(verses), "source": source})

    total = sum(chapter["mantra_count"] for chapter in chapters)
    if total != edition["mantra_count"]:
        raise ValueError("Chapter counts disagree with the Madhyandina edition total")
    write_index(edition_dir, {**edition, "chapters": chapters})
    write_index(output, {"id": "yajurveda", "title": "Yajurveda", "name": "यजुर्वेदः", "editions": [edition]})
    print(f"Generated {len(chapters)} Madhyandina adhyayas and {total} mantras")
