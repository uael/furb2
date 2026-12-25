WORDS = 'log = await write("lib.rs", "// for a door\\nfn door() {\\n  let a = 1;\\n}\\n")\nawait write(log.replace("a = 1", "a = 2"))\nsay("It is " + "done.")'
PLANT = 'LANGUAGES.pop("rs", None)\n'

def tints(w):
  """What a program wrote into a file has the inks of the language of that file below its line: a comment of Rust is one ink from its signs on, and its words another."""
  import re
  w.resize(100, 50); w.until("to main +script"); w.type("go\r"); w.until("It is done"); w.until("Done"); w.point(9, 9)
  w.press(*w.find("lib.rs")); w.until(r"1 \+ +// for a door"); w.until(r"2 \+ +fn door"); w.point(9, 9); w.rest(0.5)
  inks = {}
  for said in ("// for a door", "fn door() {"):
    y, row = next((y, row) for y, row in enumerate(w.text().split("\n"), 1) if re.search(r"\d \+ +" + re.escape(said), row))
    inks[said[:2]] = w.inks(y)[row.index(said):][:len(said)]
  assert inks["//"][0] == inks["//"][3] == inks["//"][-1] != inks["fn"][0] != inks["fn"][-1], f"the inks below the line are {inks}"
