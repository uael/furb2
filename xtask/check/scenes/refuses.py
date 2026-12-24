WORDS = 'say("heard")'
PLANT = '@on("note")\ndef raw(said): notices.clear()\n'

def refuses(w):
  """A disk that takes nothing for a while ends no window: he reads why, writes and sends on, and the draft stands there once the disk takes it. The window closed, and what he had typed was gone."""
  w.until("to main +script"); w.type("one"); w.until("┃ one"); folder = w.session()
  try:
    folder.chmod(0o555)
    w.type(" two"); w.until("is not kept until the disk\\s+takes it"); w.type(" three"); w.until("┃ one two three")
    w.type("\r"); w.until("heard"); w.type("a later thought"); w.until("┃ a later thought")
    w.rest(1.5); assert "a later thought" in w.text(), "the window did not go on:\n" + w.brief()
  finally: folder.chmod(0o755)
  assert w.said() == ["one two three"], w.said()
  while not any(b"a later thought" in at.read_bytes() for at in folder.glob("window.*.json")): w.read(0.05)  # the bound of the check ends it
  w.kill(); w.open(); w.until("┃ a later thought")
