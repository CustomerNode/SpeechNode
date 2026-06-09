# SpeechNode

**Local, codebase-aware, real-time voice input — works in every browser, runs entirely on your machine.**

SpeechNode is the voice engine extracted from [VibeNode](https://github.com/CustomerNode/VibeNode), packaged so any web app can drop it in. It captures audio with the standard `MediaRecorder` API and transcribes locally with [Whisper](https://github.com/openai/whisper) (via `faster-whisper`), so dictation isn't gated behind Chromium's Web Speech API and your audio never leaves the machine.

## Why

- **Works in every browser** — Firefox, Safari, Chrome, Edge. No Chromium lock-out.
- **Live, real-time transcription** — words stream in as you speak; confirmed words lock in while the unsettled tail shimmers.
- **Hands-free, even in a loud room** — ends the turn on the model's own voice-activity detection (trailing-silence gap), not mic volume.
- **Codebase-aware** — biases recognition toward your project's vocabulary, so identifiers and proper nouns ("Claude", your function names) come out right.
- **Punctuation, capitalization, and disfluency cleanup** built in.
- **Fully local & private** — no cloud API, no per-use cost.
- **Opt-in & light** — the host's base install stays untouched; SpeechNode installs its engine into an **isolated virtualenv** on first enable (so it never collides with the host's Python, even on PEP 668 systems).

## Install

```bash
pip install speechnode            # core (import-light, no ASR deps)
pip install "speechnode[flask]"   # + the Flask integration hook
```

The heavy ASR stack (`faster-whisper` and friends) is **not** a hard dependency — `speechnode.engine` installs it into its own venv the first time a user enables voice.

## Integrate (Flask host)

**Backend** — one line mounts `/api/speechnode/*`:

```python
from speechnode.flask import register_speechnode
register_speechnode(app)
# optional hooks:
# register_speechnode(app, resolve_cwd=lambda req: active_project_path(),
#                          aliases={"quad code": "Claude Code"})
```

**Frontend** — serve the two assets from `web/` and include them:

```html
<link rel="stylesheet" href="/static/speechnode.css">
<script src="/static/speechnode.js"></script>
```

`speechnode.css` is **token-based** — it reads your theme's `--bg-modal`, `--text-heading`, `--text-muted`, `--accent`, `--accent-hover`, `--border`, `--bg-btn`, `--result-err`, so it matches the host UI in light or dark mode automatically.

See **[docs/INTEGRATION.md](docs/INTEGRATION.md)** for the JS client API, the capture/voice hooks, and the host-side wiring (mic button, preferences toggle, input-bar refresh).

## Configuration (env)

| Variable | Default | Purpose |
|---|---|---|
| `SPEECHNODE_MODEL` | `base.en` | Whisper model to use |
| `SPEECHNODE_CACHE_DIR` | `~/.cache/speechnode` | where the model + owned venv live |
| `SPEECHNODE_MODEL_DIR` | `<cache>/models` | override just the model cache |
| `SPEECHNODE_VENV_DIR` | `<cache>/venv` | override just the engine venv |

## HTTP surface

| Method | Path | Returns |
|---|---|---|
| GET | `/api/speechnode/status` | engine status (deps, phase, progress, ready) |
| GET | `/api/speechnode/syscheck` | machine suitability (free disk, cores, recommended) |
| POST | `/api/speechnode/install` | start/resume the background install |
| POST | `/api/speechnode/transcribe` | multipart `audio` → `{ok, text, raw, gap}` |

## License

MIT © 2026 CustomerNode. See [LICENSE](LICENSE).
