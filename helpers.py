"""Helper AIs: cheaper or free models that take bulk work (summaries, routing, first drafts) off the main AI.

Nothing is preloaded. You add your own with `hq helpers add`, and they live in helpers.json (which git ignores):

    {"order": ["mygemini", "local"],
     "helpers": {
       "mygemini": {"kind": "gemini", "model": "gemini-2.5-flash", "key_env": "GEMINI_API_KEY"},
       "openrouter": {"kind": "openai", "base_url": "https://openrouter.ai/api/v1", "model": "<model id>", "key_env": "OPENROUTER_API_KEY"},
       "local": {"kind": "ollama", "model": "qwen2.5:7b"}}}

- kind "openai": any OpenAI-compatible chat API (OpenAI, OpenRouter, NVIDIA, Groq, LM Studio...).
- kind "gemini": Google's Gemini API.  kind "ollama": a model on your own computer (http://127.0.0.1:11434).
- Keys are never written here: "key_env" names an environment variable you set yourself.
- Helpers only see the text HQ (or you) pass them. Nothing else is attached.
- private=True (or `hq ask --private`) uses ollama helpers only, for personal or money-related text.
"""
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONF = ROOT / "helpers.json"
LOG = ROOT / "data" / "helpers_log.jsonl"
KINDS = ("openai", "gemini", "ollama")


def load() -> dict:
    try:
        c = json.loads(CONF.read_text())
    except (OSError, ValueError):
        c = {}
    c.setdefault("helpers", {}); c.setdefault("order", list(c["helpers"]))
    return c


def save(c: dict):
    CONF.write_text(json.dumps(c, indent=2) + "\n")


def names() -> list[str]:
    c = load()
    return [n for n in c["order"] if n in c["helpers"]]


def _post(url, body, headers, timeout):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _call(h: dict, prompt: str, timeout: int) -> str:
    key = os.environ.get(h.get("key_env") or "", "")
    if h["kind"] == "ollama":
        base = h.get("base_url", "http://127.0.0.1:11434")
        return _post(f"{base}/api/generate", {"model": h["model"], "prompt": prompt, "stream": False}, {}, timeout)["response"]
    if not key:
        raise RuntimeError(f"environment variable {h.get('key_env') or '(key_env not set)'} is empty")
    if h["kind"] == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{h['model']}:generateContent"
        r = _post(url, {"contents": [{"parts": [{"text": prompt}]}]}, {"x-goog-api-key": key}, timeout)
        return r["candidates"][0]["content"]["parts"][0]["text"]
    r = _post(h["base_url"].rstrip("/") + "/chat/completions",
              {"model": h["model"], "messages": [{"role": "user", "content": prompt}]},
              {"Authorization": f"Bearer {key}"}, timeout)
    return r["choices"][0]["message"]["content"]


def _log(name, ok, task, err=""):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:   # what ran and whether it worked; never the text sent or the answer
        f.write(json.dumps({"at": datetime.now().isoformat(timespec="seconds"), "via": name, "ok": ok,
                            "task": task[:80], "err": err[:160]}) + "\n")


def ask(task: str, text: str = "", private: bool = False, timeout: int = 120) -> str:
    """Try each helper in order; returns "" when none is set up or all fail (callers then do the work themselves)."""
    c = load(); prompt = task + ("\n\n" + text if text else "")
    for n in names():
        h = c["helpers"][n]
        if private and h.get("kind") != "ollama": continue
        try:
            out = (_call(h, prompt, timeout) or "").strip()
            if out:
                _log(n, True, "(private)" if private else task); return out
            _log(n, False, "(private)" if private else task, "empty answer")
        except (OSError, urllib.error.URLError, ValueError, KeyError, IndexError, RuntimeError) as e:
            _log(n, False, "(private)" if private else task, f"{type(e).__name__}: {e}")
    return ""


def entries(since: float = 0) -> list[dict]:
    try:
        rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    except (OSError, ValueError):
        return []
    return [r for r in rows if datetime.fromisoformat(r["at"]).timestamp() >= since]


def status() -> list[dict]:
    """One line per helper for the hub: last use, uses in 24 h, and the latest failure if it is newer than the last success."""
    rows, now, out = entries(time.time() - 7 * 86400), time.time(), []
    for n in names():
        mine = [r for r in rows if r["via"] == n]
        last = mine[-1] if mine else None
        ago = int(now - datetime.fromisoformat(last["at"]).timestamp()) if last else None
        h = {"name": n, "count24": sum(1 for r in mine if now - datetime.fromisoformat(r["at"]).timestamp() < 86400),
             "last": "never" if ago is None else (f"{ago // 60} min ago" if ago < 3600 else f"{ago // 3600} h ago"),
             "task": last["task"] if last else "", "status": "unknown" if not last else "ok" if last["ok"] else "error"}
        if last and not last["ok"]: h["fail"] = last["err"]
        out.append(h)
    return out


def setup_add():
    """`hq helpers add`: asks a few questions and saves one helper. Never asks for the key itself."""
    c = load()
    n = input("Name for this helper (e.g. gemini, openrouter, local): ").strip()
    kind = ""
    while kind not in KINDS:
        kind = input("Kind: openai (any OpenAI-compatible API), gemini, or ollama (runs on your computer): ").strip().lower()
    h = {"kind": kind, "model": input("Model id: ").strip()}
    if kind == "openai": h["base_url"] = input("API base URL (e.g. https://openrouter.ai/api/v1): ").strip()
    if kind != "ollama":
        h["key_env"] = input("Name of the environment variable that holds its key (e.g. OPENROUTER_API_KEY): ").strip()
        print(f"Set it yourself, e.g. in ~/.zshrc:  export {h['key_env']}=...   (HQ never stores keys.)")
    c["helpers"][n] = h
    if n not in c["order"]: c["order"].append(n)
    save(c); print(f"Saved {n}. Try it: hq ask \"say hi\"")


def cli(op: str, args: list[str]):
    c = load()
    if op == "list":
        if not names(): return print("No helper AIs yet. Add one: hq helpers add")
        for i, n in enumerate(names(), 1):
            h = c["helpers"][n]; print(f"{i}. {n:<14} {h['kind']:<7} {h.get('model', '')}  {('key: $' + h['key_env']) if h.get('key_env') else ''}")
    elif op == "add": setup_add()
    elif op == "rm":
        for n in args: c["helpers"].pop(n, None); c["order"] = [x for x in c["order"] if x != n]
        save(c); print("removed", ", ".join(args))
    elif op == "order":
        bad = [n for n in args if n not in c["helpers"]]
        if bad: return print("unknown:", ", ".join(bad))
        c["order"] = args + [n for n in c["order"] if n not in args]; save(c); print("order:", " -> ".join(c["order"]))
