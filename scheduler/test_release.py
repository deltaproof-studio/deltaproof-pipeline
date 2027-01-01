import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import youtube_scheduler as y


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        paths = patch.multiple(
            y, DB_PATH=self.folder / "test.db", SECRETS_DIR=self.folder
        )
        paths.start()
        self.addCleanup(paths.stop)
        self.c = y.connect_db()
        self.addCleanup(self.c.close)
        self.m = json.loads(
            next((y.REPO_ROOT / "episodes").glob("002-*/storyboard.json")).read_text(
                encoding="utf8"
            )
        )
        self.slug = self.m["episode_slug"]
        names = [
            "master-16x9.mp4",
            "short-01.mp4",
            "short-02.mp4",
            "thumbnail.png",
            "captions.srt",
        ]
        self.m.update(
            channel="DeltaProof",
            revision="a" * 40,
            assets=[
                {"file": f, "key": f"prefix/{self.slug}/{f}", "sha256": str(i) * 64}
                for i, f in enumerate(names)
            ],
        )
        y.ingest(self.c, self.m, "prefix")
        y.plan(self.c, dt.datetime(2035, 3, 8, tzinfo=y.UTC))
        self.c.commit()

    def first(self):
        return self.c.execute("select * from releases where id=1").fetchone()

    def test_refresh_keeps_dates(self):
        before = self.first()["scheduled_utc"]
        self.c.execute("update releases set title='bad',description='YOUR_HANDLE'")
        y.ingest(self.c, self.m, "prefix")
        self.assertEqual(self.first()["scheduled_utc"], before)
        self.assertEqual(self.first()["title"], self.m["metadata"]["title"])
        self.assertEqual(
            3, self.c.execute("select count(*) from releases").fetchone()[0]
        )

    def test_dst(self):
        slots = [
            dt.datetime.fromisoformat(r[0])
            for r in self.c.execute("select scheduled_utc from releases")
        ]
        self.assertEqual(3, len(set(slots)))
        self.assertTrue(all(t.astimezone(y.ET).hour == 14 for t in slots))
        self.assertEqual({18, 19}, {t.hour for t in slots})

    def test_reject(self):
        with self.assertRaises(ValueError):
            y.validate("Test", "@YOUR_HANDLE")
        self.m["assets"][1]["sha256"] = self.m["assets"][2]["sha256"]
        with self.assertRaises(ValueError):
            y.ingest(self.c, self.m, "prefix")

    def test_overdue_parent_replans_children(self):
        first = dt.datetime.fromisoformat(self.first()["scheduled_utc"])
        y.plan(self.c, first + dt.timedelta(minutes=30))
        planned = [
            r[0]
            for r in self.c.execute(
                "select scheduled_utc from releases order by asset_file"
            )
        ]
        self.assertTrue(planned[0] > y.iso(first))
        self.assertEqual(planned, sorted(planned))

    def test_pending_consent_and_reset(self):
        from googleapiclient.errors import HttpError
        from httplib2 import Response

        pending = self.folder / "pending.json"
        token = self.folder / "token.json"
        retry = self.folder / "retry"
        pending.write_text("fake")
        with (
            patch.multiple(y, PENDING=pending, TOKEN_FILE=token, RETRY=retry),
            patch.object(y, "get_youtube_service"),
            patch.object(y, "verified_channel") as verify,
        ):
            verify.side_effect = HttpError(
                Response({"status": "403"}), b'{"error":"quotaExceeded"}'
            )
            self.assertFalse(y.verify_pending())
            self.assertTrue(pending.exists())
            self.assertFalse(token.exists())
            self.assertFalse(y.verify_pending())
            self.assertEqual(verify.call_count, 1)
            retry.write_text("2000-01-01T00:00:00Z")
            verify.side_effect = None
            verify.return_value = "one"
            self.assertTrue(y.verify_pending())
            self.assertEqual("one", (self.folder / "channel.id").read_text())
            self.assertTrue(token.exists())

    def test_channel(self):
        yt = MagicMock()
        result = yt.channels.return_value.list.return_value.execute
        result.return_value = {
            "items": [{"id": "one", "snippet": {"customUrl": "@Wrong"}}]
        }
        with self.assertRaises(RuntimeError):
            y.verified_channel(yt)
        result.return_value["items"][0]["snippet"]["customUrl"] = "@DeltaProof"
        self.assertEqual("one", y.verified_channel(yt))
        (self.folder / "channel.id").write_text("two")
        with self.assertRaises(RuntimeError):
            y.verified_channel(yt)

    def approve(self):
        r = self.first()
        digest = y.hashlib.sha256((r["revision"] + r["hashes"]).encode()).hexdigest()
        self.c.execute("update releases set approved=?", (digest,))
        self.c.commit()

    def test_changed_bytes_reset_approval(self):
        self.approve()
        self.assertTrue(y.approved(self.first()))
        self.m["assets"][0]["sha256"] = "f" * 64
        y.ingest(self.c, self.m, "prefix")
        self.assertFalse(y.approved(self.first()))

    @patch("googleapiclient.http.MediaFileUpload")
    @patch.object(y, "fetch")
    def test_retry_thumbnail_without_duplicate_video(self, fetch, media):
        self.approve()
        yt = MagicMock()
        videos = yt.videos.return_value
        videos.insert.return_value.execute.return_value = {"id": "video1"}
        yt.thumbnails.return_value.set.return_value.execute.side_effect = [
            RuntimeError("temporary"),
            {},
        ]
        yt.captions.return_value.list.return_value.execute.return_value = {"items": []}
        videos.update.return_value.execute.return_value = {
            "status": {"publishAt": self.first()["scheduled_utc"]}
        }
        with self.assertRaises(RuntimeError):
            y.upload_one(self.c, self.first(), yt, None, None)
        self.assertEqual("video1", self.first()["youtube_video_id"])
        self.assertEqual("finishing", self.first()["status"])
        y.upload_one(self.c, self.first(), yt, None, None)
        self.assertEqual("scheduled", self.first()["status"])
        self.assertEqual(1, videos.insert.call_count)
        videos.list.return_value.execute.return_value = {
            "items": [{"id": "video1", "status": {"privacyStatus": "public"}}]
        }
        y.reconcile(self.c, yt)
        self.assertEqual("published", self.first()["status"])


if __name__ == "__main__":
    unittest.main()
