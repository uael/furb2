"""backends: what draws a window decides nothing about it. A backend is each crate that uses furb-client, but for the program furb itself.

Refused in one, outside of its tests, with what to do in place of it:
- a crate of furb beside furb-client and furb-machine, a parser of JSON, and of furb-client anything but its module `face` and what an error or a list is.
- the name of a widget or of a command of the window as a whole text.
- words for a person, but for those of a fault: a menu, a title and a hint come through the border, so each backend says the same.
It prints the lines of each of these crates, since a rule of layout that hides in one shows there. The control plants one of each kind and must see it."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.backends]
# when = "commit"
# reads = ["crates/*.rs", "crates/*/Cargo.toml", "crates/furb-client/widgets", "kits/*/window.py"]
# ///
import pathlib, re, sys, tomllib

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "xtask/check"))
from lines import ships

MAY = {"furb-client", "furb-machine"}
TAKES = {"Fault", "Result", "List", "face", "text"}
TOLD = re.compile(r'\bFault(?:::at)?\(\s*(?:format!\()?\s*"|\b(?:expect|reason|unreachable!|assert\w*!)\b')  # who builds or repairs furb reads these, or a person whose window cannot open
OTHER = {("furb-tui", "input"): "the name of a function there"}  # (crate, word): why it is right

def widgets(texts):
  """The names of all widgets, which only Python knows."""
  return {name for text in texts for name in re.findall(r'@(?:widget|wrap)\("([^"]+)"', text)}

def faults(crate, needs, files, names):
  for need in needs:
    if need.startswith("furb-") and need not in MAY or need in ("serde", "serde_json"): yield f"{crate}/Cargo.toml: {need}: a backend gets pages and gives inputs, and what it needs more crosses in furb-client/src/face.rs"
  for name, text in files.items():
    own = re.split(r"(?m)^#\[cfg\(test\)\]", text)[0]
    for used in re.findall(r"\bfurb_client::(\w+|\{(?:[^{}]|\{[^{}]*\})*\})", own):
      for one in re.findall(r"\w+", re.sub(r"::\s*(\{[^{}]*\}|\w+)", "", used)):
        if one not in TAKES: yield f"{crate}/{name}: furb_client::{one}: only its module face is for a backend"
    for nth, line in enumerate(own.splitlines(), 1):
      if line.lstrip().startswith("//") or TOLD.search(line): continue
      for said in re.findall(r'"((?:[^"\\]|\\.)*)"', line):
        if (crate, said) in OTHER: continue
        if said in names: yield f"{crate}/{name}:{nth}: {said!r} names a widget: what it asks for crosses as an act of face.rs with no name of it"
        elif re.search(r"[A-Za-z]{2,} [a-z]{2,}|^[A-Z][a-z]+…?$", said): yield f"{crate}/{name}:{nth}: {said!r} speaks to a person: a widget says it, or furb-client, so each backend says the same"

def main():
  needs = {path.parent.name: [*tomllib.loads(path.read_text()).get("dependencies", {})] for path in sorted(ROOT.glob("crates/*/Cargo.toml"))}
  backends = [crate for crate, those in needs.items() if "furb-client" in those and crate != "furb"]
  names = widgets(path.read_text() for path in [*ROOT.glob("crates/furb-client/widgets/*.py"), *ROOT.glob("kits/*/window.py")])
  names -= {*re.findall(r"`(\w+)`", (ROOT / "crates/furb-client/src/face.rs").read_text())}  # what the contract of the border names crosses by it, such as a key
  files = {crate: {str(path.relative_to(ROOT / "crates" / crate)): path.read_text() for path in sorted((ROOT / "crates" / crate / "src").rglob("*.rs"))} for crate in ["furb-client", *backends]}
  if not backends or len(names) < 10: sys.exit("FAULT no backend or no widget was found")
  told = [fault for crate in backends for fault in faults(crate, needs[crate], files[crate], names)]
  planted = [("furb-config",), (), (), ()], ["", "use furb_client::{Here, face::Face};", f'if name == "{min(names)}" {{}}', 'item("Copy the text");']
  missed = [plant or "a crate of furb" for need, plant in zip(*planted) if len([*faults("planted", need, {"src/lib.rs": plant}, names)]) != 1]
  missed += ["a right backend"] * bool([*faults("planted", ["furb-client"], {"src/lib.rs": 'use furb_client::{Result, face::{Act, Face}, text};\nFault("the window needs a terminal".to_owned())\n#[cfg(test)]\nuse furb_client::Here;'}, names)])
  lines = {crate: sum(sum(ships(f"crates/{crate}/{name}", text).values()) for name, text in those.items()) for crate, those in files.items()}
  print(*(f"FAULT {one}" for one in told), *(f"FAULT not seen: {one}" for one in missed), ", ".join(f"{crate} {many} lines" for crate, many in lines.items()), *["the control is seen: a crate, a use, a widget and a word, planted"] * (not missed), sep="\n")
  return bool(told or missed)

if __name__ == "__main__": sys.exit(main())
