"""Offline regression tests for the audio API. Run with python -m unittest."""
import unittest
from unittest.mock import patch

from edge_tts.exceptions import NoAudioReceived

from app import app


class AudioTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.payload = {
            "text": "顾客：您好！我要买礼物。\n售货员：您要什么礼物？",
            "voice_map": {"顾客": "zh-CN-XiaoxiaoNeural", "售货员": "zh-CN-YunxiNeural"},
            "rate": "+40%",
        }

    def test_mp3_and_timing(self):
        timing = [{"line": 0, "start": 0.0}, {"line": 1, "start": 2.0}]
        with patch("app.generate_audio", return_value=(b"mp3", timing)) as generate:
            response = self.client.post("/generate", json=self.payload)
        generate.assert_called_once_with(
            [("顾客", "您好！我要买礼物。"), ("售货员", "您要什么礼物？")],
            self.payload["voice_map"], rate="+40%",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["timing"], timing)
        with self.client.get("/audio/" + response.json["id"]) as audio:
            self.assertEqual(audio.mimetype, "audio/mpeg")
            self.assertEqual(audio.data, b"mp3")

    def test_bad_input_returns_json(self):
        for payload in [None, {"text": " "}, dict(self.payload, rate="fast"),
                        dict(self.payload, voice_map={"顾客": "invalid"})]:
            with self.subTest(payload=payload):
                response = self.client.post("/generate", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.json["error"])

    def test_generation_failures_return_safe_json(self):
        for error, status in [(NoAudioReceived, 502), (TimeoutError, 504), (RuntimeError, 500)]:
            with self.subTest(error=error), self.assertLogs(app.logger):
                with patch("app.generate_audio", side_effect=error("private details")):
                    response = self.client.post("/generate", json=self.payload)
                self.assertEqual(response.status_code, status)
                self.assertTrue(response.json["error"])
                self.assertNotIn("private details", response.json["error"])
