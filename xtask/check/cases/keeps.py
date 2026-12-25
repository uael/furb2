def keeps(s):
  """What the owner began to write stood in one window alone. Now his next one has it, no window writes over what it did not read, and it is over once a log holds its message, also after a kill between the two."""
  import socket
  class Window:
    def __init__(self, *first):
      self.link, self.all = socket.socket(socket.AF_UNIX), []
      self.link.settimeout(30); self.link.connect(str(s.place / "socket")); self.lines = self.link.makefile()
      self.say(*first, {"entries": {}})
    def say(self, *lines): self.link.sendall("".join(json.dumps(one) + "\n" for one in lines).encode())
    def until(self, *words):
      while True:
        self.all.append(got := json.loads(self.lines.readline()))
        if got.keys() & {*words}: return got
    def keep(self, key, value, was=0, name="draft", **more):
      """What it hears of kept things up to its answer."""
      n = len(self.all); self.say({"key": key, "keep": name, "value": value, "was": was, **more}); self.until("kept", "refused")
      return [one for one in self.all[n:] if one.keys() & {"keeps", "kept", "refused"}]
  rows = lambda: s.rows("select max(row) from entry")[0][0]
  file = s.place / "keeps.json"
  one, two = Window(), Window()
  for window in one, two: law((got := window.until("keeps", "entry", "past")) == {"keeps": {}}, "before the first entry a client hears", got)

  s.rest(); stood, look = rows(), {"text": "look é", "at": 1.5}
  [got] = one.keep("a1", look, until="m1"); first = got["is"]
  law(got == {"kept": "a1", "is": first} and first > 0 and json.loads(file.read_text())["draft"]["value"] == look, "a draft is kept as", got, "and the file has", file.read_text())
  law((got := two.until("keeps")) == {"keeps": {"draft": {"value": look, "is": first, "until": "m1"}}}, "the other window hears", got)
  law((got := one.keep("a2", look, until="m1")) == [{"kept": "a2", "is": first}], "the same said again:", got)
  got = two.keep("b1", {"text": "mine"})
  law(got[0] == {"keeps": {"draft": {"value": look, "is": first, "until": "m1"}}} and got[1]["refused"] == "b1" and len(got) == 2, "who writes over what he did not read hears", got)
  [got] = two.keep("b2", {"text": "look at"}, first, until="m1")
  law(got["is"] > first and one.until("keeps")["keeps"]["draft"]["is"] == got["is"], "the next one is kept as", got)
  [got] = one.keep("a3", ["words"], name="aside"); aside = {"value": ["words"], "is": got["is"], "until": None}; two.until("keeps")
  law(rows() == stood, "a draft made a row:", stood, rows())

  two.say({"key": "m1", "to": "main", "say": "look at"})
  law((got := one.until("keeps")) == {"keeps": {"draft": None}}, "once the message stands in a log the other window hears", got)
  law("refused" in (got := one.keep("a4", {"text": "late"}, until="m1"))[-1], "a draft whose message was sent:", got)
  [got] = one.keep("a5", {"text": "next"}, until="m2"); law(got["is"] > aside["is"], "a number after a drop:", got)
  while two.until("keeps")["keeps"]["draft"] != {"value": {"text": "next"}, "is": got["is"], "until": "m2"}: pass
  law((got := one.keep("a6", None, got["is"])) == [{"kept": "a6", "is": 0}] and (got := two.until("keeps")) == {"keeps": {"draft": None}}, "a drop:", got)

  # A kill after the log held the message and before the draft went.
  [got] = one.keep("a7", {"text": "sent"}, until="m3"); before = file.read_bytes()
  s.send({"key": "m3", "to": "main", "say": "sent"}); s.until("the draft gone", 20, lambda: json.loads(file.read_text())["draft"]["value"] is None)
  s.end(); file.write_bytes(before); s.begin_again()
  three = Window()
  law((got := three.until("keeps", "entry")) == {"keeps": {"aside": aside}}, "after a kill between the message and the draft a window hears", got)
  law((now := three.keep("c1", {"text": "new"}))[0]["is"] > got["keeps"]["aside"]["is"], "a number after a restart:", now)

  s.allow("bob", "command"); bob = Window({"login": "bob"}); bob.until("entry", "past"); bob.say({"key": "g1", "to": "main", "say": "hi"}); bob.until("kept")
  law("only @" in (got := bob.keep("g2", 1))[-1].get("why", "") and not [one for one in bob.all if "keeps" in one], "a guest hears", got, bob.all[:3])
  law("by" in (got := three.keep("c2", 1, by="main@7f49a9f82298"))[-1].get("why", ""), "a draft of an agent:", got)
  law("1 MiB" in (got := three.keep("c3", "x" * (1 << 20)))[-1].get("why", ""), "a draft that is too long:", str(got)[:300])
