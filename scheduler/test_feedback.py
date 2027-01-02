import unittest
from unittest.mock import Mock

from feedback import aggregate, experiment, pages, seconds


class FeedbackTests(unittest.TestCase):
    def test_reach(self):
        rows = [
            {
                "video_id": "a",
                "video_thumbnail_impressions": n,
                "video_thumbnail_impressions_ctr": ctr,
            }
            for n, ctr in [(100, 0.04), (300, 0.08)]
        ]
        self.assertEqual(aggregate(rows)["a"], [400, 28])
        self.assertEqual(aggregate([]), {})

    def test_sample_and_format(self):
        peers = [
            {"id": str(i), "kind": "long", "impressions": 600, "ctr_api": 0.05}
            for i in range(3)
        ]
        current = {"id": "a", "kind": "long", "impressions": 8, "ctr_api": 0}
        self.assertIn("collect", experiment(current, peers))
        current["impressions"] = 800
        self.assertIn("thumbnail", experiment(current, peers))
        current["kind"] = "short"
        self.assertIn("collect", experiment(current, peers))

    def test_retention(self):
        self.assertEqual(seconds("PT7M22S"), 442)
        peers = [
            {"id": str(i), "kind": "long", "views": 200, "opening_ratio": 0.8}
            for i in range(3)
        ]
        current = {"id": "a", "kind": "long", "views": 120, "opening_ratio": 0.4}
        self.assertIn("opening", experiment(current, peers))

    def test_pages(self):
        s = Mock()
        s.get.return_value.json.side_effect = [
            {"reports": [1], "nextPageToken": "next"},
            {"reports": [2]},
        ]
        self.assertEqual(list(pages(s, "url", "reports")), [1, 2])

    def test_equal_age(self):
        import json
        import tempfile
        from pathlib import Path

        from feedback import review

        with tempfile.TemporaryDirectory() as d:
            history = Path(d)
            old = {
                "id": "old",
                "kind": "long",
                "public_day": "2027-01-01",
                "views": 500,
            }
            new = {
                "id": "new",
                "kind": "long",
                "public_day": "2027-01-08",
                "views": 110,
            }
            (history / "2027-01-03.json").write_text(
                json.dumps({"videos": [dict(old, views=101)]})
            )
            report = {"end": "2027-01-10", "videos": [new, old]}
            review(report, history)
            self.assertEqual(
                report["comparisons"]["long"]["views"]["prior_median"], 101
            )
