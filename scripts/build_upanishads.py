"""Build work and mantra URLs from the Upanishads data repository."""

import re

from build_api import numbered, read_record, write_index
from dataset_tree import read_tree


def validate_sections(sections, unit, mantras, path, local_field=None):
    offset = 0
    local_field = local_field or f"number_in_{unit}"
    for number, section in numbered(sections, unit):
        count = section["mantra_count"]
        if type(count) is not int or count < 1 or offset + count > len(mantras):
            raise ValueError(f"Invalid size for {unit} {number} in {path}")
        for local, mantra in enumerate(mantras[offset : offset + count], start=1):
            if (mantra[unit], mantra[local_field]) != (number, local):
                raise ValueError(f"Expected {unit} {number}, mantra {local} in {path}")
        offset += count
    if offset != len(mantras):
        raise ValueError(f"Sections do not cover every mantra in {path}")


def validate_nested_sections(chapters, chapter_unit, section_unit, mantras, path):
    offset = 0
    for chapter, parent in numbered(chapters, chapter_unit):
        for number, section in numbered(parent[section_unit + "s"], section_unit):
            count = section["mantra_count"]
            if type(count) is not int or count < 1 or offset + count > len(mantras):
                raise ValueError(
                    f"Invalid size for {section_unit} {chapter}.{number} in {path}"
                )
            for local, mantra in enumerate(mantras[offset : offset + count], 1):
                if (
                    mantra[chapter_unit],
                    mantra[section_unit],
                    mantra[f"number_in_{section_unit}"],
                ) != (chapter, number, local):
                    raise ValueError(
                        f"Expected mantra {chapter}.{number}.{local} in {path}"
                    )
            offset += count
    if offset != len(mantras):
        raise ValueError(f"Sections do not cover every mantra in {path}")


def validate_adhyayas(chapters, mantras, path):
    if any("vallis" in chapter for chapter in chapters):
        validate_nested_sections(chapters, "adhyaya", "valli", mantras, path)
        return
    validate_sections(chapters, "adhyaya", mantras, path)
    start = 0
    for chapter in chapters:
        end = start + chapter["mantra_count"]
        rows = mantras[start:end]
        if "brahmanas" in chapter:
            validate_sections(chapter["brahmanas"], "brahmana", rows, path)
        if "khandas" in chapter:
            validate_sections(chapter["khandas"], "khanda", rows, path)
        elif any("khanda" in row or "number_in_khanda" in row for row in rows):
            raise ValueError(
                f"Unexpected khanda in adhyaya {chapter['number']} in {path}"
            )
        start = end


def build_upanishads(dataset, output):
    split = (dataset / "data").is_dir()
    directory = dataset / ("data" if split else "texts")
    files = sorted(directory.glob("*/index.json" if split else "*.json"))
    if not files:
        raise ValueError(f"No Upanishad records found in {directory}")
    by_id = {path.parent.name if split else path.stem: path for path in files}
    order_path = dataset / "catalog.json"
    if order_path.exists():
        order = read_record(order_path)
        if (
            not isinstance(order, list)
            or len(order) != len(files)
            or set(order) != by_id.keys()
        ):
            raise ValueError(f"Expected each work exactly once in {order_path}")
    else:
        order = list(by_id)

    catalog = []
    for slug in order:
        path = by_id[slug]
        work = read_tree(path, ("mantras",)) if split else read_record(path)
        if slug != work["id"] or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"Invalid work identifier in {path}")
        mantras = work.pop("mantras")
        if not mantras or len(mantras) != work["mantra_count"]:
            raise ValueError(f"Incorrect mantra count in {path}")
        if "khandas" in work:
            validate_sections(work["khandas"], "khanda", mantras, path)
        if "prashnas" in work:
            validate_sections(work["prashnas"], "prashna", mantras, path)
        if "vallis" in work:
            validate_sections(
                work["vallis"], "valli", mantras, path, local_field="anuvaka"
            )
        if "adhyayas" in work:
            validate_adhyayas(work["adhyayas"], mantras, path)
        if "mundakas" in work:
            validate_nested_sections(
                work["mundakas"], "mundaka", "khanda", mantras, path
            )
        for number, mantra in enumerate(mantras, start=1):
            if (
                type(mantra["number"]) is not int
                or mantra["number"] != number
                or not mantra["text"].strip()
            ):
                raise ValueError(f"Expected mantra {number} in {path}")
            record = {"work": slug, "language": work["language"], **mantra}
            write_index(output / slug / str(number), record)
        write_index(output / slug, work)
        catalog.append(
            {
                key: work[key]
                for key in ("id", "title", "name", "language", "mantra_count")
            }
        )

    write_index(output, catalog)
    print(
        f"Generated {len(catalog)} Upanishad work(s) and {sum(w['mantra_count'] for w in catalog)} records"
    )
