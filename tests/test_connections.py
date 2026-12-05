import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from skills.internzero.scripts import build, connections


class ConnectionsTest(unittest.TestCase):
    def test_old_export_matches_full_name_and_discards_email(self):
        old = io.StringIO(
            "Notes:\nThis file contains your connections.\n\n"
            "First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"
            'Riley,Áster,https://example.org/in/riley,riley@example.org,"Orbit, Inc.",CTO,1 Jan 2025\n'
            "River,Áster,https://example.org/in/river,,Orbit,Engineer,1 Jan 2025\n"
        )
        self.assertEqual(connections.match(old, ["RILEY  A\u0301STER"]), [{
            "name": "Riley Áster", "profile_url": "https://example.org/in/riley",
            "company": "Orbit, Inc.", "position": "CTO", "connected_on": "1 Jan 2025",
        }])

    def test_short_export_matches_saved_founder_and_supplied_team_name_offline(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp) / ".internzero"):
            path = build.workspace_path("companies/orbit.json")
            path.parent.mkdir(parents=True)
            build.save({"_path": path, "slug": "orbit", "contacts": [{"name": "Riley Test"}]})
            build.workspace_path("Connections.csv").write_text(
                "\ufeffConnection Date,Name,Profile URL\n"
                "1 Jan 2027,Riley Test,https://example.org/in/riley\n"
                "3 Jan 2027,Casey Test,https://example.org/in/casey\n"
                "4 Jan 2027,Quinn Test,https://example.org/in/quinn\n", encoding="utf-8",
            )
            with (patch("sys.argv", ["connections.py", "orbit", "Casey Test"]),
                  patch("socket.getaddrinfo", side_effect=AssertionError("network access")),
                  redirect_stdout(io.StringIO()) as out):
                connections.main()
            result = json.loads(out.getvalue())
            self.assertEqual([row["name"] for row in result], ["Riley Test", "Casey Test"])
            self.assertEqual(set(result[0]), {"name", "profile_url", "connected_on"})

    def test_unknown_headers_are_not_silently_treated_as_no_match(self):
        with self.assertRaisesRegex(ValueError, "unrecognized Connections.csv headers"):
            connections.match(io.StringIO("Name,Company\nRiley Test,Orbit\n"), ["Riley Test"])
