"""improve: change what runs under you with change(), after a trial() on what really happened."""

def trial(text, kit="", mind=""):
  """Play the past of a mind again on another text of furb, or of a kit, in a heap thrown away, with no model and no command. You get the first acts that differ, as [event, was, now]."""
  return act("trial", text, kit, mind or me.name)

def change(text, kit=""):
  """Give each mind of the session that text, in place: no program is cut. furb.source is the text of now, and kits[name] that of a kit. A text that does not run changes nothing, and you read why."""
  return act("change", text, kit)
