import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import cloud_feedback as cloud
import feedback
from cryptography.exceptions import InvalidTag


class CloudTests(unittest.TestCase):
    def test_encrypted_restore(self):
        key = os.urandom(32)
        day = "2027-01-02"
        state = {"history/" + day + ".json": {"end": day, "videos": []}}
        blob = cloud.seal(state, key)
        self.assertNotIn(day.encode(), blob)
        self.assertNotEqual(blob, cloud.seal(state, key))
        with self.assertRaises(InvalidTag):
            cloud.unseal(blob, os.urandom(32))
        with self.assertRaises(InvalidTag):
            cloud.unseal(blob[:-1] + bytes([blob[-1] ^ 1]), key)
        store = MagicMock()
        store.get_object.return_value = {"ETag": "tag", "Body": io.BytesIO(blob)}
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(feedback, "ROOT", Path(temp)),
        ):
            self.assertEqual(cloud.restore(store, "bucket", key), "tag")
            self.assertTrue((Path(temp) / "latest.json").exists())

    def test_uploads_exclude_private(self):
        session = MagicMock()
        session.get.return_value.json.side_effect = [
            {
                "items": [
                    {"contentDetails": {"relatedPlaylists": {"uploads": "channel"}}}
                ]
            },
            {
                "items": [
                    {"status": {"privacyStatus": s}, "contentDetails": {"videoId": s}}
                    for s in ("public", "private", "unlisted")
                ]
            },
        ]
        self.assertEqual(feedback.uploads(session), [("public", None)])

    def test_shape(self):
        item = {
            "contentDetails": {"duration": "PT1M"},
            "fileDetails": {
                "videoStreams": [{"widthPixels": 1080, "heightPixels": 1920}]
            },
        }
        self.assertEqual(feedback.format_for(item), "short")
        item["contentDetails"]["duration"] = "PT4M"
        self.assertEqual(feedback.format_for(item), "long")
