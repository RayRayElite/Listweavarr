# SPDX-License-Identifier: AGPL-3.0-only
"""Household copies must never mix credentials, ownership or watched state."""
import copy
import json
import tempfile
import threading
import urllib.request
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
import household_playlists as sharing
import app
import owner_access
import profile_workspace


class PlexFixture:
    def __init__(self):
        self.playlists = {}
        self.calls = []
        self.allowed = {str(n) for n in range(1, 1000)}
        self.next_id = 100
        self.next_item = 1000
        self.fail_create = False
        self.incomplete = False

    def nodes(self, playlist):
        return [
            dict(ratingKey=key, playlistItemID=item) for item, key in playlist["items"]
        ]

    def remote(self, url, path, token, method="GET", **kwargs):
        self.calls.append((token, method, path))
        if token != "member-token":
            raise AssertionError("Recipient writes/reads must use only its token")
        parsed = urllib.parse.urlsplit(path)
        query = urllib.parse.parse_qs(parsed.query)
        parts = parsed.path.strip("/").split("/")
        result = ET.Element("MediaContainer")
        if path == "/":
            result.set("machineIdentifier", "machine")
            return result
        if parsed.path.startswith("/library/metadata/"):
            for key in parts[-1].split(","):
                if key in self.allowed:
                    ET.SubElement(result, "Video", ratingKey=key)
            return result
        if parts == ["playlists"] and method == "POST":
            if self.fail_create:
                raise ValueError("Unconfirmed create")
            key = str(self.next_id)
            self.next_id += 1
            self.playlists[key] = {"title": query["title"][0], "items": []}
            self.add(key, query["uri"][0].split("/")[-1].split(","))
            ET.SubElement(result, "Playlist", ratingKey=key)
            return result
        if parts == ["playlists"]:
            for key, row in self.playlists.items():
                ET.SubElement(result, "Playlist", ratingKey=key, title=row["title"])
            return result
        key = parts[1]
        row = self.playlists[key]
        if len(parts) == 2:
            if method == "PUT":
                row["title"] = query["title"][0]
            ET.SubElement(result, "Playlist", ratingKey=key, title=row["title"])
            return result
        if len(parts) == 3:
            if method == "PUT":
                self.add(key, query["uri"][0].split("/")[-1].split(","))
            start = int(query.get("X-Plex-Container-Start", ["0"])[0])
            size = int(query.get("X-Plex-Container-Size", ["500"])[0])
            result.set("totalSize", str(len(row["items"])))
            if not self.incomplete:
                for item in self.nodes(row)[start : start + size]:
                    ET.SubElement(result, "Video", **item)
            return result
        item_id = parts[3]
        item = next(item for item in row["items"] if item[0] == item_id)
        row["items"].remove(item)
        if method == "DELETE":
            return result
        after = query.get("after", [None])[0]
        index = next(
            (i + 1 for i, other in enumerate(row["items"]) if other[0] == after), 0
        )
        row["items"].insert(index, item)
        return result

    def add(self, key, items):
        for item in items:
            self.playlists[key]["items"].append((str(self.next_item), item))
            self.next_item += 1


class HouseholdPlaylistTests(unittest.TestCase):
    def setUp(self):
        self.plex = PlexFixture()
        self.cfg = {"url": "http://member-plex", "key": "member-token"}
        self.ledger = {}
        self.saved = []
        self.source = {
            "key": "5",
            "title": "MCU",
            "keys": ["1", "2", "3"],
            "smart": False,
        }

    def run_sync(self, sources=None):
        return sharing.sync(
            "machine",
            sources or [self.source],
            self.cfg,
            self.plex.remote,
            self.ledger,
            lambda: self.saved.append(copy.deepcopy(self.ledger)),
        )

    def test_copy_respects_restrictions_and_is_idempotent(self):
        self.plex.allowed = {"1", "3"}
        result = self.run_sync()
        self.assertEqual(result["updated"], 1)
        self.assertEqual(result["restricted_items"], 1)
        record = self.ledger["machine:5"]
        self.assertEqual(record["keys"], ["1", "3"])
        self.assertEqual(self.run_sync()["unchanged"], 1)
        self.assertEqual(len(self.plex.playlists), 1)
        self.assertTrue(
            all(
                "timeline" not in call[2] and "scrobble" not in call[2]
                for call in self.plex.calls
            )
        )

    def test_update_keeps_playlist_id_and_occurrence_order(self):
        self.run_sync()
        key = self.ledger["machine:5"]["key"]
        self.source.update(title="MCU Extended", keys=["3", "4", "1", "1"])
        self.assertEqual(self.run_sync()["updated"], 1)
        self.assertEqual(self.ledger["machine:5"]["key"], key)
        self.assertEqual(
            [item[1] for item in self.plex.playlists[key]["items"]], self.source["keys"]
        )
        self.assertEqual(self.plex.playlists[key]["title"], "MCU Extended")
        self.assertFalse(
            any(
                method == "DELETE" and path == "/playlists/" + key
                for _, method, path in self.plex.calls
            )
        )

    def test_replaced_listweavarr_source_keeps_household_copy_id(self):
        self.source["origin"] = "list:curated"
        self.run_sync()
        key = self.ledger["machine:list:curated"]["key"]
        self.source.update(key="55", keys=["3", "2", "1"])
        self.run_sync()
        self.assertEqual(self.ledger["machine:list:curated"]["key"], key)
        self.assertEqual(len(self.plex.playlists), 1)

    def test_large_copy_and_pagination(self):
        self.source["keys"] = [str(n) for n in range(1, 650)]
        self.assertEqual(self.run_sync()["updated"], 1)
        self.assertEqual(self.ledger["machine:5"]["keys"], self.source["keys"])
        self.assertEqual(self.run_sync()["unchanged"], 1)

    def test_personal_edits_are_preserved_and_other_sources_continue(self):
        self.run_sync()
        key = self.ledger["machine:5"]["key"]
        self.plex.playlists[key]["title"] = "Personal edit"
        other = dict(self.source, key="6", title="Other")
        result = self.run_sync([self.source, other])
        self.assertEqual(len(result["errors"]), 1)
        self.assertEqual(result["updated"], 1)
        self.assertEqual(self.plex.playlists[key]["title"], "Personal edit")

    def test_same_title_does_not_adopt_personal_playlist(self):
        self.plex.playlists["99"] = {"title": "MCU", "items": [("9", "9")]}
        self.run_sync()
        self.assertNotEqual(self.ledger["machine:5"]["key"], "99")
        self.assertEqual(self.plex.playlists["99"]["items"], [("9", "9")])

    def test_unconfirmed_create_is_not_retried_blindly(self):
        self.plex.fail_create = True
        self.assertEqual(len(self.run_sync()["errors"]), 1)
        self.assertTrue(self.ledger["machine:5"]["pending"])
        self.plex.fail_create = False
        self.assertEqual(len(self.run_sync()["errors"]), 1)
        self.assertEqual(len(self.plex.playlists), 0)

    def test_incomplete_snapshot_never_replaces_existing_copy(self):
        self.run_sync()
        old = copy.deepcopy(self.plex.playlists)
        self.plex.incomplete = True
        self.assertEqual(len(self.run_sync()["errors"]), 1)
        self.assertEqual(self.plex.playlists, old)

    def test_metadata_outage_does_not_shorten_existing_copy(self):
        self.run_sync()
        old = copy.deepcopy(self.plex.playlists)
        original = self.plex.remote

        def unavailable(url, path, token, **kwargs):
            if path.startswith("/library/metadata/"):
                raise ValueError("Server returned HTTP 500.")
            return original(url, path, token, **kwargs)

        self.plex.remote = unavailable
        self.assertEqual(len(self.run_sync()["errors"]), 1)
        self.assertEqual(self.plex.playlists, old)

    def test_no_access_creates_nothing(self):
        self.plex.allowed = set()
        self.assertEqual(self.run_sync()["unavailable"], 1)
        self.assertFalse(self.plex.playlists)

    def test_legacy_connection_identity_is_verified_without_replacing_credentials(self):
        root = {
            "settings": {
                "plex": {
                    "url": "http://plex",
                    "key": "existing-key",
                    "server_name": "Home",
                }
            },
            "plex_auth": {"token": "account"},
        }
        before = copy.deepcopy(root)
        with patch.object(
            app,
            "remote",
            return_value=ET.Element("MediaContainer", machineIdentifier="machine"),
        ), patch.object(
            app, "plex_servers", return_value=[{"clientIdentifier": "machine"}]
        ):
            self.assertEqual(app.connected_plex_server_id(root), "machine")
        self.assertEqual(root, before)

    def test_legacy_connection_does_not_adopt_another_accounts_server(self):
        root = {"settings": {"plex": {"url": "http://plex", "key": "existing-key"}}}
        with patch.object(
            app,
            "remote",
            return_value=ET.Element("MediaContainer", machineIdentifier="machine"),
        ), patch.object(
            app, "plex_servers", return_value=[{"clientIdentifier": "different"}]
        ):
            with self.assertRaisesRegex(ValueError, "not available"):
                app.connected_plex_server_id(root)
        root["settings"]["plex"]["server_id"] = "previous"
        with patch.object(
            app,
            "remote",
            return_value=ET.Element("MediaContainer", machineIdentifier="machine"),
        ):
            with self.assertRaisesRegex(ValueError, "different server"):
                app.connected_plex_server_id(root)

    def test_sharing_preference_migrates_legacy_connection_over_http(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            app, "DATA", Path(folder)
        ), patch.object(
            app, "OWNER", owner_access.OwnerAccess(Path(folder), plex_id="42")
        ):
            root = {
                "settings": {
                    "plex": {
                        "url": "http://plex",
                        "key": "existing-key",
                        "server_name": "Home",
                    }
                },
                "lists": [],
                "plex_auth": {"token": "master", "client_id": "client"},
            }
            app.save_state(root, backup=False)
            cookie = owner_access.cookie_header(app.OWNER.issue()).split(";", 1)[0]
            server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with patch.object(
                    app.PLEX_OWNER_LOGIN, "home", return_value={"profiles": []}
                ), patch.object(
                    app,
                    "remote",
                    return_value=ET.Element(
                        "MediaContainer", machineIdentifier="machine"
                    ),
                ), patch.object(
                    app, "plex_servers", return_value=[{"clientIdentifier": "machine"}]
                ), patch.object(
                    app, "queue_household_sync"
                ) as queue:
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{server.server_port}/api/household-playlists/settings",
                        data=b'{"enabled":true}',
                        headers={
                            "Host": "127.0.0.1:8765",
                            "Origin": "http://127.0.0.1:8765",
                            "Content-Type": "application/json",
                            "X-Listweavarr-Token": app.SESSION,
                            "Cookie": cookie,
                        },
                    )
                    with urllib.request.urlopen(request) as response:
                        self.assertTrue(json.load(response)["enabled"])
                    queue.assert_called_once()
                saved = app.read_state()
                self.assertEqual(saved["settings"]["plex"]["server_id"], "machine")
                self.assertEqual(saved["settings"]["plex"]["key"], "existing-key")
                self.assertEqual(
                    saved["household_playlist_sharing"]["server_id"], "machine"
                )
            finally:
                server.shutdown()
                server.server_close()

    def test_disabled_runner_has_no_network_or_mutations(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            app, "DATA", Path(folder)
        ), patch.object(app, "remote") as remote:
            (Path(folder) / "state.json").write_text(
                json.dumps({"settings": {}, "lists": []})
            )
            app.household_sync()
            remote.assert_not_called()
            self.assertFalse(app.HOUSEHOLD_SYNC_LOCK.locked())

    def test_runner_uses_verified_profiles_only_and_keeps_private_state(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            app, "DATA", Path(folder)
        ), patch.object(
            app, "OWNER", owner_access.OwnerAccess(Path(folder), plex_id="42")
        ):
            data = Path(folder)
            root = {
                "settings": {
                    "plex": {
                        "url": "http://owner",
                        "key": "owner-token",
                        "server_id": "machine",
                    }
                },
                "lists": [],
                "plex_auth": {"token": "master", "client_id": "client"},
                "household_playlist_sharing": {
                    "enabled": True,
                    "account_id": "42",
                    "server_id": "machine",
                },
            }
            app.save_state(root, backup=False)
            profile = {"role": "member", "account_id": "42", "user_id": "9"}
            with profile_workspace.use(profile):
                path = profile_workspace.directory(data) / "state.json"
            path.parent.mkdir(parents=True)
            private = {
                "lists": [{"id": "private", "items": []}],
                "taste_feedback": {"private": 1},
                "settings": {"plex": dict(self.cfg, server_id="machine")},
                "household_profile": {"account_id": "42", "user_id": "9"},
            }
            path.write_text(json.dumps(private))
            with patch.object(
                app.PLEX_OWNER_LOGIN,
                "home",
                return_value={
                    "profiles": [
                        {"id": "42", "name": "Owner"},
                        {"id": "9", "name": "Gregg"},
                        {"id": "10", "name": "Other"},
                    ]
                },
            ), patch.object(
                app.household_playlists,
                "snapshot",
                return_value=("machine", [self.source]),
            ), patch.object(
                app, "remote", side_effect=self.plex.remote
            ):
                app.household_sync()
            actual = json.loads(path.read_text())
            self.assertEqual(actual["lists"], private["lists"])
            self.assertEqual(actual["taste_feedback"], private["taste_feedback"])
            self.assertTrue(
                json.loads((path.parent / "household-playlists.json").read_text())
            )
            report = json.loads((data / "household-playlists.json").read_text())[
                "report"
            ]
            self.assertTrue(report["profiles"][1]["pending"])
            with profile_workspace.use(profile):
                status = app.household_status()
            self.assertEqual(status["report"]["user_id"], "9")
            self.assertNotIn("profiles", status["report"])
            with profile_workspace.use(profile):
                self.assertFalse(
                    profile_workspace.allowed("/api/household-playlists/settings")
                )
                self.assertFalse(
                    profile_workspace.allowed("/api/household-playlists/sync")
                )


if __name__ == "__main__":
    unittest.main()
