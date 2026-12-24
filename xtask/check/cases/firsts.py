def firsts(s):
  """A person who had set a model and an effort in another program began with the default of furb, also with one that could not answer when only the other one was signed in, and his first words went to it."""
  import shutil
  home = s.folder / "h"; mine = home / "furb.toml"
  last, log = [], s.folder / "daemon.log"
  def kits(slow=0, **said):
    """Each is a provider: what its program had set and when, and why it cannot answer. Slow is how long each word of it takes."""
    last[:] = slow, said
    s.end()
    for old in "kits", "sessions": shutil.rmtree(home / old, ignore_errors=True)
    mine.unlink(missing_ok=True)
    for name, (first, why) in said.items():
      folder = home / "kits" / name; folder.mkdir(parents=True); program = folder / "it.py"
      (folder / "kit.toml").write_text(f'about = "One."\ndefault = true\n[provider]\nmodels = ["{name}", "{name}-*"]\nprogram = "it.py"\nwho = true\nfirst = true\nefforts = {{ "*" = ["low", "high"] }}\n')
      who = {model: {"why": why} if why else {"who": "you"} for model in (name, f"{name}-*")}
      program.write_text(f"#!/usr/bin/env python3\nimport json, sys, time\nif sys.argv[1:]: time.sleep({slow})\nprint(json.dumps({{'who': {who!r}, 'first': {first!r}}}.get(sys.argv[1]) if sys.argv[1:] else {{'done': {{'used': 1}}}}))\n")
      program.chmod(0o755)
  def holds(want, what, told=""):
    """His words come as soon as the door is open, and the first model that is asked is judged."""
    for _ in range(5):
      was = len(log.read_bytes()) if log.exists() else 0
      s.start(); s.until("the door", 60, s.say).close()
      asked = s.until("the first ask of a model", 60, lambda: s.rows("select said from entry where said like '[\"reply\"%'"))
      # On a machine so busy that quick programs take the 5 s of a hanging one, the round says nothing.
      if last[0] > 5 or b"no program said it" not in log.read_bytes()[was:]: break
      kits(last[0], **last[1])
    else: law(False, "quick programs took over 5 s in five rounds, so this proves nothing")
    law({json.loads(said)[2] for said, in asked} == {want}, "the first words go to", want, "for", what, [said[:60] for said, in asked])
    said = mine.read_text() if mine.exists() else ""
    law(told in said if told else not said, what, "is", said)
  one = lambda name, at, effort="/high": {"model": f"{name}-big{effort}", "at": at, "of": f"The {name}"}
  kits(0.5, aa=(one("aa", 5), ""), bb=(one("bb", 9), ""))
  holds("bb-big/high", "the model of the program that he used last", 'model = "bb-big/high"  # as in The bb')
  kits(aa=(one("aa", 5, ""), ""), bb=(one("bb", 9), "nobody is signed in"))
  holds("aa-big", "the model of the only program that can answer", 'model = "aa-big"  # as in The aa')
  kits(aa=({"model": None, "at": 9, "of": "The aa"}, ""), bb=(one("bb", 5), ""))
  holds("sonnet", "the default, which he left to the program that he used last")
  kits(30, bb=(one("bb", 9), ""))
  holds("sonnet", "the default, since a program hangs")
  kits(bb=(one("bb", 9), "")); mine.write_text("memory = 40\n")
  holds("sonnet", "the file that he has", "memory = 40\n")
  law(mine.read_text() == "memory = 40\n", "a file of his own became", mine.read_text())
