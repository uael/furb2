NEEDS = ["invite"]

def lookers(s):
  """A second window, a second person or one who only looks could have shut out the others, or heard another order. All of them hear one session, and who may only look changes nothing."""
  import getpass, hashlib, re, socket
  me, key = "@" + getpass.getuser(), lambda n: f"ssh-ed25519 {hashlib.sha256(n.encode()).hexdigest()}"
  law("bob comes in" in s.gives(f"/invite bob {key('bob')}") and "eve comes in" in s.gives(f"/invite eve {key('eve')} may=read"), "a guest does not come in")
  def window(who):
    link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(60)
    for line in [{"login": who}] * bool(who) + [{"entries": {}, "window": True}]: link.sendall(json.dumps(line).encode() + b"\n")
    return link, link.makefile("r")
  who = ["", "", "bob", "bob", "eve", "eve"]
  open_ = [window(one) for one in who]
  def says(n, at):
    at[0].sendall(json.dumps({"key": f"w{n}", "to": "main", "say": f"word {n}"}).encode() + b"\n")
  for n, at in enumerate(open_): says(n, at)
  # Each has a link of its own, so the ask after them could get its row before one of these words.
  s.until("the four words", 20, lambda: s.rows("select count(*) from entry where kind = 'message' and said like '%\"word _\"%'")[0][0] == 4)
  s.answer(s.ask("end", "answer(1)"))
  heard, refused = [], []
  for n, (_, lines) in enumerate(open_):
    mine, told = [], None
    for line in lines:
      said = json.loads(line)
      if said.get("refused") == f"w{n}": told = said["why"]
      e = said.get("entry") or {}
      if (e.get("said") or [""])[0] == "message" and re.search(r'"word \d"', json.dumps(e)): mine.append((e.get("row"), json.dumps(e, sort_keys=True)))
      if '"end"' in line and "answer(1)" not in line and len(mine) >= 4 or "ask" in json.dumps(e) and "answer(1)" in line: break
    heard.append(mine); refused.append(told)
  law([bool(why) for why in refused] == [False] * 4 + [True] * 2, "who only looks spoke:", refused)
  law(all(len(one) == 4 for one in heard) and all(one == heard[0] for one in heard), "the windows hear", heard)
  [got] = s.send({"look": "who", "people": True})
  law(sorted(p["name"] for p in got["people"] if p["here"]) == sorted([me, "@bob", "@eve"]), "who is here is told as", got)
  # Who closes one of his windows is still here in the other one, and each client hears of it.
  shown = lambda: {p["name"]: p["windows"] for p in s.send({"look": "who", "people": True})[0]["people"]}
  law([shown()[name] for name in ("@bob", "@eve")] == [2, 2], "the windows of each are", shown())
  link, lines = open_.pop(2); lines.close(); link.close()
  s.until("bob with one window", 20, lambda: shown()["@bob"] == 1)
  for link, lines in open_: lines.close(); link.close()
