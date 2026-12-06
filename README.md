# voicevox-script-formatter (vvscript)

Formats narration/dialogue scripts for VOICEVOX-style TTS (txt / csv / srt / json); optional Grok mode rewrites an article as a two-character dialogue.

- [日本語](#日本語) / [English](#english)

## 日本語

### 概要
ナレーション・掛け合い台本を VOICEVOX などの音声合成向けに整形します。話者タグ（`ずんだもん:` / `[四国めたん]`）の解析、全角半角の正規化、長文の分割、読み辞書（BPM→ビーピーエム など）、SRT 字幕（推定タイミング）出力。`--grok-dialogue` で記事を2人の対話台本に書き換えます。

### インストール
```bash
git clone https://github.com/morizometal5566-byte/voicevox-script-formatter.git
cd voicevox-script-formatter
python --version   # 3.9+ ; no third-party packages needed
```

### 使い方
```bash
python vvscript.py examples/script.txt                       # one utterance per line
python vvscript.py examples/script.txt --format srt --srt-speaker -o subs.srt
python vvscript.py article.txt --grok-dialogue ずんだもん 四国めたん --format csv
python vvscript.py script.txt --readings my_readings.csv     # word,reading per line
```
This tool only prepares text; it does not call any TTS engine. When you publish audio made with VOICEVOX, follow the terms of the engine and each character (e.g. credit like `VOICEVOX:ずんだもん`).

### Grok 連携（任意）
xAI の Grok API（OpenAI 互換エンドポイント `https://api.x.ai/v1`）を使う機能があります。
- API キーは環境変数 `XAI_API_KEY` **からのみ**読み込みます（ファイル保存・ログ出力なし）。
- モデルは既定で `grok-4.7`。`--model` か環境変数 `XAI_MODEL` で変更できます。
- キーが無い・通信できない場合は、内蔵のオフライン機能に自動で切り替わります。

### 出力例
```csv
ずんだもん,今日はビーピーエムとディレイタイムの関係を説明するのだ！
四国めたん,ビーピーエム 120なら、4分音符は500ミリ秒ですわね。
四国めたん,付点8分は375ミリ秒、3連8分は約167ミリ秒になりますわ。
ずんだもん,つまりダウのディレイを曲のテンポに合わせると、
ずんだもん,リズムが気持ちよくなるということなのだ、覚えておくと、
ずんだもん,ミックスのときにすごく便利なのだ。
```

### テスト
```bash
python -m unittest discover -s tests
```

### メモ
- このリポジトリは AI アシスタントの支援を受けて作成し、テストを実行して動作を確認しています。
- ローカル専用ツールです。サーバー機能・待ち受けポートはありません。詳しくは [SECURITY.md](SECURITY.md)。

## English

### What it is
Prepares narration/dialogue scripts for VOICEVOX-style text-to-speech: parses speaker tags, normalizes width/spacing, splits long sentences, applies a reading dictionary (e.g. BPM → ビーピーエム) and exports txt / csv / srt (estimated timing) / json. `--grok-dialogue A B` rewrites an article as a two-speaker script with Grok.

### Install
```bash
git clone https://github.com/morizometal5566-byte/voicevox-script-formatter.git
cd voicevox-script-formatter
python --version   # 3.9+ ; no third-party packages needed
```

### Usage
```bash
python vvscript.py examples/script.txt                       # one utterance per line
python vvscript.py examples/script.txt --format srt --srt-speaker -o subs.srt
python vvscript.py article.txt --grok-dialogue ずんだもん 四国めたん --format csv
python vvscript.py script.txt --readings my_readings.csv     # word,reading per line
```
This tool only prepares text; it does not call any TTS engine. When you publish audio made with VOICEVOX, follow the terms of the engine and each character (e.g. credit like `VOICEVOX:ずんだもん`).

### Grok integration (optional)
Some features call the xAI Grok API (OpenAI-compatible endpoint `https://api.x.ai/v1`).
- The key is read **only** from the `XAI_API_KEY` environment variable (never stored or logged).
- Default model: `grok-4.7`; override with `--model` or `XAI_MODEL`.
- Without a key (or if the API is unreachable) the tool falls back to its built-in offline mode.

```bash
export XAI_API_KEY="your-key"          # macOS / Linux
$env:XAI_API_KEY = "your-key"          # Windows PowerShell
```

### Example output
```csv
ずんだもん,今日はビーピーエムとディレイタイムの関係を説明するのだ！
四国めたん,ビーピーエム 120なら、4分音符は500ミリ秒ですわね。
四国めたん,付点8分は375ミリ秒、3連8分は約167ミリ秒になりますわ。
ずんだもん,つまりダウのディレイを曲のテンポに合わせると、
ずんだもん,リズムが気持ちよくなるということなのだ、覚えておくと、
ずんだもん,ミックスのときにすごく便利なのだ。
```

### Tests
```bash
python -m unittest discover -s tests
```

### Notes
- This project was built with AI assistance; the code is covered by tests that are run before each release.
- Local-only tool: no server, no listening ports. See [SECURITY.md](SECURITY.md).

## License
MIT - see [LICENSE](LICENSE).
