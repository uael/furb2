"""outside: does furb still have each name that a kit in a repository of its own takes from it, and each word of the lines that its program and the session write?

A kit that left furb is played there, and not here. So outside.toml keeps what each one uses: the names of an agent, of the window and of `me`, with the
words that each took on the day when it left, the settings of other kits that it reads, and for a program that connects to the session the words of its lines, which
the contract of furb-protocol names. One that is gone, or takes other words, is a fault here, with the kits that lose it.
Give them another way first, raise the version in crates/furb/Cargo.toml, say in their kit.toml which furb they need, and write their lines anew.

  python3 xtask/check/outside.py                     each line, with a planted fault for each law
  python3 xtask/check/outside.py --leaves FOLDER ..  write the lines of these kits, from their code. A private name is refused"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.outside]
# when = "change"
# reads = ["crates/furb-agent/text/engine.py", "crates/furb-agent/text/*.py", "crates/furb-client/widgets/*.py", "kits/*/kit.toml", "crates/furb-protocol/src/lib.rs", "xtask/check/outside.toml"]
# ///
import ast, builtins, json, pathlib, re, symtable, sys, tomllib

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIST = pathlib.Path(__file__).with_suffix(".toml")
SIDES = {"agent": "crates/furb-agent/text/engine.py", "window": "crates/furb-client/widgets/window.py"}
LINES, MORE = "crates/furb-protocol/src/lib.rs", {"settings": "another kit", "socket": "the lines of a session"}  # what is a mere word, each with where it stands
OWN = {"agent": {"settings", "print"}, "window": {"loop"}}  # what each kit gets from the program that runs it, bound by no line of these files

def words(n):
  """What a def takes: `line`, `*words`, `made=` for one that goes by its name alone."""
  x, more = n.args, lambda sign, a: [sign + a.arg] if a else []
  return " ".join([a.arg for a in [*x.posonlyargs, *x.args]] + more("*", x.vararg) + [f"{a.arg}=" for a in x.kwonlyargs] + more("**", x.kwarg))

def bound(text):
  """The names at the top of a file, each with its words, or `any` where it is no def. Those of `me` stand as `me.now`."""
  got = {}
  for n in (tree := ast.parse(text)).body:
    match n:
      case ast.FunctionDef() | ast.AsyncFunctionDef(): got[n.name] = words(n)
      case ast.ClassDef(): got[n.name] = "any"
      case ast.Import() | ast.ImportFrom(): got.update({(a.asname or a.name).split(".")[0]: "any" for a in n.names})
      case ast.Assign() | ast.AnnAssign():
        got.update({t.id: "any" for to in getattr(n, "targets", None) or [n.target] for t in ast.walk(to) if isinstance(t, ast.Name)})
  for n in ast.walk(tree):
    if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "me" and isinstance(n.ctx, ast.Store): got[f"me.{n.attr}"] = "any"
    if isinstance(n, ast.Call) and [getattr(one, "id", "") for one in (n.func, *n.args[:1])] == ["getattr", "me"] and isinstance(n.args[1], ast.Constant): got[f"me.{n.args[1].value}"] = "any"  # what a kit sets for furb to read
    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "me" for t in n.targets) and isinstance(n.value, ast.Call): got.update({f"me.{k.arg}": "any" for k in n.value.keywords if k.arg})
  return got

def takes(text):
  """The names that a program of a kit takes and does not bind itself."""
  tree, top = ast.parse(text), symtable.symtable(text, "kit", "exec")
  def scopes(at): return [at, *(one for inner in at.get_children() for one in scopes(inner))]
  own = {one.get_name() for one in top.get_symbols() if one.is_assigned() or one.is_imported()} | {*dir(builtins)} - {"print"}
  uses = {one.get_name() for at in scopes(top) for one in at.get_symbols() if one.is_referenced() and (at is top or one.is_global())}
  sets = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "me" and isinstance(n.ctx, ast.Store)}
  reads = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "me" and isinstance(n.ctx, ast.Load)}
  return uses - own, reads, sets

def still(was, now):
  """Whether each call that fitted the older words fits the ones of now."""
  if was == "any" or now == "any": return was == now or was == "any"
  was, now = was.split(), now.split()
  order, first = [w for w in was if w[-1] != "=" and w[0] != "*"], [w for w in now if w[-1] != "=" and w[0] != "*"]
  return first[:len(order)] == order and all(w in now or w[:-1] in now for w in was if w[-1] == "=") and all(any(n[:1 + (w[1] == "*")] == w[:1 + (w[1] == "*")] for n in now) for w in was if w[0] == "*")

def settings(root):
  return {f"kits.{path.parent.name}.{key}" for path in root.glob("kits/*/kit.toml") for key in ("on", *tomllib.loads(path.read_text()).get("settings", {}))}

def contract(text):
  """The words of the lines of a session, as the head of its contract writes them."""
  return {*re.findall(r'"(\w+)":', "\n".join(row for row in text.splitlines() if row.startswith("//!")))}

def lines(text):
  """The words that a program reads in a line by `case {"open": ..}`, and those that it says by a def that takes `**line`."""
  tree = ast.parse(text)
  says = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef) and n.args.kwarg and n.args.kwarg.arg == "line"}
  read = {key.value for n in ast.walk(tree) if isinstance(n, ast.MatchMapping) for key in n.keys if isinstance(key, ast.Constant)}
  return read | {k.arg for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) in says for k in n.keywords if k.arg}

def faults(those, sides, keys):
  """What a kit outside lost, a line for each, with all kits that use it."""
  lost = {}
  for kit, has in those.items():
    for side, names in has.items():
      for name, was in names.items():
        now = ("any" if name in keys[side] else None) if side in MORE else sides[side].get(name)
        if now is None: lost.setdefault(f"{name} of {MORE.get(side, 'the ' + side)} is gone", []).append(kit)
        elif not still(was, now): lost.setdefault(f"{name}({was}) of the {side} takes ({now}) now", []).append(kit)
  return [f"FAULT {what}, and these kits outside use it: {', '.join(kits)}. The head of xtask/check/outside.py says what to do" for what, kits in lost.items()]

def leaves(folder, sides, keys):
  """The lines of one kit. What furb binds under a private name is no door."""
  got, shut = {}, []
  for side in SIDES:
    if not (path := folder / f"{side}.py").exists(): continue
    uses, reads, sets = takes(path.read_text())
    names = {name: sides[side][name] for name in sorted(uses) if name in sides[side] and name not in OWN[side]}
    shut += [f"{folder.name}/{side}.py takes {name}, which nothing in {SIDES[side]} binds" for name in sorted(uses - {*sides[side]} - OWN[side])]
    names |= {f"me.{name}": "any" for name in sorted(reads | sets) if f"me.{name}" in sides[side]}
    shut += [f"{folder.name}/{side}.py takes {name}, which is private to furb" for name in names if name.removeprefix("me.")[0] == "_"]
    got[side] = names
  said = "\n".join(path.read_text() for path in sorted(folder.glob("*.py")) if path.name not in ("check.py", "try.py"))
  got["settings"] = dict.fromkeys(sorted({key for key in re.findall(r"kits\.[a-z_]+\.[a-z_]+", said) if key in keys["settings"] and key.split(".")[1] != folder.name}), "any")
  got["socket"] = {}
  for path in sorted(folder.glob("*.py")):
    if path.name not in ("check.py", "try.py") and "open_unix_connection" in (text := path.read_text()):
      got["socket"] |= dict.fromkeys(sorted(lines(text)), "any")
      shut += [f"{folder.name}/{path.name} takes {name} of a line, which {LINES} does not name" for name in sorted(lines(text) - keys["socket"])]
  return got, shut

def written(those):
  rows = []
  for kit, has in sorted(those.items()):
    for side in (*SIDES, *MORE):
      if has.get(side): rows += [f"[{kit}.{side}]", *(f"{json.dumps(name) if '.' in name else name} = {json.dumps(was)}" for name, was in has[side].items()), ""]
  return "\n".join(rows)

def main(*args):
  sides, keys = {side: bound((ROOT / path).read_text()) for side, path in SIDES.items()}, {"settings": settings(ROOT), "socket": contract((ROOT / LINES).read_text())}
  those = tomllib.loads(LIST.read_text()) if LIST.exists() else {}
  if args[:1] == ("--leaves",):
    shut = []
    for folder in map(pathlib.Path, args[1:]):
      those[folder.name], more = leaves(folder, sides, keys)
      shut += more
    if shut: print(*shut, sep="\n"); return 1
    head = "# What each kit outside of furb takes from it, written by `python3 xtask/check/outside.py --leaves FOLDER`, whose head says what a red line means\n\n"
    LIST.write_text(head + written(those)); return 0
  if not those: print("FAULT outside.toml names no kit, so this proves nothing"); return 1
  bad = faults(those, sides, keys)
  # Each law with the fault that it must see
  one = {"ada": {"window": {"order": "line", "gone_name": "any"}, "settings": {"kits.none.such": "any"}, "socket": {"entry": "any", "gone_word": "any"}}}
  seen = {"a name that is gone": len(faults(one, sides, keys)) == 3, "a word of a line": lines("def put(**line): 0\nput(say=1, to=2)\nput2(no=1)\nmatch x:\n  case {'open': [a]} | {'kept': a}: 0") == {"say", "to", "open", "kept"}, "a word that has another name": not still("line", "text"), "a word less": not still("line kind", "line"), "words that go by name": not still("kind made=", "kind"),
    "all words after it": not still("kind *words", "kind"), "one word more at the end is none": still("line", "line fast"), "a def that is no def now": not still("line", "any"), "what goes by name or place is none": still("kind made=", "kind made"),
    "what a kit sets for furb to read": "me.most" in bound("def f(): return getattr(me, 'most', 2)"), "a name that is a local one elsewhere": takes("def a(text): return text\ndef b(): return text(me.now)\nown = 1\nprint(own)") == ({"text", "me", "print"}, {"now"}, set())}
  bad += [f"NOT SEEN {law}" for law, saw in seen.items() if not saw]
  print(*bad, f"{len(those)} kits outside, {sum(len(names) for has in those.values() for names in has.values())} names, {len(seen)} laws, {len(bad)} faults", sep="\n")
  return bool(bad)

if __name__ == "__main__": sys.exit(main(*sys.argv[1:]))
