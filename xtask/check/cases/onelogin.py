NEEDS = ["invite"]

def onelogin(s):
  """A window that had a name of its own would have made two people of one who sits at two machines. A person is his login: all his windows speak as him, and who is here names him once."""
  import getpass, hashlib, socket
  me, key = "@" + getpass.getuser(), lambda n: f"ssh-ed25519 {hashlib.sha256(n.encode()).hexdigest()}"
  for one in "desk", "lap": law("bob comes in with" in s.gives(f"/invite bob {key(one)}"), "the second machine of a person does not come in")
  doors = [line.partition(" ssh-ed25519 ")[0] for line in (s.folder / "h/authorized_keys").read_text().splitlines()]
  law(len(doors) == 2 and len({*doors}) == 1 and doors[0].endswith("/furb' socket bob\""), "two machines of one person come in as", doors)
  def window(who):
    link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(60)
    for line in [{"login": who}] * bool(who) + [{"window": True, "view": "main", "most": 100}]: link.sendall(json.dumps(line).encode() + b"\n")
    return link, link.makefile("r")
  def hears(at, what, sought):
    for line in at[1]:
      if what in (said := json.loads(line)) and (got := sought(said)): return got
    law(False, "a window hears no", what)
  mine, his = window(""), [window("bob"), window("bob")]
  law({hears(at, "you", lambda said: said["you"]) for at in his} == {"@bob"}, "two windows of one person have other names")
  here = hears(mine, "people", lambda said: [p["name"] for p in said["people"]] if any(p["name"] == "@bob" and p["here"] for p in said["people"]) else None)
  law(sorted(here) == sorted(["@bob", me]), "who is here is told as", here)
  for n, at in enumerate(his):
    at[0].sendall(json.dumps({"key": f"w{n}", "to": "main", "say": f"from window {n}"}).encode() + b"\n")
    hears(at, "kept", lambda said: said["kept"] == f"w{n}")
  said = [one for one in s.said("message", calls=False) if "from window" in one[-1]]
  law(len(said) == 2 and said[0][1] == "@bob" and said[0][:-1] == said[1][:-1], "the log tells his windows apart:", said)
  his[0][1].close(); his[0][0].close()
  [got] = s.send({"look": "who", "people": True})
  law([p["here"] for p in got["people"] if p["name"] == "@bob"] == [True], "one of his windows closed, and he is told as", got)
  for at in mine, his[1]: at[1].close(); at[0].close()
