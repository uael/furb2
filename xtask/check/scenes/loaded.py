import re
WORDS = 'await kit("wishes")\nsay("Bookings are saved.")'
PLANT = '@wrap("foot")\ndef _(below): return column(text("Running kit wishes"), below)'

def loaded(w):
  """A kit that an agent loaded is loaded, also in a window that was killed and opens again: its call does not run on there."""
  w.resize(80, 40); w.until("to main +script"); w.type("Save them\r"); w.until("Bookings are saved"); w.rest(2)
  w.kill()
  one = type(w)(w.base, 80, 40); one.until("Bookings are saved"); one.rest(4)
  assert not re.search("Running|Calling", one.text()), one.text()
