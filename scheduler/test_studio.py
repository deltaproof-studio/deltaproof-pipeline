import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import studio
import youtube_scheduler as y
from cryptography.exceptions import InvalidTag


class StudioTest(unittest.TestCase):
    def test_eastern_and_collision(self):
        for m in (1, 7):
            when = dt.datetime(2027, m, 1, tzinfo=dt.UTC)
            first = studio.slot([], when)
            self.assertIn(first.weekday(), (1, 4))
            self.assertEqual(first.hour, 14)
            self.assertEqual(first.astimezone(dt.UTC).hour, 19 if m == 1 else 18)
            next_slot = studio.slot(
                [{"scheduled_utc": y.iso(first + dt.timedelta(days=1))}], when
            )
            self.assertGreater(next_slot, first + dt.timedelta(days=2))

    def test_no_tamper(self):
        key = os.urandom(32)
        payload = {"active": {"progress": {}}}
        sealed = studio.encrypt(payload, key)
        self.assertEqual(studio.decrypt(sealed, key), payload)
        with self.assertRaises(InvalidTag):
            studio.decrypt(sealed, os.urandom(32))

    def test_schedule(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            slug = "004-data-lab"
            ep = root / "episodes" / slug
            renders = ep / "renders"
            renders.mkdir(parents=True)
            from PIL import Image

            Image.new("RGB", (1280, 720)).save(renders / "thumbnail.png")
            for f in (
                "master-16x9.mp4",
                "short-01.mp4",
                "short-02.mp4",
                "captions.srt",
            ):
                (renders / f).write_text(f + " --> ")
            board = {
                "episode_slug": slug,
                "metadata": {
                    "title": "Example",
                    "description": "Demo",
                    "tags": ["one"],
                },
                "shorts": [
                    {"id": "short-0" + i, "title": "Short " + i, "description": "Test"}
                    for i in ("1", "2")
                ],
            }
            (ep / "storyboard.json").write_text(json.dumps(board))
            api = MagicMock()
            api.videos().insert().execute.side_effect = [
                {"id": str(i)} for i in range(3)
            ]
            api.videos().update.side_effect = lambda part, body: MagicMock(
                **{"execute.return_value": body}
            )
            queue = object.__new__(studio.Queue)
            queue.data = {
                "active": {
                    "board": board,
                    "progress": {},
                    "target": y.iso(studio.slot([], y.now())),
                },
                "history": [],
                "next": 0,
            }
            writes = []
            queue.save = lambda: writes.append(json.loads(json.dumps(queue.data)))
            with (
                patch("googleapiclient.http.MediaFileUpload", return_value=None),
                patch.object(studio, "ROOT", root / "episodes"),
                patch.multiple(
                    y,
                    REPO_ROOT=root,
                    DOWNLOADS_DIR=root / "downloads",
                    DB_PATH=root / "test.db",
                    inspect_media=MagicMock(),
                ),
            ):
                queue.publish(api)
            self.assertEqual(len(queue.data["history"]), 3)
            self.assertEqual(queue.data["next"], 1)
            self.assertEqual(
                writes[0]["active"]["progress"]["master-16x9.mp4"]["status"],
                "uploading",
            )
            self.assertEqual(
                writes[1]["active"]["progress"]["master-16x9.mp4"]["youtube_video_id"],
                "0",
            )
            self.assertIsNone(queue.data["active"])

    def test_checked_figures(self):
        import editor

        facts = {"rows": [[2015, 34.07, 31.79], [2016, 31.33, 32.81]]}
        self.assertEqual(editor.values(facts)["gap:2015"], "2.28")
        self.assertEqual(editor.values(facts)["gap:2016"], "1.48")
        draft = {
            "cover": "test",
            "title": "test",
            "summary": "test",
            "shorts": [],
            "scenes": [
                {"heading": "test", "narration": "In 2015 a gap of {gap:2015} points."}
            ],
        }
        editor.materialize(draft, facts)
        self.assertIn("2.28", draft["scenes"][0]["narration"])
        draft["scenes"][0]["narration"] = (
            "A gap of {gap:2016} driven by economic factors."
        )
        with self.assertRaises(ValueError):
            editor.materialize(draft, facts)
