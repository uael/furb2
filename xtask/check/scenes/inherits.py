import os, signal, struct, subprocess
WORDS = 'say("heard")'
PLANT = '@wrap("sent elsewhere")\ndef _(those): return None\n'

def inherits(w):
  """What he sent in the other sessions of a project comes back in a new one, by the arrows with the name of its session, as the grey rest and after a kill. Nothing comes of another project, of a session that he removed, or of a line with a key in it, and what he sends there himself comes first."""
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  w.until("to main +script"); w.type("Paint nothing\r"); w.until("heard")
  shop, tree, blue = w.base / "shop", w.base / "shop/.git/worktrees/two", w.base / "two"
  tree.mkdir(parents=True); (shop / ".git/HEAD").write_text("ref: refs/heads/red\n"); (tree / "HEAD").write_text("ref: refs/heads/blue\n"); (tree / "commondir").write_text("../..\n")
  blue.mkdir(); (blue / ".git").write_text(f"gitdir: {tree}\n")
  def says(folder, name, *said):
    furb("sessions", "rename", id := furb("sessions", "new", str(folder)), name)
    for one in said: furb("--in", id, "say", one)
    return id
  says(shop, "Red", "Paint the door\ntwice", "use sk-abcdefghij1234567890"); says(blue, "Blue", "Saw the wood"); gone = says(shop, "Gone", "Paint it black")
  own = w.base / "home/sessions" / gone; os.kill(struct.unpack("<I", (own / "lock").read_bytes()[:4])[0], signal.SIGKILL); own.rename(w.base / "removed")  # as a removal does, with no trash of this machine
  new = type(w)(w.base, 66, 45, words=("--in", says(shop, "New")))
  new.until("to main +script"); new.rest(2)
  new.type("\x1b[A"); new.until("┃ Saw the wood"); new.until("1 of 2  from Blue"); new.shown("inherits")
  new.type("\x1b[A"); new.until("┃ Paint the door"); new.until("2 of 2  from Red"); new.type("\x1b[A"); new.rest(0.5); new.until("2 of 2  from Red")
  new.type("\x1b"); new.until(r"(?s)\A(?!.*of 2)"); new.type("pai"); new.until("→ accept"); new.shown("inherits_rest")
  new.type("\x15Sand the door\r"); new.until("heard"); new.type("\x1b[A"); new.until("1 of 3"); assert "from" not in new.text(), new.text()
  new.type("\x1b[A"); new.until("2 of 3  from Blue"); new.rest(1.5); new.kill(); new.open(); new.until("2 of 3  from Blue"); new.rest(4); new.type("\x1b[A"); new.until("3 of 3  from Red"); new.kill()
