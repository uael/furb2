import json
WORDS = 'say("heard")'
PLANT = '@wrap("notices")\ndef _(below): return None\n'

def otherform(w):
  """The file of a window that another build of furb wrote in a form which this one did not know stopped each window of that session."""
  w.until("to main +script"); w.type("half"); w.until("[┃▕] half")
  forms = ("slot", lambda all: [[], *all[1:]]), ("slot", lambda all: [{**all[0], "view": []}, *all[1:]]), ("window", lambda all: all)  # the last one is what stood in a live session
  for n, (kind, form) in enumerate(forms, 1):
    w.type(f" {n}"); w.until(rf"half.* {n}\b"); w.rest(1.2); w.kill()
    [at] = w.session().rglob("slot.*.json"); text = json.dumps(form(json.loads(at.read_bytes()[1 << 16:]))).encode()
    to = at.with_name(at.name.replace("slot", kind)); w.rest(0.1); to.write_bytes((b"furb %s 1 %012d\n" % (kind.encode(), len(text) + (1 << 16) - len(kind) - 21)).ljust(1 << 16, b"\0") + text)  # its head tells the bytes behind that
    w.open(); w.until("this window lost what it kept"); w.until("[┃▕] half")  # the daemon had the draft too
    assert len([*at.parent.glob("*.aside*")]) == n, "the file of another form is gone"
  apart = w.base / "apart"; apart.mkdir(); his = sorted(one.name for one in w.session().iterdir())
  looks = type(w)(w.base, env={"FURB_SLOTS": str(apart)}); looks.until("to main +script")
  try: looks.type("mine"); looks.until("mine"); looks.rest(1.2); assert [*apart.glob("slot.*.json")], "it keeps nothing"
  finally: looks.kill()
  assert sorted(one.name for one in w.session().iterdir()) == his, "one that only looks left a file beside those of the person"
