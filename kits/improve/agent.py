"""improve: change what runs under you with replace_code(), after a test_on_past() on what really happened."""

def test_on_past(text, kit="", agent=""):
  """Play the past of an agent again on another text of furb, or of a kit, in a sandbox thrown away, with no model and no command, then stir the agent as it stands. You get past and played, the events that it has and that ran; differ, how many gave other calls; first, up to three of them as [event, was, now]; and broke, why the text cannot stay, or None."""
  return call("try", text, kit, agent or me.name)

def replace_code(text, kit=""):
  """Give each agent of the session that text, in place: no program is cut. furb.source is the text of now, and kits[name].source that of a kit. A text that does not run changes nothing, and you read why."""
  return call("text", text, kit)

# What follows is in no text that you read at your start. await read("furb://kits/improve/agent.py", span()) shows it.
COMMANDS = {"test_on_past": "", "replace_code": "", "change": "/replace_code"}
