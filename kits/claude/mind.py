"""claude: the models of Claude."""

# What follows is in no text that you read at your start. await read("furb:kits/claude/mind.py", span()) shows it.

@on("done")
def _full(id, value=None, error=None):
  """At the limit of every account the model of the setting `fallback` goes on, and the one before comes back with the first event after the reset."""
  now, back = loop().time(), getattr(me, "back", None)
  if back and me.model != settings.get("fallback"): me.back = None  # somebody took another model since
  elif back and now > back[1]:
    me.back = None
    _take(back[0])
  elif not back and settings.get("fallback") and error and (end := re.search(r"^limit: .*\[(\d+)\]\s*$", error, re.S)):
    me.back = me.model, float(end[1])
    say("claude", f"{error} {settings['fallback']} goes on in its place until then.")
    _take(settings["fallback"])

@on("kit")
def _other(name, *_):
  """Who may answer changed, so what waits for those before is asked again at once, and the model that gave way comes back."""
  if name != __name__: return
  who, me.claude = getattr(me, "claude", None), [settings.get(k) for k in ("fallback", "accounts", "credits")]
  if who in (None, me.claude): return
  if (back := getattr(me, "back", None)) and me.model == who[0]:
    me.back = None
    _take(back[0])
  elif re.match("claude-|haiku|sonnet|opus|fable", me.model):
    for a in [a for a in acts.values() if a.id.startswith("reply")]:
      if a.by: a.by.news = True
      a.cancel()
