import tempfile

def machine(s):
  """An agent knew neither its system nor its time zone, so it wrote commands for another system and took UTC for the time of its person. Nor did it know its folder, and paid a reply for `pwd`."""
  told = lambda: [(was, now) for _, key, now, was, *_ in s.said("set", calls=False) if key == "machine"]
  s.env["TZ"] = "Asia/Tokyo"; s.again()
  s.answer(s.ask("a", "answer(1)"))
  first = told()
  law(len(first) == 2 and ", Asia/Tokyo" in first[-1][1] and first[-1][0] == first[0][1], "a person who travels to Tokyo leaves", first)
  law(os.uname().machine in first[0][1].replace("aarch64", "arm64") and first[0][0] is None, "the system is told as", first[0])
  _, _, place = first[0][1].partition(", in ")
  home = s.env.get("HOME") or os.environ["HOME"]
  law(place and os.path.realpath(home + place[1:] if place[0] == "~" else place) == os.path.realpath(s.work), "the folder of the session is told as", first[0])
  s.answer(s.ask("places", "say(f'one name: {_place(me.places[0] + \"/a/../b\", \"c\")}, {_place(me.places[1] + \"/b\", \"\")}'); answer(1)"))
  law("one name: b, ~/b" in str(s.said("say")), "a file of this folder and one of the home, by their whole paths, are named", s.said("say"))
  s.again(); s.answer(s.ask("b", "answer(1)"))
  law(told() == first, "a start that changed nothing tells it again", told())

  # A program that searched with `rg` where none stands ended there, with all that came after it.
  own = [folder for folder in (s.env.get("PATH") or os.environ["PATH"]).split(os.pathsep) if not os.path.isfile(os.path.join(folder, "rg"))]
  s.env.update(TERM="xterm", PATH=os.pathsep.join(own)); s.again(); s.answer(s.ask("c", "answer(1)"))
  law(" with no rg, Asia/Tokyo" in told()[-1][1], "a machine with no rg is told as", told()[-1])
  with tempfile.TemporaryDirectory() as folder:
    tool = os.path.join(folder, "rg")
    with open(tool, "w") as file: file.write("#!/bin/sh\n")
    os.chmod(tool, 0o755)
    s.env["PATH"] = os.pathsep.join([folder, *own]); s.again(); s.answer(s.ask("d", "answer(1)"))
    law(told()[-1][1] == told()[-2][1].replace(" with no rg", ""), "a machine that got rg is told as", told()[-1])
