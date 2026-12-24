def nopython(s):
  """On a machine with no python3 a message ended three times in `env: python3: No such file or directory`, and then in a question that nobody new understands."""
  import pathlib, sys
  script, bin = s.folder / "h/kits/scripted/script.py", s.folder / "bin"
  def runs_on(name): script.write_text(f"#!/usr/bin/env {name}\n" + script.read_text().split("\n", 1)[1])
  (s.folder / "h/kits/scripted/words").write_text("answer(7)"); runs_on("python3"); bin.mkdir()
  for one in (one for folder in ("/usr/bin", "/bin", "/usr/sbin", "/sbin") for one in pathlib.Path(folder).iterdir()):
    if not one.name.startswith("python") and not (bin / one.name).is_symlink(): (bin / one.name).symlink_to(one)
  s.end(); s.env["PATH"] = str(bin); s.begin_again()
  def told(count, *words):
    """People read so many words up to now, and the last ones say what is missing."""
    asks = lambda: [said for said in s.said("ask") if said[2][:1] == "@"]
    s.until(f"word {count} to people", 60, lambda: len(asks()) >= count); [*_, (_, _, _, _, text, how)] = asks()
    law(len(asks()) == count and how and how[0].get("state") == "stuck" and "env:" not in text and all(word in text for word in words), "people read", text, how)
  first = s.ask("a"); told(1, "without `python3`", "Install it", "`xcode-select --install`", "in 3.9 or newer", "goes on by itself")
  law(len(s.said("reply")) == 1, "the same was tried again", len(s.said("reply")), "times")
  s.again(); (bin / "python3").symlink_to(sys.executable)
  law(s.answer(first, most=60) == 7, "once python3 is there the message gets no answer")
  runs_on("nosuch"); second = s.ask("b"); told(2, "`nosuch`", "goes on by itself"); (bin / "nosuch").symlink_to(sys.executable)
  law(s.answer(second, most=60) == 7, "once the program is there the message gets no answer")
  asks = [call for call in s.calls() if call[1].startswith("ask")]; law(not asks, "once all went on there still stands", asks)
