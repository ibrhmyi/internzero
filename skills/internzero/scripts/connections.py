#!/usr/bin/env python3
"""Match a student-supplied Connections.csv against known company names, entirely offline."""
import argparse
import csv
import json
import unicodedata

if __package__:
    from . import build
else:
    import build


def name_key(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def read_connections(file):
    rows = csv.reader(file)
    for row in rows:
        columns = [name_key(cell) for cell in row]
        full_name = "name" in columns or "full name" in columns
        split_name = {"first name", "last name"} <= set(columns)
        url = next((name for name in ("url", "profile url") if name in columns), None)
        date = next((name for name in ("connected on", "connection date") if name in columns), None)
        if (full_name or split_name) and url and date:
            break
    else:
        raise ValueError("unrecognized Connections.csv headers")

    for cells in rows:
        entry = dict(zip(columns, (cell.strip() for cell in cells)))
        name = (entry.get("name") or entry.get("full name")
                or " ".join(filter(None, (entry.get("first name"), entry.get("last name")))))
        if name:
            yield {"name": name, "profile_url": entry.get(url, ""), "connected_on": entry.get(date, ""),
                   **{key: entry[key] for key in ("company", "position") if entry.get(key)}}


def match(file, candidates):
    names = {name_key(name) for name in candidates if name}
    return [entry for entry in read_connections(file) if name_key(entry["name"]) in names]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("names", nargs="*", help="additional sourced founder or team names (quote each full name)")
    args = parser.parse_args()
    try:
        company = next((c for c in build.load() if c.get("slug") == args.slug), None)
        if company is None:
            parser.error("no matching company record")
        names = [person.get("name") for person in company.get("contacts", [])] + args.names
        with build.workspace_path("Connections.csv").open(encoding="utf-8-sig", newline="") as file:
            matches = match(file, names)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(matches, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build.run(main)
