"""waits: a row at the input while this folder brings what the person has not said yes to. It names each thing, says that nothing of it is in use yet, and goes once nothing waits."""
WAITS_ACTS = {"look": ("/config trust", "Shows each of them, with its file. Nothing starts."), "use": ("/config trust yes", "Takes them as they are now. A later change asks again.")}

@wrap("requests")
def waits_row(below):
  """What the folder brings, the kits first. The names give way to the two presses, and a key never takes one: what a stranger wrote starts by no enter that was meant for the input."""
  names = [w["name"] for w in sorted(me.config.get("waits", []), key=lambda w: not w["name"].startswith("kit "))]
  if not names: return below
  folder = homed(me.folder) if me.width >= 90 else ""
  if not folder or len(folder) > 30: folder = short(me.folder.rstrip("/").rpartition("/")[2] or "/", 24)
  sends = [f"After a yes {one}" for w in me.config.get("waits", []) for one in w.get("sends") or ()]
  rows = sum(-(-len(one) // max(me.width - 8, 20)) + 1 for one in sends)
  unread = rows > max(4, me.height // 4)  # what he cannot read here whole he reads by look, and says yes there
  acts = [("look", "accent", "waits look"), *[("   ", ""), ("use them", "accent", "waits use")] * (not unread), ("  ", "")] if me.may == "command" else []
  still = "   not in use yet" if me.width >= 90 else ""
  room_, n = me.width - 6 - len(f"{folder} brings {still}") - sum(len(p[0]) for p in acts), len(names)
  while n > 1 and len(", ".join(names[:n])) + 5 * (n < len(names)) > room_: n -= 1
  said = short(", ".join(names[:n]), max(room_ - 5 * (n < len(names)), 12)) + (f", …+{len(names) - n}" if n < len(names) else "")
  if unread: told = [text((f"{len(sends)} of your keys would go to addresses of this folder: look shows each whole" if len(sends) > 1 else "A key of yours would go to a long address of this folder: look shows it whole", "warn"), lead=("    ", ""))]
  else: told = [text((one[:cut_], "dim"), one[cut_:], lead=("    ", "")) for one in sends for cut_ in [(re.search(r" (?:goes|can go) to ", one) or re.search("$", one)).end()]]
  return column(below, "", *told, text((f"{folder} brings ", "warn"), said, (still, "dim"), lead=("  ? ", "warn"), right=["  ", *acts], cut=True))

@click("waits")
def _(what): send(command=WAITS_ACTS[what][0], to=view.agent)
@tip("waits")
def _(what): return [(WAITS_ACTS[what][1], "")]
