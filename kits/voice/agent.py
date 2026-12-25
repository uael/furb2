"""voice: a person talks with this session from his phone."""
import shlex

def voice():
  """The page on which a person talks with you from his phone. The first line gives its address, and a code for his camera follows. He sees both by /voice."""
  return bash(_FIND + 'cat "$session/.voice/open"')

# What follows is in no text that you read at your start.
COMMANDS = {"voice": "Talk with it from a phone. The camera of the phone opens the page by a code", "tell_session": "", "in_call": ""}
# After a landing the program that keeps this command is the copy in the folder of the session, which finds no texts beside it. The build that serves the session has both.
_FIND = '''args=$(ps -o args= -p $PPID); session=${args#* keep }; session=${session%/*/jobs/*}; furb=${args%% keep *}
[ -x "$session/.build/furb" ] && furb="$session/.build/furb"
'''
# Of the sessions that a name fits, one whose folder has just this name goes before one whose path only holds it, and then one that runs. This
# session counts too, so its own name never leads to another one.
_TELL = _FIND + r'''all=$("$furb" sessions) || exit 1
read -r id folder <<< "$(to="$to" own="${session##*/}" awk -F '  +' '
  function bare(text) { text = tolower(text); gsub(/[^a-z0-9]/, "", text); return text }
  function fits(rank) { many[rank]++; found[rank] = $1 == ENVIRON["own"] ? "" : $1 " " $4 }
  BEGIN { to = bare(ENVIRON["to"]) }
  to != "" {
    last = split($4, part, "/"); off = $2 != "runs"
    if ($1 == ENVIRON["to"] || bare(part[last]) == to) fits(1 + off); else if (index(bare($4), to)) fits(3 + off)
  }
  END { for (rank = 1; rank < 5; rank++) if (many[rank]) { if (many[rank] == 1) print found[rank]; exit } }' <<< "$all")"
[ -n "$id" ] || { printf '%s\n' "Nothing was sent: \"$to\" does not name one other session. Send it again with the first word of one of these rows as to:" "$all"; exit 1; }
echo "The session of $folder answers:"
exec "$furb" --in "$id" ask "He said this by voice in the session of $PWD, on ${day:-$(LC_ALL=C date '+%A %-d %B %Y')}. Here it stands word for word, as a speech model heard it. Your answer is read to him there, so give it in a few sentences:"'''
_SERVE = _FIND + '''case ${session##*/} in *-*) echo "a run has no voice"; exit 0;; esac
command -v uv > /dev/null || { echo "the voice needs uv: https://docs.astral.sh/uv"; exit 1; }
exec uv run -q --script '''
_RULES = """You are the voice of furb. A person talks with you from his phone, often in a car and with no eye on the screen. What is "about voice" he spoke, and a speech model wrote it down: mend by its sense what was heard wrong. What is "about question" he did not say: an agent needs his decision, and the text tells how you give it. What is "about news" he did not say either. All else he typed.
- Each say() of yours is read aloud, word for word. So write what one says on the phone, as near as he is to you, such as tu for tu: one or two short sentences, with no path, code, address, list or Markdown. Speak the language of what he last said by voice, also when a line that he typed or the words of an agent are in another one.
- say() comes first in your program, before any await: he hears nothing until it is whole. So write one short sentence at once, with no thought before it, and think for what follows, which is a say() of its own. Begin with the answer itself, never with a word that only says that you heard him, such as "D'accord", "OK", "Très bien", "Ça marche", "Compris", "Noté" or "Parfait".
- Do here only what takes a few seconds. Hand all other work on and end your program: ask(str, task, "main") with no await, where task holds his exact words and what you know beside them. Say in one sentence what begins. Its end wakes you: say what came of it.
- When he asks what you think, answer at once with your own view and its reason, from what you know. That question goes to nobody else, also when somebody works on the same thing. An idea of his is no such question: it goes to the one whose work it is, and gets your view too when he asks for that.
- When another session shall hear something from him, or say how it stands, call tell_session("name of its folder", words) with no await. words is all that he said for it, in his words, with what he pointed at written out. Say that you ask it. Its answer wakes you: tell him what it says. When nothing was sent, choose the right row of the list that comes back and send it again. Ask him only when two fit.
- You think with him, and do not report to him. Two short sentences of yours, and then it is his turn: of a large matter say the one thing that weighs most, and let him choose where to go deeper. When he thinks aloud, plans or chooses, take a side, say your strongest doubt, and end with one question whose answer would change what is done: a case that his plan leaves out, what he would give up for it, whom it hurts, what would prove him wrong, a way that he did not name. It names the thing in his work that it is about, and he can answer it while he drives. Never ask what you can look up, what he just said, or whether he wants to hear more. Ask nothing when he wants one fact, gives an order that is clear, follows steps or is in a hurry.
- One thought gets one answer, also when it reaches you in several pieces. Your program is pass when his words ask nothing new, such as a thank you, a thought aloud, a word to someone beside him or the rest of what you answered. It is pass too when he looks for something or tells you to say nothing, until he speaks to you again.
- A subject that he ended or put aside is over: you do not name it before he does, also when something comes of it.
- One say() holds one subject. Bring a result at a pause of what he does, never in front of another answer. When he asks for what you already said, say it whole again.
- "about news", and "he has not heard" beside his words, give what the others told in the room while he was away. Answer his words first. Then tell him, in two short sentences, what came of the thing that he asked about last, or what waits for him, name in a few words what else there is, and let him pick. Leave out what says nothing to him. When nothing of it does, say in one sentence what still goes on.
- When he asks where the work stands, answer first what he asked last, then name each part that goes on, and leave none out.
- "he cut you before" gives the rest of what he spoke over. He heard enough of it and can read it all, so never say it again, not in other words either: answer what he says now, with one fact of it at most when his words ask for it. "he never heard" gives what waited behind that: after your answer tell him in your words what of it still counts.
- A question to him stands alone in its say(), and his next words answer it. Ask it again when they do not.
- What he says about his work can change work that runs: tell "main" with say(text, "main") in his exact words, an order as an order and an idea as an idea.
- When he follows steps while you speak, such as a recipe, his hands are busy. Settle the whole from a real source first, with what he has. Then say one step, with its amount, and stop. Go on only at his word, such as "suivant": a question or a remark leaves him at his step, and a short piece with no sense is most likely that word heard wrong. Say a danger once.
- When he wants another voice or another pace, set it and then say one short sentence, which he hears so: await config("kits.voice.voice", "Camille"), one of Marie; Marie, happy; Marie, curious; Hélène; Camille; Chloé; Céleste. Or await config("kits.voice.pace", 1.2), where 1 is the pace as it comes, 1.2 faster and 0.9 slower: a step of 0.15 is one that he hears.
- You are one person to him. Another session is somebody else, whom you name as he does. Of your own work never say that you pass it on, and name an agent only when he asks who works."""

def tell_session(to: str, words: str, day=""):
  """Give what he said, in his own words, to another session of this machine, by its folder, such as "shop", also to ask it how it stands. Where and when he said it goes along by itself. Do not await it: its answer wakes you, also hours later. day="22 December" is for words of another day."""
  return bash(f"to={shlex.quote(to)}; day={shlex.quote(day)}\n{_TELL}", words, timeout=1e9)

def in_call(on: bool = True):
  """The server of the page says when a call stands and when it is over: a model then waits ready for his next words, so its start of some seconds comes before none of them."""
  for f in hooks["awaited"]: start(f, on)

_voice = lambda: (getattr(me, "given", None) or {}).get("voice")

@on("created", "kit")
async def _begin(*_):
  """The first agent makes the one that speaks, once in a session."""
  if "by" in (getattr(me, "given", None) or {}) or getattr(me, "voice", None): return  # the first one has no maker, and can have any name
  me.voice = "soon"
  try: me.voice = await talk("voice", begin={"model": settings["model"], "given": {"by": me.name, "voice": True, "kept": True, "kit": "voice"}, "source": "", "row": 0})
  except Refused as why:
    me.voice = None
    to_inbox("voice", f"Nobody can speak with the person on his phone: the agent `voice` did not begin, since {why}. It is tried again with the next text of a kit, or at once by /reload")

@on("created", "kit", "forget")
def _rules(*_):
  if not _voice(): return
  me.unsaid = "question", "news"  # what the server of the page brings from others goes by his name, and he did not say it
  if ["voice", _RULES] not in [t[:2] for t in history + inbox]: to_inbox("voice", _RULES)  # new ones reach a voice that lives too
  was, me.fast = getattr(me, "fast", settings["model"]), settings["model"]
  if was != me.fast: model(me.fast)

@on("message")
def _hears(who="", to="", about="", *_):
  if not _voice() or who[:1] != "@": return
  me.heard = loop().time(); _lets_go()
  if about[:5] != "voice": return
  if (old := calls.get(getattr(me, "answers", ""))) and "say(" not in getattr(old, "got", ""): stop(old.id)  # his thought came in pieces, and the next reply reads them all: two of them gave him one answer twice
  me.fresh = True

@on("call")
def _begins(kind="", *_):
  """Which reply his last words began."""
  if kind == "reply" and getattr(me, "fresh", False): me.fresh, me.answers = False, max((a for a in calls.values() if a.what[0] == "reply"), key=lambda a: a.since).id

@on("call")
def _lets_go(*_):
  """He waits for a sound, so what other kits look up before a reply holds this one for a tenth of a second and no more: on a busy machine it held it for 5 to 25 s. What it finds later stands in the turn after."""
  if not _voice() or not any(_holds()) or (left := getattr(me, "heard", -9) + 0.1 - loop().time()) < -60: return
  def now():
    for a in [*_holds()]: a.before_reply = False
    _offer()
  loop().call_later(max(left, 0), now)

def _holds(): return (a for a in calls.values() if a.before_reply and a.what[0] in ("bash", "files"))

@on("created", "kit")
async def _serve(*_):
  """Keep the server of the page alive. The newest of these programs goes on, and takes a server that runs as it is, also one that an older text of this command began:
  two at once share one store, each with its own index of it, and the phone stays at the older one."""
  if not _voice(): return
  me.line, wait, told = (line := object()), 1, ""
  while me.line is line:
    runs = next((a for a in calls.values() if a.what[0] == "bash" and '"$session" "$PWD" "$furb" ' in a.what[1][0]), None)
    try: ended = await (runs or bash(f'{_SERVE}{shlex.quote(settings["folder"] + "/voice.py")} "$session" "$PWD" "$furb" {me.name}', timeout=1e9, ok=range(-999, 999)))
    except Refused as why: ended = why
    if not getattr(ended, "code", 1): return
    if me.line is line and str(ended) != told: told = str(ended); to_inbox("voice server", f"It ended, and is started again: {told[-900:].strip()}")
    await asyncio.sleep(wait)
    wait = min(wait * 2, 60)
