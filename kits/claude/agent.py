"""claude: the models of Claude."""

# What follows is in no text that you read at your start. await read("furb:kits/claude/agent.py", span()) shows it.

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
    to_inbox("claude", f"{error} {settings['fallback']} goes on in its place until then.")
    _take(settings["fallback"])
