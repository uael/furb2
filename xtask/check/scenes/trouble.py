WORDS = 'say("heard")'
PLANT = '@wrap("requests")\ndef raw(below): return text("Traceback (most recent call last)") if halted or me.config["wrong"] else below\n'

def trouble(w):
  """What is wrong with the settings, the engine or the window stands on the first screen: what failed, where, and what helps, and one quiet line says when it goes again."""
  import shutil, sys
  main = sys.modules["__main__"]
  def beside(change=None):
    """A window on a session of its own, whose furb has one file with a fault in it."""
    base = main.stage("trouble"); root = base / "root"; root.mkdir()
    if (planted := w.base / "home/kits/zz").exists(): shutil.copytree(planted, base / "home/kits/zz")
    for part in "crates/furb-agent/text", "crates/furb-agent/interpreter", "crates/furb-window/widgets", "kits": shutil.copytree(main.ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__"))
    at = root / change; at.write_text(at.read_text() + "\nraise ValueError('INSIDE')\n")
    return main.Window(base, env={"FURB_ROOT": str(root)}), at
  w.until("to main +script"); at = w.base / "home/furb.toml"; good = at.read_text()
  at.write_text(good + "model = = 3\n"); last = len(good.splitlines()) + 1; w.until(f"Could not read furb.toml, line {last}"); w.until(f"home/furb.toml:{last}")
  assert "What shall we do" in w.text(), "this is no first screen, so it proves nothing"
  def inks(x, y): return w.screen.buffer[y - 1][x - 1]
  for wide in 40, 66:  # the whole sentence is one press, and each word of it lights, also where it goes on in a second row
    w.resize(wide, 40); w.rest(1.5); rows = w.text().split("\n"); first = next(n for n, row in enumerate(rows) if "Fix this" in row)
    for word in "Fix", "to load", "again":
      y = first + (word not in rows[first]); at_ = rows[y].index(word) + 1, y + 1
      w.point(2, 1); w.rest(0.5); was = inks(*at_); w.point(*at_); w.rest(0.7)
      assert inks(*at_) != was, f"{word} takes a press at {wide} columns and does not light"
  at.write_text(good); w.press(*w.find("click here to load it again")); w.until(r"furb\.toml can be read again after [\d.]+s\. What was wrong: "); assert "Could not read" not in w.text(), w.text()
  one, _ = beside("crates/furb-agent/text/engine.py")
  try:
    one.until("cannot go on: ValueError: INSIDE"); one.until("furb rollback")
    assert "Traceback" not in one.text(), "the trace stands there unasked"
    one.press(*one.find("all of it")); one.until("Traceback")
  finally: one.over()
  one, at = beside("crates/furb-window/widgets/widgets.py")
  try:
    one.until("cannot show this session: ValueError: INSIDE at line \\d+ of widgets.py"); one.until("furb rollback")
    at.write_text(at.read_text().replace("\nraise ValueError('INSIDE')\n", "")); one.open(); one.until("to main +script")
  finally: one.over()
