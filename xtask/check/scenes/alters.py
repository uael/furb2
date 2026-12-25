WORDS = """here = (await bash("pwd")).strip()
first = await write("net.txt", "one\\ntwo\\nthree\\n")
await write((await write(first.replace("two\\n", ""))).replace("three", "two\\nthree"))
for n in range(60): await write(f"src/part{n:02}.py" if n % 2 else f"{here}/src/part{n:02}.py", "x = 1\\n")
say("It is " + "done")"""
PLANT = '@wheel("altered")\ndef _(rows): pass\n'

def alters(w):
  """The files that changed fill the free rows of the side, each by its path in the folder of the session, and the wheel brings the last of many. A line that was taken out and brought back counts once."""
  w.resize(150, 44); w.until("to main +script"); w.type("go\r"); w.until("(?m)^ +It is done"); w.until("Changed +61 files"); w.press(*w.find("Changed +61 files")); w.until("(?m) src/part59.py"); w.until("↓ [0-9]+ more")
  assert w.text().count("src/part") > 12, "free rows of the side stand empty:\n" + w.text()
  x, y = w.find("↓ [0-9]+ more"); w.type(f"\x1b[<65;{x};{y}M" * 30); w.until("(?m) src/part00.py"); w.until(r"(?m)net\.txt +\+3 *$")
