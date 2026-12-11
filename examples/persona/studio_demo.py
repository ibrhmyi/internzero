"""Generate the fictional studio: python3 -m examples.persona.studio_demo > examples/persona/studio.html."""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from examples.persona.demo import HERE, company_record
from skills.internzero.scripts import build, render_studio


def prepare():
    records = []
    today = dt.date.today()
    build.workspace_write("profile.md", (HERE / "profile.md").read_text(encoding="utf-8"))
    for item in json.loads((HERE / "companies.json").read_text(encoding="utf-8")):
        record = company_record(item)
        record["_path"] = build.workspace_path(f"companies/{item['slug']}.json")
        record["email"]["founder_review"] = build.review_record(record["email"], "yes")
        records.append(record)
    for record in records:
        if not build.apply_action(record, "READY", companies=records):
            raise ValueError("Fictional draft did not pass the note gate")
    due, waiting = records[-2:]
    due["followups"] = ["One idea is to include the original filenames in the cold-run report so the casing difference is visible."]
    for record, days_ago in ((due, 4), (waiting, 1)):
        if not build.apply_action(record, "SENT", companies=records, sent_date=today - dt.timedelta(days=days_ago)):
            raise ValueError("Could not record the simulated outcome")
    return records


def main():
    with tempfile.TemporaryDirectory(prefix="internzero-studio-demo-") as home:
        with patch.object(build, "ROOT", Path(home) / ".internzero"):
            html = render_studio.render(prepare(), demo=True)
    print(html, end="")


if __name__ == "__main__":
    main()
