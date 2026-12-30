# AGENTS.md: notes for AI coding assistants (ChatGPT / Codex, Claude, others)

HQ is a local hub (standard-library Python + plain HTML/JS) that watches your projects and runs AI agents for them.
The user names their assistant at setup (`hq setup`, stored as `assistant_name` in `data/assistant/config.json`);
never hard-code a name.

## Layout
- `hq.py`: the `hq` command and the web hub (`hq serve`, 127.0.0.1:8800). Projects come from `projects.json`.
- `assistant.py`: the agents. A free rule-based watcher (`watch()`), the assistant's daily check-in, one manager (PM)
  per project, a Skeptic that checks the PM's review, and workers for approved tasks. All AI runs go through `_claude()`,
  which hands off to `_codex()` (`codex exec`) when `"llm"` is `"chatgpt"` (the default).
- `helpers.py`: the user's own helper AIs (`helpers.json`, git-ignored). `ask()` tries them in order; `private=True`
  uses ollama only.
- `agents/*.md`: prompts for the assistant, pm, skeptic and worker (`{assistant_name}` is filled in at run time).
- `facts.py`, `clean.py`: live facts and file clean-up plans.
- `hub.html`, `desk.html`, `theme.css`, `bar.js`: the UI. `app/`: the Mac app (Swift). `voice_worker.py`, `tts_worker.py`: local voice.

## Rules for changes
- Standard-library Python only; run with `uv run --no-project python hq.py ...`.
- Nothing changes a project without the user's approval on the hub (managers propose tasks; workers run after approval).
- Read-only agents get `--sandbox read-only`; only approved workers get `--sandbox workspace-write`.
- Never store or print keys: helpers name an environment variable (`key_env`), never the key itself.
- Never log the text sent to helpers or their answers.
- The hub binds 127.0.0.1 only.
- Check it parses: `python3 -c "import ast; ast.parse(open('hq.py').read())"` (same for the other .py files), and
  `node --check bar.js`.
