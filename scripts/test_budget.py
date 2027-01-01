import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import budget
from prepare_remotion_props import boundaries


class BudgetTest(unittest.TestCase):
    def test_default_cache_only(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(budget, "storage") as store,
        ):
            with self.assertRaises(RuntimeError):
                budget.reserve("digest")
            store.assert_not_called()

    def test_reservations_do_not_overwrite(self):
        s = MagicMock()
        s.get_paginator.return_value.paginate.return_value = [{}]
        claimed = set()

        def claim(**kwargs):
            self.assertEqual("*", kwargs["IfNoneMatch"])
            if kwargs["Key"] in claimed:
                raise RuntimeError("Used")
            claimed.add(kwargs["Key"])

        s.put_object.side_effect = claim
        with (
            patch.dict(os.environ, {"ALLOW_FREE_TTS": "true"}),
            patch.object(budget, "storage", return_value=(s, "bucket")),
        ):
            budget.reserve("a")
            with self.assertRaises(RuntimeError):
                budget.reserve("b")
            self.assertEqual(len(claimed), 2)

    def test_style_changes_hash(self):
        part = SimpleNamespace(
            text="same", speech_metadata=SimpleNamespace(style="natural")
        )
        first = budget.fingerprint([part], "m", "v", "1")
        part.speech_metadata.style = "warm"
        self.assertNotEqual(first, budget.fingerprint([part], "m", "v", "1"))

    def test_capacity(self):
        s = MagicMock()
        s.get_paginator.return_value.paginate.return_value = [
            {"Contents": [{"Size": 6999999999}]}
        ]
        with self.assertRaises(RuntimeError):
            budget.capacity(s, "bucket", 2)

    def test_alignment(self):
        scenes = [{"narration": "Here we go."}, {"narration": "Now count ten."}]
        words = [
            {"word": w, "start": i, "end": i + 0.8}
            for i, w in enumerate(["Here", "we", "go", "Now", "count", "ten"])
        ]
        self.assertEqual(boundaries(scenes, words, 6), [0, 2.9, 6])


if __name__ == "__main__":
    unittest.main()
