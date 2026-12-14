"""Read and write the canonical passage folders shared by the scripture datasets."""

import json


def read_record(path):
    try:
        return json.loads(path.read_bytes())
    except json.JSONDecodeError as error:
        raise ValueError(f"{path}: {error}") from error


def numbered_indexes(directory, start=1):
    """Return the index files in a contiguous sequence of numbered folders."""
    folders = [path for path in directory.iterdir() if path.is_dir()]
    if not folders or any(
        not path.name.isascii() or not path.name.isdecimal() for path in folders
    ):
        raise ValueError(f"Expected numbered folders in {directory}")
    indexes = []
    for number, folder in enumerate(
        sorted(folders, key=lambda path: int(path.name)), start
    ):
        index = folder / "index.json"
        if folder.name != str(number) or not index.is_file():
            raise ValueError(f"Expected {directory / str(number) / 'index.json'}")
        indexes.append(index)
    return indexes


def read_tree(index, fields):
    """Join the child folders into the aggregate record expected by the API builder."""
    record = read_record(index)
    if fields:
        field, *remaining = fields
        if field in record:
            raise ValueError(f"{index}: {field} belongs in the child folders")
        record[field] = [
            read_tree(child, remaining) for child in numbered_indexes(index.parent)
        ]
    return record
