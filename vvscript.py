#!/usr/bin/env python3
"""vvscript - format narration / dialogue scripts for VOICEVOX-style TTS workflows.

Input: a plain text script. Speaker lines look like
    ずんだもん: 今日はBPMの話をするのだ。
    [四国めたん] よろしくお願いしますわ。
Lines without a speaker continue with the previous (or --default-speaker) speaker.

Outputs (pick with --format):
    txt  one utterance per line (paste / text-import into the VOICEVOX editor)
    csv  speaker,text
    srt  subtitles with estimated timings (characters per second)
    json structured list
Optional: --grok-dialogue turns a plain article into a two-speaker dialogue script using Grok.
Offline and local only; never talks to a TTS engine or the network unless --grok-dialogue is used.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import unicodedata

import grok_client

SPEAKER_RE = re.compile(r"^\s*(?:\[(?P<b>[^\]]{1,30})\]|(?P<c>[^:：\s]{1,20})\s*[:：])\s*(?P<text>.*)$")
SENT_END = "。！？!?♪"
BREAKS = "、，,）」』"
DEFAULT_READINGS = {"BPM": "ビーピーエム", "DAW": "ダウ", "VST": "ブイエスティー", "MIDI": "ミディ", "EQ": "イコライザー",
                    "dB": "デシベル", "Hz": "ヘルツ", "kHz": "キロヘルツ", "AI": "エーアイ", "API": "エーピーアイ"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("!", "！").replace("?", "？")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"(?<=[^\x00-\x7f]) (?=[^\x00-\x7f])", "", text)  # drop spaces between Japanese characters
    return text


def apply_readings(text: str, readings: dict[str, str]) -> str:
    for word in sorted(readings, key=len, reverse=True):
        text = re.sub(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", readings[word], text)
    return text


def split_long(text: str, max_chars: int) -> list[str]:
    """Split into sentences, then split sentences longer than max_chars at commas/brackets."""
    sentences, cur = [], ""
    for ch in text:
        cur += ch
        if ch in SENT_END:
            sentences.append(cur.strip())
            cur = ""
    if cur.strip():
        sentences.append(cur.strip())
    out = []
    for s in sentences:
        while len(s) > max_chars:
            cut = max((s.rfind(b, 0, max_chars) for b in BREAKS), default=-1)
            cut = cut + 1 if cut > 0 else max_chars
            out.append(s[:cut].strip())
            s = s[cut:].strip()
        if s:
            out.append(s)
    return out


def parse(script: str, default_speaker: str, max_chars: int, readings: dict[str, str]) -> list[dict]:
    items, speaker = [], default_speaker
    for raw in script.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = SPEAKER_RE.match(raw)
        text = raw
        if m and not re.match(r"^\s*https?:", raw):
            speaker = (m.group("b") or m.group("c")).strip()
            text = m.group("text")
        text = apply_readings(normalize(text), readings)
        for part in split_long(text, max_chars):
            items.append({"speaker": speaker, "text": part})
    return items


def estimate_seconds(text: str, cps: float) -> float:
    return max(0.8, len(text) / cps)


def srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def render(items: list[dict], fmt: str, cps: float = 7.0, gap: float = 0.3, show_speaker: bool = False) -> str:
    if fmt == "txt":
        return "\n".join(i["text"] for i in items) + "\n"
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        for i in items:
            w.writerow([i["speaker"], i["text"]])
        return buf.getvalue()
    if fmt == "json":
        return json.dumps(items, ensure_ascii=False, indent=2) + "\n"
    out, t = [], 0.0
    for n, i in enumerate(items, 1):
        d = estimate_seconds(i["text"], cps)
        label = f"{i['speaker']}「{i['text']}」" if show_speaker else i["text"]
        out += [str(n), f"{srt_time(t)} --> {srt_time(t + d)}", label, ""]
        t += d + gap
    return "\n".join(out)


def load_readings(path: str | None) -> dict[str, str]:
    readings = dict(DEFAULT_READINGS)
    if path:
        with open(path, encoding="utf-8") as fh:
            for row in csv.reader(fh):
                if len(row) >= 2 and row[0].strip() and not row[0].startswith("#"):
                    readings[row[0].strip()] = row[1].strip()
    return readings


def grok_dialogue(article: str, a: str, b: str, model: str | None = None) -> str:
    prompt = (f"次の文章を、{a}と{b}の2人による解説対話の台本に書き換えてください。"
              f"各行は「話者名: セリフ」の形式。1行40字以内。内容を正確に保ち、事実を追加しないこと。"
              f"キャラクターの口調は一般的に知られている範囲で軽く寄せる程度にしてください。台本だけを出力。\n\n{article}")
    reply = grok_client.chat([{"role": "user", "content": prompt}], model=model)
    lines = [ln for ln in reply.splitlines() if SPEAKER_RE.match(ln)]
    if not lines:
        raise ValueError("Grok reply did not contain speaker lines")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Format scripts for VOICEVOX-style TTS (txt/csv/srt/json)")
    p.add_argument("file", help="script text file ('-' for stdin)")
    p.add_argument("--format", choices=["txt", "csv", "srt", "json"], default="txt")
    p.add_argument("--max-chars", type=int, default=60, help="split utterances longer than this")
    p.add_argument("--default-speaker", default="ずんだもん")
    p.add_argument("--readings", help="CSV of word,reading to replace (e.g. BPM,ビーピーエム)")
    p.add_argument("--cps", type=float, default=7.0, help="characters per second for SRT timing")
    p.add_argument("--srt-speaker", action="store_true", help="prefix subtitles with the speaker name")
    p.add_argument("--grok-dialogue", nargs=2, metavar=("A", "B"), help="rewrite input article as A/B dialogue via Grok")
    p.add_argument("--model", help="Grok model (default: $XAI_MODEL or grok-4.7)")
    p.add_argument("-o", "--out")
    a = p.parse_args(argv)
    try:
        text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
        if a.grok_dialogue:
            if not grok_client.has_key():
                print("[info] XAI_API_KEY not set; formatting the input as-is", file=sys.stderr)
            else:
                try:
                    text = grok_dialogue(text, *a.grok_dialogue, model=a.model)
                except (grok_client.GrokUnavailable, ValueError) as exc:
                    print(f"[info] Grok unavailable ({exc}); formatting the input as-is", file=sys.stderr)
        items = parse(text, a.default_speaker, max(10, a.max_chars), load_readings(a.readings))
        out = render(items, a.format, a.cps, show_speaker=a.srt_speaker)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="") as fh:
            fh.write(out)
        print(f"wrote {a.out} ({len(items)} utterances)", file=sys.stderr)
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
