# Integrating SpeechNode

SpeechNode is split so a host app wires it up through **hooks**, not forks:

1. **Backend** — mount the Flask blueprint (or call `engine` directly from any framework).
2. **Frontend** — serve `web/speechnode.js` + `web/speechnode.css`, then drive capture.

---

## 1. Backend

```python
from speechnode.flask import register_speechnode

register_speechnode(
    app,
    url_prefix="/api/speechnode",          # default
    resolve_cwd=lambda req: active_dir(),  # bias vocabulary toward the active project
    aliases={"quad code": "Claude Code"},  # extra term corrections (e.g. fed by a learning loop)
)
```

Not on Flask? Use the engine directly — it's framework-agnostic:

```python
from speechnode import engine, knowledge, postprocess

engine.start_install()                     # background install (idempotent)
status = engine.get_status()               # {phase, progress, ready, deps_available, ...}
bias = knowledge.build_bias_prompt(cwd=project_dir)
raw  = engine.transcribe(path, initial_prompt=bias)   # {text, gap, duration}
text = postprocess.clean(raw["text"])
```

**Cache location** — by default the model + owned venv live in `~/.cache/speechnode`.
To keep them inside the host's own (gitignored) tree, set `SPEECHNODE_CACHE_DIR`.

---

## 2. Frontend

Include the assets (token-based — it inherits your theme):

```html
<link rel="stylesheet" href="/static/speechnode.css">
<script src="/static/speechnode.js"></script>
```

### Client API (`window.SpeechNode`)

| Method | Purpose |
|---|---|
| `isEnabled()` / `setEnabled(bool)` | per-browser opt-in (localStorage) |
| `isReady()` | enabled **and** model loaded **and** browser supports `MediaRecorder` |
| `isSupportedBrowser()` | `MediaRecorder` + `getUserMedia` present (needs a secure context) |
| `enable()` | one-click: open the setup modal, install if needed, refresh the UI |
| `refreshStatus()` / `getStatus()` | poll/read engine status |
| `transcribeBlob(blob, {cwd, extra, fast})` | POST audio → `{ok, text, raw, gap}` |
| `openInstallFlow()` | open the install/status modal |

### Driving capture

The host owns the mic + the input it dictates into. The minimal loop:

```js
const rec = new MediaRecorder(await navigator.mediaDevices.getUserMedia({audio:true}));
const chunks = [];
rec.ondataavailable = e => chunks.push(e.data);
rec.onstop = async () => {
  const { ok, text } = await SpeechNode.transcribeBlob(new Blob(chunks));
  if (ok) myTextarea.value = text;     // then submit
};
rec.start(400);                        // 400ms chunks -> stream partials while recording
```

For **real-time streaming**, re-`transcribeBlob` the growing buffer on an interval and
render committed vs. settling words; for **hands-free end-of-speech**, finalize when the
returned `gap` (trailing-silence seconds, VAD-measured) exceeds ~2.5s. The premium live
caption, LocalAgreement word-stabilization, and the bulletproof "never drop a message"
send loop are the reference implementation in VibeNode's `voice.js`.

### Required host hooks

SpeechNode calls two optional globals when present, so the host can integrate without the
package knowing about its DOM:

- `updateLiveInputBar()` — re-render the input bar so the mic appears/disappears when
  readiness changes. (SpeechNode nulls the host's `liveBarState` guard first.)
- `showToast(msg, isError)` — surface status messages.

---

## Roadmap

- [x] Standalone Python package + Flask hook + engine client + styles.
- [ ] **`SpeechNode.attach(textarea, { onSubmit, getCwd })`** — package the full capture +
      streaming + live-caption UX behind one call, so hosts get the premium experience
      without copying `voice.js`. (Currently lives in VibeNode and is the reference.)
- [ ] Optional npm package for the frontend (today the assets are served as static files).
- [ ] Pluggable engines (Moonshine for streaming, larger Whisper for accuracy).
