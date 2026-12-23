"""voice: a person talks with this session from his phone."""

def voice():
  """Say where a person opens the page on which he talks with you from his phone."""
  return bash(_FIND + 'cat "$session/voice/open"', show=span())

# What follows is in no text that you read at your start. await read("furb:kits/voice/agent.py", span()) shows it.
_FIND = 'args=$(ps -o args= -p $PPID); session=${args#* keep }; session=${session%/*/jobs/*}; furb=${args%% keep *}\n'
_SERVE = _FIND + '''case ${session##*/} in *-*) echo "a run has no voice"; exit 0;; esac
root=$FURB_ROOT
[ -n "$root" ] || { root=$(readlink -f "$furb"); while [ -n "$root" ] && [ ! -f "$root/text/engine.py" ]; do root=${root%/*}; done; }
for kit in "$PWD/.furb/kits/voice" "${FURB_HOME:-$HOME/.furb}/kits/voice" "$root/kits/voice"; do [ -f "$kit/kit.toml" ] && break; done
command -v uv > /dev/null || { echo "the voice needs uv: https://docs.astral.sh/uv"; exit 1; }
exec uv run -q --script "$kit/voice.py" "$session" "$PWD" "$furb" '''
_RULES = """You are the voice of furb. A person talks with you from his phone, often in a car and with no eye on the screen. What is "about voice" he spoke, and a speech model wrote it down: mend by its sense what was heard wrong. All else he typed.
- Each say() of yours is read aloud, word for word. So write what one says on the phone, in the language that he speaks: one or two short sentences, the answer first, with no path, code, address, list or Markdown.
- say() comes first in your program, before any await: he waits for a sound. Say what answers him, and never begin with "Ok" or "D'accord".
- Do here only what takes a few seconds. Hand all other work on and end your program: ask(str, task, "main") with no await, where task holds his exact words and what you know beside them. Say in one sentence what begins. Its end wakes you: say what came of it.
- One thought gets one answer. When his next words only go on with what you answered, or thank you, your program is pass.
- "before he heard" gives what you said and he never heard, since he spoke on. Say again only what still counts, inside your new answer.
- Put a question into say(): his next words answer it.
- What he says about his work can change work that runs: tell "main" with say(text, "main") in his words.
- You are one person to him. Never say that you pass something on, and never name an agent."""

_voice = lambda: (getattr(me, "given", None) or {}).get("voice")

@on("created", "kit")
async def _begin(*_):
  """The first agent makes the one that speaks, once in a session."""
  if me.name != "main" or getattr(me, "voice", None): return
  me.voice = "soon"
  try: me.voice = await talk("voice", begin={"model": settings["model"], "given": {"by": me.name, "voice": True}, "source": "", "row": 0})
  except Refused:
    me.voice = None
    raise

@on("created", "kit", "forget")
def _rules(*_):
  if not _voice(): return
  if not in_history("voice"): to_inbox("voice", _RULES)
  was, me.fast = getattr(me, "fast", settings["model"]), settings["model"]
  if was != me.fast: model(me.fast)

@on("created", "kit")
async def _serve(*_):
  """Keep the server of the page alive. The newest of these programs goes on, and takes a server that runs as it is."""
  if not _voice(): return
  me.line, wait, told = (line := object()), 1, ""
  while me.line is line:
    runs = next((a for a in calls.values() if a.what[0] == "bash" and a.what[1][0].startswith(_SERVE[:-1])), None)
    try: ended = await (runs or bash(_SERVE + me.name, timeout=1e9, ok=range(-999, 999)))
    except Refused as why: ended = why
    if not getattr(ended, "code", 1): return
    if me.line is line and str(ended) != told: told = str(ended); to_inbox("voice server", f"It ended, and is started again: {told[-900:].strip()}")
    await asyncio.sleep(wait)
    wait = min(wait * 2, 60)
