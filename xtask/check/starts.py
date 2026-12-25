"""starts: how much runs in furb for somebody who turned nothing on?

At most 20 kits do, and each says behind its `default = true` why, in one of three ways: `broken without it: ..` for what furb cannot do its work without,
`others have it: ..` with two or more of the harnesses in OTHERS, or `repairs furb: ..` for the one that gets a person out of a furb that does not run.
What is neither is off, and /kits offers it. One more kit from the start takes the place of another one.

  python3 xtask/check/starts.py     each kit, with a planted fault for each law"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.starts]
# when = "commit"
# reads = ["kits/*/kit.toml"]
# ///
import pathlib, re, sys, tomllib

ROOT, MOST = pathlib.Path(__file__).resolve().parents[2], 20
OTHERS = "Claude Code", "Codex", "Pi", "opencode"

def why(text):
  """What is wrong with the reason of a kit that is on from the start, or nothing."""
  said = re.search(r"(?m)^default = true(?:  # (.*))?$", text.partition("\n[")[0])
  kind, _, words = ((said and said[1]) or "").partition(": ")
  if kind == "others have it" and sum(one in words for one in OTHERS) < 2: return f"names less than two of {', '.join(OTHERS)}"
  return "" if kind in ("broken without it", "others have it", "repairs furb") and words.strip() else "does not say why it is on from the start"

def faults(kits):
  on = {name: text for name, text in kits.items() if tomllib.loads(text).get("default", True)}
  return [f"FAULT kits/{name}/kit.toml {bad}. The head of xtask/check/starts.py says how" for name, text in on.items() if (bad := why(text))] + [
    f"FAULT {len(on)} kits are on from the start, and {MOST} may be: {', '.join(sorted(on))}"] * (len(on) > MOST), len(on)

def main():
  kits = {path.parent.name: path.read_text() for path in sorted(ROOT.glob("kits/*/kit.toml"))}
  bad, on = faults(kits)
  good = {f"k{n}": 'title = "K"\ndefault = true  # others have it: Claude Code, Codex\n' for n in range(MOST)}
  seen = {"a kit too many": good | {"more": good["k0"]}, "no reason": good | {"k0": "default = true\n"}, "a kit that says nothing of it": good | {"k0": 'title = "K"\n'}, "one harness alone": good | {"k0": "default = true  # others have it: Pi\n"},
    "a reason with no words": good | {"k0": "default = true  # repairs furb: \n"}, "the default of a setting for that of the kit": good | {"k0": 'title = "K"\n[settings.a]\ndefault = true  # repairs furb: it\n'}}
  bad += [f"NOT SEEN {law}" for law, those in seen.items() if len(faults(those)[0]) != 1]
  bad += ["NOT SEEN what is right"] * bool(faults(good | {"off": "default = false\n"})[0])
  print(*bad, f"{len(kits)} kits, {on} on from the start, {len(seen)} planted, {len(bad)} faults", sep="\n")
  return bool(bad)

if __name__ == "__main__": sys.exit(main())
