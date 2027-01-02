import unittest
from unittest.mock import Mock, patch

import requests
import routing


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.queue = Mock(data={})
        self.call = Mock()
        self.router = routing.Router(self.queue, self.call)

    def test_failure_is_counted_before_network_and_quarantined(self):
        def unavailable(*args):
            self.queue.save.assert_called_once()
            raise requests.Timeout

        self.call.side_effect = unavailable
        for _ in range(2):
            self.assertIsNone(self.router.request(routing.HELIUM, "public", "script"))
        self.call.assert_called_once()
        self.assertEqual(self.queue.data["usage"]["counts"][routing.HELIUM], 1)

    def test_no_self_review(self):
        self.call.return_value = {"pass": True}
        self.assertTrue(self.router.check(routing.HELIUM, "public")["pass"])
        self.assertNotEqual(self.call.call_args.args[-1], routing.HELIUM)
        self.router.offline.update(routing.REVIEWERS)
        self.assertIsNone(self.router.check(routing.HELIUM, "public"))

    @patch("routing.time.sleep")
    def test_budgets(self, sleep):
        self.assertFalse(self.router.reserve("unlisted"))
        self.assertFalse(self.router.reserve("gemini-4-neon"))
        for i in range(4):
            self.assertTrue(self.router.reserve(routing.HELIUM))
        sleep.assert_called()
        self.assertFalse(self.router.reserve(routing.HELIUM))
        self.queue.data["usage"]["counts"][routing.FAST] = 14
        self.assertFalse(self.router.reserve(routing.LITE))

    def test_fail_closed(self):
        self.call.return_value = {"pass": "yes"}
        self.assertIsNone(self.router.check(routing.FAST, "test"))
        self.assertIsNone(self.router.request(routing.HELIUM, "x" * 45000, "script"))

    def test_exact_units(self):
        import editor

        data = {"rows": [[2005, 12, 8]], "sources": [{"label": "Lines per 100 people"}]}
        sample = {
            "title": "Connections",
            "summary": "Compare subscriptions.",
            "cover": "Phones",
            "shorts": [],
            "scenes": [
                {
                    "heading": "The gap",
                    "narration": "In 2005, {gap:2005} per one hundred people.",
                }
            ],
        }
        editor.materialize(sample, data)
        self.assertEqual(sample["scenes"][0]["narration"], "In 2005, 4 per 100 people.")
        sample["scenes"][0]["narration"] = "{gap:2005} per 1000 people."
        with self.assertRaises(ValueError):
            editor.materialize(sample, data)

    def test_contradictory_trends(self):
        import editor

        facts = {"rows": [[1987, 51.19, 0.51], [1997, 63.58, 20.23]]}
        pair = [
            {"year": 1987},
            {
                "year": 1997,
                "narration": "Look at the widening space between these technologies.",
            },
        ]
        with self.assertRaises(ValueError):
            editor.check_direction(pair, facts)
        pair[1]["narration"] = "The gap narrowed."
        editor.check_direction(pair, facts)

    def test_us_trends_matching_and_fallback(self):
        import trends

        rss = """<rss><channel>
        <item><title>Boeing flight delays surge</title></item>
        <item><title>New airline travel rules</title></item>
        </channel></rss>"""
        titles = trends.parse_trends_rss(rss)
        self.assertEqual(len(titles), 2)
        idx, matched = trends.pick_pair(1, 12, used_pairs=[0], trends=titles)
        self.assertEqual(idx, 7)
        self.assertIn("Boeing", matched)
        # Already-used trending pair falls back to default_number.
        idx2, matched2 = trends.pick_pair(1, 12, used_pairs=[0, 7], trends=titles)
        self.assertEqual(idx2, 1)
        self.assertIsNone(matched2)
