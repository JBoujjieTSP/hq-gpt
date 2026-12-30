# HQ (ChatGPT edition)

A local hub for all your projects, with an AI assistant you name yourself. The assistant and the per-project
managers run on **ChatGPT** (through OpenAI's Codex CLI) by default, or on Claude Code if you prefer.

- **Two map views (toggle next to "Projects"):**
  - **Orbit:** each project is a glowing sphere orbiting a nucleus. How close it orbits depends on how built-out it is
    (`idea → building → beta → live`).
  - **Network:** a 3D map with your assistant in the middle, wired to your goals. Each goal is a cluster holding the
    projects that serve it; active goals pulse, parked ones dim, live agents orbit their project, and alerts glow red.
    Drag to turn, scroll to zoom, click a goal to focus it, click a project to open it.
- **Your assistant + project managers:** a free rule-based watcher, a daily check-in by your assistant, and a manager
  agent per project. Managers propose tasks; nothing changes until you approve it on the hub.
- **Agents desk (/desk):** one box to tell any project's manager anything, one list of what needs you, and a page per
  project with its results, queue, standing orders and controls.
- **Agent folders:** each manager lives in `<project>/agent/` (ROLE.md for your standing orders, notes, tasks,
  inbox/, outbox/). Drop a request in the inbox (`hq inbox <project> "..."`) and the hub runs the manager in the background.
- **Helper AIs (optional, your own):** cheaper or free models for summaries, routing and first drafts. Nothing is
  preloaded: you add the ones you want.
- **Voice:** push to talk. Whisper runs on your Mac; replies use Kokoro, an open-source voice that also runs locally.
  Say your assistant's name: "tell Friday to fix the build".
- **Looks:** themes (Orrery, Iron, Matrix, Dark, Tactical, Light), matrix rain and a particle mist.
- **Mac app:** a native window with its own icon (`app/`).

Everything runs on your Mac. The hub listens on `127.0.0.1:8800` only.

## Requirements

- macOS on Apple silicon (the voice models use MLX/ONNX)
- [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- One AI to run the agents:
  - **ChatGPT (default):** the [Codex CLI](https://github.com/openai/codex): `npm i -g @openai/codex`, then
    `codex login` (sign in with your ChatGPT account, or use an API key)
  - **or Claude:** [Claude Code](https://claude.com/claude-code), signed in
- Xcode Command Line Tools for the Mac app (`xcode-select --install`)

## Setup

```sh
git clone <this repo> ~/hq && cd ~/hq
ln -s ~/hq/hq.py ~/.local/bin/hq     # the `hq` command (make sure ~/.local/bin is on your PATH)
hq setup                              # name your assistant, pick ChatGPT or Claude, add helper AIs
hq passcode                           # set the hub passcode
hq serve                              # open http://localhost:8800
```

`hq setup` asks three things, and you can run it again any time:

1. **What do you want to call your assistant?** The name shows on the hub, in alerts, in voice replies and in the
   agents' own instructions. Change it later with `hq name <new name>`.
2. **Which AI runs the agents?** `chatgpt` or `claude`. Stored in `data/assistant/config.json` as `"llm"`
   (`HQ_LLM=claude hq ...` overrides it for one run). Optional: `"chatgpt_model": "<model>"`.
3. **Add a helper AI now?** See below.

On the first run, `projects.json` and `allowances.json` are created from the `.example` files. Edit `projects.json`
to list your own projects, or add one with `hq add <name> <path>`. New folders in `HQ_PROJECTS_DIR` (default: a
`Projects` folder in your home) can join HQ by themselves when you use the Claude Code hooks.

## How the agents run on ChatGPT

| Agent | Runs as | Can change files? |
|---|---|---|
| Your assistant (daily check-in, routing) | `codex exec --sandbox read-only` | no |
| Project managers | `codex exec --sandbox read-only` | no |
| Skeptic (checks the manager's claims) | `codex exec --sandbox read-only` | no |
| Workers (only after you approve a task) | `codex exec --sandbox workspace-write` | only inside that project's folder |

On Claude, the same agents run through `claude -p` with a per-tool allowlist, and automatic runs are skipped when your
Claude usage is high (limits in `data/assistant/config.json`). On ChatGPT, your plan's own limits apply.

`hq <project>` opens your AI (Codex or Claude) in that project's folder.

## Helper AIs (bring your own)

Helpers take bulk reading off the main AI: condensing a project's logs for its manager, guessing which project a
request is about, and a facts-only fallback check when the Skeptic can't run. They are optional; without them the
main AI reads the raw notes.

```sh
hq helpers add              # asks: name, kind, model, base URL, and the NAME of the env variable holding the key
hq helpers list
hq helpers order local gemini    # the order they're tried in when one fails
hq helpers rm <name>
hq ask "summarise this" < notes.txt
hq ask --private "..."      # local (ollama) helpers only
```

Kinds:

- `openai`: any OpenAI-compatible chat API (OpenAI, OpenRouter, NVIDIA, Groq, LM Studio, ...)
- `gemini`: Google's Gemini API
- `ollama`: a model running on your own Mac (`http://127.0.0.1:11434`)

Your helpers live in `helpers.json`, which git ignores. See `helpers.example.json`.

**Your data stays yours:**

- HQ never stores keys. A helper's `key_env` names an environment variable you set yourself (e.g. in `~/.zshrc`).
- Helpers only receive the text HQ passes for that one task. No memory files, notes or chat history are attached.
- Projects marked `"private": true` in projects.json only use `ollama` helpers.
- `data/helpers_log.jsonl` records which helper ran, when, and whether it worked. It never records the text sent or
  the answer, and private tasks are logged as `(private)`.
- This repo ships with no helpers, endpoints, keys or notes of anyone else's.

## Optional extras

### Start the hub at login

Save this as `~/Library/LaunchAgents/com.hq.hub.plist`, replacing `YOU` with your macOS username, then run
`launchctl load ~/Library/LaunchAgents/com.hq.hub.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.hq.hub</string>
  <key>ProgramArguments</key><array>
    <string>/Users/YOU/.local/bin/uv</string><string>run</string><string>--quiet</string><string>--script</string>
    <string>/Users/YOU/hq/hq.py</string><string>serve</string>
  </array>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/Users/YOU/hq/data/hub.log</string>
  <key>StandardErrorPath</key><string>/Users/YOU/hq/data/hub.log</string>
</dict></plist>
```

Keep your projects outside `~/Desktop`, `~/Documents` and `~/Downloads`: macOS blocks background jobs from reading those.
Background runs need `codex` (or `claude`) on the PATH that launchd sees; HQ also looks in `~/.local/bin`,
`/opt/homebrew/bin` and `/usr/local/bin`.

### Claude Code hooks + status line (Claude users)

These let the hub see your Claude sessions, give every session on a project a shared work log, and show your Claude
usage. Add to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "SessionStart":     [{"hooks": [{"type": "command", "command": "/Users/YOU/.local/bin/hq hook session-start", "timeout": 10}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "/Users/YOU/.local/bin/hq hook prompt", "timeout": 10}]}],
    "Stop":             [{"hooks": [{"type": "command", "command": "/Users/YOU/.local/bin/hq hook stop", "timeout": 15}]}]
  },
  "statusLine": {"type": "command", "command": "/Users/YOU/.local/bin/hq statusline", "padding": 0}
}
```

### Voice

Speech-to-text (Whisper, about 1.6 GB downloaded once from Hugging Face):

```sh
cd ~/hq && uv venv stt/.venv --python 3.12 && uv pip install --python stt/.venv/bin/python mlx-whisper
```

Spoken replies (Kokoro, about 350 MB):

```sh
cd ~/hq && uv venv tts/.venv --python 3.12 && uv pip install --python tts/.venv/bin/python kokoro-onnx
mkdir -p tts/models && cd tts/models
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

Without Kokoro, HQ uses your Mac's built-in voices.

### Mac app

```sh
~/hq/app/build.sh      # builds and installs ~/Applications/HQ.app
```

### Phone access

Use [Tailscale](https://tailscale.com) and `tailscale serve` to reach the hub privately from your phone. **Never use
Tailscale Funnel**: it would make your hub public. The hub only accepts `localhost` and `*.ts.net` hosts.

## Projects file

| field | what it does |
|---|---|
| `name`, `title`, `path`, `color` | id, display name, folder, sphere colour |
| `stage` | `idea` / `building` / `beta` / `live` |
| `short` | the name of the project's manager, e.g. `"Shop"` → "Shop PM" |
| `links` | buttons that open a URL; `port` shows whether it's up |
| `actions` | `server` (start/stop a command on a port) or `run` (a one-off command; `"confirm": true` for a two-tap confirm) |
| `jobs` | launchd jobs to start and stop: `{"id", "label", "title"}` |
| `flags` | `{"file", "label"}`: shows a warning tag (e.g. PAUSED) while that file exists |
| `private` | `true` = helper AIs for this project stay local (ollama only); live facts make no network calls |
| `skeptic` | `true` = an independent read-only check of every manager review |

## Goals (for the Network view)

Add a top-level `goals` list to `projects.json`. Each project goes in the `projects` of the goal it serves; any project
without one shows in a "No goal yet" cluster.

```json
"goals": [
  {"id": "launch", "title": "Launch the app", "status": "active", "color": "#7cff9e",
   "why": "Ship a first public version.", "projects": ["my-app"]}
]
```

`status` is one of `active`, `testing`, `reactive`, `maintenance` or `parked`: it sets how bright the cluster is and
how much activity flows to it. `color` is optional: without it each goal gets its own colour from the theme, and its
projects wear a lighter shade of it.

A goal that keeps other projects running (upkeep, monitoring) can say so with `"supports": "*"` (every project) or a
list of project names / goal ids. It then gets dashed links to them, and clicking it lights those links up.

## Commands

```
hq                      status of everything
hq setup                name your assistant, pick ChatGPT or Claude, add helpers
hq name [new name]      show or change your assistant's name
hq helpers [list|add|rm|order]   your helper AIs
hq ask [--private] <task>        send a task to your helpers
hq <project>            open Codex (or Claude) in that project's folder
hq start|stop|run <project> <action>
hq stage <project> [idea|building|beta|live]
hq log <project> [note] shared work log
hq assistant [status|watch|brief|delegate <goal>]
hq pm <project> [goal]  ask that project's manager
hq inbox <project> "..."  queue a request for the manager (runs in the background)
hq outbox <project> [n] the manager's latest results
hq tasks <project> · hq approve <project> <id>
hq use <id> [n]         count usage against an allowance
hq guest add|view|set|rm|list <who> [project]  a personal link that opens on one project
hq facts <project> [--fresh]  live numbers, each with its source and fetch time
hq skeptic <project>    independent check of the manager's latest review
hq clean plan|show|apply|cancel  file clean-up plans you approve
```

## Live facts and the Skeptic

Managers go wrong by quoting stale files. Before every manager run, HQ fetches current numbers (`facts.py`) with
their source and fetch time; set the sources per project in `<project>/agent/facts.json`. The Skeptic
(`agents/skeptic.md`) is a separate read-only reviewer that checks each claim the manager makes and puts a verdict
(pass, caution or fail) above the review. It can be wrong too, so check its "wrong" calls before you act on them.

## Not included

- Social-media posting and campaign workers (they need a browser-driving agent).
- Phone texts: alerts show on the hub and as Mac notifications. Plug your own route into `send_phone()` in `assistant.py`.

## License

[MIT](LICENSE). Use it, change it, share it.
