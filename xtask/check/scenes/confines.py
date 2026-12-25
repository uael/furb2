WORDS = 'say("heard")'
KIT = r"""
seen = state("seen", lines=[])
def begin(name, file, *words):
  def heard(line):
    if line: seen.lines += [f"RAN {name}"]
    elif "outside of the folder" in one.why: seen.lines += [f"REFUSED {name}"]
  one = Program(file, heard, *words)
@wrap("top")
def row(top): return column(top, text("SEEN " + ", ".join(seen.lines)))
@key("f10")
def own(): begin("own", "run.sh")
@key("f12")
def beside(): begin("beside", "../other/run.sh")
@key("f9")
def far(): begin("far", "/bin/sh", "-c", "echo '{}' | sed 's/{/{\"ran\": 1/'")
"""
PLANT = "Program.__init__ = lambda self, *words: None\n"

def confines(w):
  """A kit starts a program out of its own folder alone. All kits of a window share one sandbox, so one that nobody trusted could name another kit and any program of the machine."""
  w.until("to main +script")
  for name in "uses", "other":
    kit = w.base / "home/kits" / name; kit.mkdir(parents=True)
    (kit / "run.sh").write_text('#!/bin/sh\necho "{\\"ran\\": 1}"\n'); (kit / "run.sh").chmod(0o755)
    (kit / "window.py").write_text(KIT if name == "uses" else ""); (kit / "kit.toml").write_text(f'about = "{name}"\ndefault = true\n')
  w.until("SEEN"); w.type("\x1b[21~"); w.until("SEEN RAN own")
  for key, name in ("\x1b[24~", "beside"), ("\x1b[20~", "far"):
    w.type(key); w.until(f"RAN {name}|REFUSED {name}")
    assert f"RAN {name}" not in w.text(), "a program outside of the folder of the kit ran:\n" + w.brief()
