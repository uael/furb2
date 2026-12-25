WORDS = 'say("heard")'
PLANT = '@wrap("notices")\ndef _(below): return None\n'

KITS = "the draft that the session holds comes back by shortcuts"

def torn(w):
  """A crash of the machine cut the file of a window in half: it is set aside, and the window opens and says so once."""
  w.until("to main +script"); w.type("half a thought"); w.until("┃ half a thought"); w.rest(1.2); w.kill()
  [at] = w.session().rglob("slot.*.json"); raw = at.read_bytes(); at.write_bytes(raw[:len(raw) // 2])
  w.open(); w.until("this window lost what it kept: its file was torn"); w.until("┃ half a thought")  # the daemon had the draft too
  assert [one.read_bytes() for one in at.parent.glob("slot.*.aside*")] == [raw[:len(raw) // 2]], "the torn file is gone"
  w.type(" and more"); w.until("┃ half a thought and more"); w.rest(1.2); w.kill()
  w.open(); w.until("┃ half a thought and more"); w.rest(1); assert "was torn" not in w.text(), w.text()
