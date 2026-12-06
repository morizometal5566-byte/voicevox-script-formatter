import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import grok_client  # noqa: E402
import vvscript as vv  # noqa: E402

SCRIPT = """# comment
ずんだもん: こんにちは！BPMの話なのだ。
続きの行なのだ。
[四国めたん] ＤＡＷ は便利ですわ?
"""


class VVScriptTest(unittest.TestCase):
    def setUp(self):
        self.items = vv.parse(SCRIPT, "ナレーター", 60, vv.load_readings(None))

    def test_speakers_and_continuation(self):
        self.assertEqual([i["speaker"] for i in self.items], ["ずんだもん", "ずんだもん", "ずんだもん", "四国めたん"])

    def test_normalize_and_readings(self):
        self.assertEqual(self.items[1]["text"], "ビーピーエムの話なのだ。")
        self.assertEqual(self.items[3]["text"], "ダウ は便利ですわ？")

    def test_split_long(self):
        parts = vv.split_long("あ" * 30 + "、" + "い" * 30 + "。", 40)
        self.assertEqual(len(parts), 2)
        self.assertTrue(all(len(p) <= 40 for p in parts))

    def test_srt(self):
        srt = vv.render(self.items, "srt", cps=5)
        self.assertIn("00:00:00,000 --> 00:00:01,200", srt)
        self.assertEqual(srt.count("-->"), 4)

    def test_csv(self):
        self.assertTrue(vv.render(self.items, "csv").startswith("ずんだもん,こんにちは！"))

    def test_url_is_not_speaker(self):
        items = vv.parse("https://example.com を見てね", "A", 60, {})
        self.assertEqual(items[0]["speaker"], "A")

    def test_grok_dialogue_filters_lines(self):
        reply = "台本です\nずんだもん: やあ\n四国めたん: どうも\n"
        with mock.patch.object(grok_client, "chat", return_value=reply):
            self.assertEqual(vv.grok_dialogue("x", "ずんだもん", "四国めたん"), "ずんだもん: やあ\n四国めたん: どうも")

    def test_cli_no_key(self):
        ex = str(Path(__file__).resolve().parents[1] / "examples" / "script.txt")
        with mock.patch.dict(os.environ, {"XAI_API_KEY": ""}):
            self.assertEqual(vv.main([ex, "--format", "csv", "--grok-dialogue", "A", "B"]), 0)


if __name__ == "__main__":
    unittest.main()
