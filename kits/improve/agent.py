"""improve: change what runs under you with change(), after a test_on_past() on what really happened."""

def test_on_past(text, kit="", agent=""):
  """Play the past of an agent again on another text of furb, or of a kit, in a sandbox thrown away, with no model and no command. You get the first calls that differ, as [event, was, now]."""
  return call("test_on_past", text, kit, agent or me.name)

def change(text, kit=""):
  """Give each agent of the session that text, in place: no program is cut. furb.source is the text of now, and kits[name] that of a kit. A text that does not run changes nothing, and you read why."""
  return call("change", text, kit)
