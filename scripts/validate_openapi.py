"""Validate each generated API response against the published OpenAPI contract."""

import argparse
import json
from pathlib import Path
import re

from openapi_schema_validator import OAS30Validator
from openapi_spec_validator import OpenAPIV30SpecValidator
import yaml


COLLECTIONS = (
    "bhagavad-gita", "rigveda", "yajurveda", "samaveda", "atharvaveda", "upanishads",
)
PATH_PARAMETER = re.compile(r"\{(\w+)\}")


def route_pattern(template):
    parts = re.split(r"(\{\w+\})", template)
    return re.compile("".join(
        f"(?P<{parameter[1]}>[^/]+)" if (parameter := PATH_PARAMETER.fullmatch(part))
        else re.escape(part)
        for part in parts
    ))


def validate_collection(directory):
    spec_file = directory / "openapi.yaml"
    spec = yaml.safe_load(spec_file.read_text(encoding="utf-8"))
    OpenAPIV30SpecValidator(spec).validate()
    expected_server = f"https://vedicscriptures.github.io/{directory.name}"
    if [server["url"] for server in spec["servers"]] != [expected_server]:
        raise ValueError(f"{spec_file}: expected server {expected_server}")

    validator = OAS30Validator(spec)
    routes = {}
    for template, path_item in spec["paths"].items():
        operation = path_item["get"]
        schema = operation["responses"]["200"]["content"]["application/json"]["schema"]
        parameters = {
            parameter["name"]: parameter["schema"]
            for parameter in path_item.get("parameters", []) + operation.get("parameters", [])
            if parameter["in"] == "path"
        }
        routes[template] = (route_pattern(template), parameters, validator.evolve(schema=schema))

    counts = dict.fromkeys(routes, 0)
    for response_file in sorted(directory.rglob("index.json")):
        relative = response_file.parent.relative_to(directory)
        path = "/" if relative == Path(".") else f"/{relative.as_posix()}/"
        matches = [(template, match) for template, (pattern, _, _) in routes.items()
                   if (match := pattern.fullmatch(path))]
        if len(matches) != 1:
            raise ValueError(f"{response_file}: expected one OpenAPI route, found {len(matches)}")
        template, match = matches[0]
        _, parameters, response_validator = routes[template]
        for name, value in match.groupdict().items():
            parameter_schema = parameters[name]
            if parameter_schema["type"] == "integer":
                if not value.isdecimal():
                    raise ValueError(f"{response_file}: {name} is not an integer")
                value = int(value)
            error = next(validator.evolve(schema=parameter_schema).iter_errors(value), None)
            if error:
                raise ValueError(f"{response_file}: {name}: {error.message}")

        payload = json.loads(response_file.read_bytes())
        error = next(response_validator.iter_errors(payload), None)
        if error:
            raise ValueError(f"{response_file}: GET {template} {error.json_path}: {error.message}")
        counts[template] += 1

    missing = [template for template, count in counts.items() if not count]
    if missing:
        raise ValueError(f"{spec_file}: no generated responses for {', '.join(missing)}")
    print(f"{directory.name}: {len(counts)} routes, {sum(counts.values()):,} responses")
    return len(counts), sum(counts.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path, help="Output directory from build_site.py")
    args = parser.parse_args()
    results = [validate_collection(args.dist / slug) for slug in COLLECTIONS]
    print(f"Validated {sum(count for count, _ in results)} OpenAPI routes and "
          f"{sum(count for _, count in results):,} generated JSON responses.")


if __name__ == "__main__":
    main()
