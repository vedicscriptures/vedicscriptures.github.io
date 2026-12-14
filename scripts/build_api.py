"""Build the static API from a checkout of vedicscriptures/bhagavad-gita."""

import argparse
import json
from shutil import copyfile
from pathlib import Path


from dataset_tree import numbered_indexes, read_record


def api_payload(data):
    """Remove metadata that belongs to the dataset checkout."""
    if isinstance(data, dict):
        return {
            key: api_payload(value)
            for key, value in data.items()
            if key not in ("source", "sources", "revision_id", "reference")
        }
    if isinstance(data, list):
        return [api_payload(item) for item in data]
    return data


def write_index(directory, data):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "index.json").open("w", encoding="utf-8") as output:
        json.dump(api_payload(data), output, ensure_ascii=False, indent=4)
        output.write("\n")


def write_gita_index(directory, data, legacy_directory):
    write_index(directory, data)
    legacy_directory.mkdir(parents=True, exist_ok=True)
    copyfile(directory / "index.json", legacy_directory / "index.json")


def numbered(records, label, start=1):
    if not isinstance(records, list) or not records:
        raise ValueError(f"Expected a nonempty list of {label}")
    for number, record in enumerate(records, start=start):
        if type(record["number"]) is not int or record["number"] != number:
            raise ValueError(f"Expected {label} number {number}")
        yield number, record


def build_api(source, output):
    data = source / "data"
    split = data.is_dir()
    chapter_paths = (
        numbered_indexes(data) if split else (source / "chapter").glob("*.json")
    )
    chapters = {}
    for path in chapter_paths:
        chapter = read_record(path)
        number = chapter["chapter_number"]
        expected = (
            data / str(number) / "index.json"
            if split
            else source / "chapter" / f"bhagavadgita_chapter_{number}.json"
        )
        if type(number) is not int or path != expected:
            raise ValueError(f"Invalid chapter number in {path}")
        chapters[number] = chapter

    if set(chapters) != set(range(1, 19)):
        raise ValueError("Expected chapters 1 through 18")

    verses = {number: {} for number in chapters}
    verse_paths = (
        (path for number in chapters for path in numbered_indexes(data / str(number)))
        if split
        else (source / "slok").glob("*.json")
    )
    for path in verse_paths:
        slok = read_record(path)
        number, verse = slok["chapter"], slok["verse"]
        if type(number) is not int or number not in chapters or type(verse) is not int:
            raise ValueError(f"Invalid chapter or verse number in {path}")
        expected = (
            data / str(number) / str(verse) / "index.json"
            if split
            else source / "slok" / f"bhagavadgita_chapter_{number}_slok_{verse}.json"
        )
        if path != expected:
            raise ValueError(f"Filename does not match the verse in {path}")
        verses[number][verse] = slok

    for number, chapter in chapters.items():
        # Each chapter has a closing colophon at verses_count + 1.
        count = chapter["verses_count"]
        if type(count) is not int or count < 1:
            raise ValueError(f"Invalid verses_count for chapter {number}")
        if verses[number].keys() != set(range(1, count + 2)):
            raise ValueError(
                f"Chapter {number} must contain verses 1 through {count + 1}"
            )

    ordered_chapters = [chapters[n] for n in sorted(chapters)]
    gita_root = output / "bhagavad-gita"
    write_gita_index(gita_root, ordered_chapters, output / "chapters")
    counts = [chapter["verses_count"] for chapter in ordered_chapters]
    template = (
        Path(__file__).with_name("slok_redirect.html").read_text(encoding="utf-8")
    )
    redirect = template.replace("{{ verse_counts }}", json.dumps(counts))
    slok_root = output / "slok"
    for number, chapter in chapters.items():
        chapter_dir = gita_root / str(number)
        legacy_slok_dir = slok_root / str(number)
        write_gita_index(chapter_dir, chapter, output / "chapter" / str(number))
        for verse, slok in verses[number].items():
            write_gita_index(
                chapter_dir / str(verse), slok, legacy_slok_dir / str(verse)
            )
        (legacy_slok_dir / "index.html").write_text(redirect, encoding="utf-8")
    (slok_root / "index.html").write_text(redirect, encoding="utf-8")

    print(
        f"Generated {len(chapters)} chapters and {sum(map(len, verses.values()))} slok records"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to the bhagavad-gita checkout")
    parser.add_argument(
        "output", type=Path, help="Directory for the generated API routes"
    )
    args = parser.parse_args()
    build_api(args.source, args.output)
