"""pages: the pages of docs/ that are made from the program itself, so none of them is ever old.

  uv run -q --no-project xtask/check/pages.py --write      makes them anew
  uv run -q --no-project xtask/check/pages.py --fresh      whether each stands as the program says. The owner of docs/ makes them anew each hour, so nobody who changes a setting has to
  uv run -q --no-project xtask/check/pages.py              as a check: each link of a page leads to something, and a planted fault of both kinds is seen"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.pages]
# when = "change"
# reads = ["docs", "README.md", "llms.txt"]
# ///
import ast, json, os, pathlib, re, subprocess, sys, tempfile
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])

ROOT = pathlib.Path(__file__).resolve().parents[2]
FURB = os.environ.get("FURB", ROOT / "target/debug/furb")
MADE = "<!-- Made by xtask/check/pages.py from the program. Change the text there, and run it with --write. -->\n"
INNER = {"serve", "socket", "keep", "compile", "help"}  # commands that furb starts itself

def furb(*words):
  """What the program says in a home that nobody used."""
  with tempfile.TemporaryDirectory() as home:
    env = {k: v for k, v in os.environ.items() if k[:5] != "FURB_"} | {"HOME": home, "FURB_HOME": f"{home}/furb", "FURB_ROOT": str(ROOT)}
    return subprocess.run([FURB, *words], env=env, cwd=home, check=True, capture_output=True, text=True).stdout

def cell(text): return re.sub(r"`[^`]*`|<", lambda m: "&lt;" if m[0] == "<" else m[0], " ".join(str(text).split()).replace("|", "\\|"))
def table(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(row) + " |" for row in rows)])

def settings():
  tree = json.loads(furb("config", "--schema"))["properties"]
  def value(one):
    said = json.dumps(one["default"], ensure_ascii=False) if "default" in one else ""
    return f"`{said}`" if said not in ("", '""') else ""
  def rows(those, before=""): return [[f"`{before}{name}`", cell(one.get("description", "")), cell(value(one)) if len(value(one)) < 60 else "see `furb config`"] for name, one in those.items() if name not in ("kits", "on")]
  kits = tree["kits"]["properties"]
  out = [MADE, "# Settings and kits\n", """furb works with no setting at all. What you set stands in `~/.config/furb/furb.toml`, and what a project shares in `.furb/furb.toml` of its folder.

You can say it to furb in your own words, open the form with `/config` or F6, run `furb config <key> <value>`, or edit the file. It counts at once, with no restart. `furb config` tells each setting, its value, and the file and the line that gives it.
""", "## For all of furb\n", table(["Setting", "What it does", "At the start"], rows(tree)), "\n## Kits\n", """A kit is one power of furb: a folder with a little Python in it. You can turn each one off, change it, or put your own in its place: [write a kit](kits.md).
""", table(["Kit", "What it gives", "At the start"], [[f"[{name}](#{name})" if len(one["properties"]) > 1 else name, cell(one["properties"]["on"].get("description") or one.get("description")), "on" if one["properties"]["on"].get("default") else "off"] for name, one in sorted(kits.items())])]
  for name, one in sorted(kits.items()):
    if len(one["properties"]) > 1: out += [f"\n### {name}\n", table(["Setting", "What it does", "At the start"], rows(one["properties"], f"kits.{name}."))]
  return "\n".join(out) + "\n"

def typed():
  """Each command that a person can give in the window, by where it comes from."""
  got = {}
  for path in sorted(ROOT.glob("kits/*/agent.py")):
    for node in ast.parse(path.read_text()).body:
      if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "COMMANDS":
        got |= {name: (about, path.parent.name) for name, about in eval(compile(ast.Expression(node.value), str(path), "eval"), {"dict": dict}).items() if about and about[0] != "/"}
  for path in sorted([*ROOT.glob("crates/furb-window/widgets/*.py"), *ROOT.glob("kits/*/window.py")]):
    for node in ast.parse(path.read_text()).body:
      if isinstance(node, ast.FunctionDef) and any(ast.unparse(one).split("(")[0] == "command" for one in node.decorator_list) and (about := (ast.get_docstring(node) or "").split("\n")[0]):
        got.setdefault(node.name.strip("_"), (about, path.parent.name if path.parent.parent.name == "kits" else ""))
  # The one that a session answers itself, so it works also when its agent does not.
  return got | {"clear": (re.search(r'const ABOUT: &str = "(.+)";', (ROOT / "crates/furb-session/src/session/clear.rs").read_text())[1], "")}

def commands():
  first = furb("--help")
  outside = [(name, about) for name, about in re.findall(r"^  (\w+) {2,}(.+)$", first[first.index("Commands:"):first.index("Options:")], re.M) if name not in INNER]
  out = [MADE, "# Commands\n", "## In the window\n", "Type `/` and a few letters, or press Ctrl+P and search. An agent can do each of these too.\n",
    table(["Command", "What it does", "Kit"], [[f"`/{name}`", cell(about.rstrip(".")), kit] for name, (about, kit) in sorted(typed().items())]),
    "\n## In a shell\n", "`furb` alone opens the window on the session of this folder. `furb <machine>:<folder>` opens it on another machine, by ssh.\n",
    table(["Command", "What it does"], [[f"`furb {name}`", cell(about)] for name, about in outside]), "\n[Drive furb from a script or from another agent](drive.md) shows them at work."]
  return "\n".join(out) + "\n"

PAGES = {"docs/settings.md": settings, "docs/commands.md": commands}

def dead(path, text):
  """The links of a page that lead to nothing."""
  text = re.sub(r"```.*?```", "", text, flags=re.S)
  for link in re.findall(r"\]\(([^)#\s]+)[^)]*\)|(?:src|srcset|href)=\"([^\"#]+)\"", text):
    link = link[0] or link[1]
    if "://" not in link and not (path.parent / link).exists(): yield f"{path.relative_to(ROOT)}: {link} leads to nothing"

def faults(made, pages):
  for name, text in made.items():
    if not (ROOT / name).exists() or (ROOT / name).read_text() != text: yield f"{name} is not what the program says now: uv run -q --no-project xtask/check/pages.py --write"
  for path, text in pages.items(): yield from dead(path, text)

def main():
  made = {name: make() for name, make in PAGES.items()} if {"--write", "--fresh"} & {*sys.argv} else {}
  if "--write" in sys.argv:
    for name, text in made.items(): (ROOT / name).write_text(text)
    return print(f"{', '.join(made)} stand as the program says")
  pages = {path: path.read_text() for path in [ROOT / "README.md", ROOT / "llms.txt", *sorted((ROOT / "docs").glob("*.md"))] if path.exists() and not path.name.endswith(".local.md")}
  found = [*faults(made, pages)]
  planted = [*faults({"docs/settings.md": "old"}, {ROOT / "docs/planted.md": "[here](nowhere.md)"})]
  if len(planted) != 2: found.append(f"the control saw {len(planted)} of 2 planted faults")
  sys.exit("\n".join(found) if found else print(f"{len(made)} pages were compared with the program, the links of {len(pages)} lead somewhere, and both planted faults were seen"))

if __name__ == "__main__": main()
