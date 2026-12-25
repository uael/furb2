"""pages: the pages of docs/ that are made from the program itself, so none of them is ever old.

  uv run -q --no-project xtask/check/pages.py --write      makes them anew
  uv run -q --no-project xtask/check/pages.py --fresh      whether each stands as the program says. The owner of docs/ makes them anew each hour, so nobody who changes a setting has to
  uv run -q --no-project xtask/check/pages.py              as a check: each link of a page leads to something, the program knows each setting and command that a page names, the charts of README.md are as the recorded runs say, and a planted fault of each kind is seen"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.pages]
# when = "change"
# reads = ["docs", "README.md", "llms.txt", "kits/README.md", "xtask/bench"]
# lands = ["README.md", "llms.txt", "kits/README.md", "docs/*"]
# ///
import ast, hashlib, json, os, pathlib, re, subprocess, sys, tempfile
if sys.version_info < (3, 14): os.execvp("uv", ["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-B", __file__, *sys.argv[1:]])

ROOT = pathlib.Path(__file__).resolve().parents[2]
FURB = os.environ.get("FURB", ROOT / "target/debug/furb")
sys.path.insert(0, str(ROOT / "docs"))
import measured
MADE = "<!-- Made by xtask/check/pages.py from the program. Change the text there, and run it with --write. -->\n"
INNER = {"serve", "socket", "keep", "compile", "help"}  # commands that furb starts itself

def furb(*words):
  """What the program says in a home that nobody used."""
  with tempfile.TemporaryDirectory(dir="/tmp") as home:  # below the folder of an agent the path of its socket is too long
    env = {k: v for k, v in os.environ.items() if k[:5] != "FURB_"} | {"HOME": home, "FURB_HOME": f"{home}/furb", "FURB_ROOT": str(ROOT)}
    return subprocess.run([FURB, *words], env=env, cwd=home, check=True, capture_output=True, text=True).stdout

def cell(text): return re.sub(r"`[^`]*`|<", lambda m: "&lt;" if m[0] == "<" else m[0], " ".join(str(text).split()).replace("|", "\\|"))
def table(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(row) + " |" for row in rows)])

FILES = {"project": ("What you alone want in one project, by its folder, such as [project.\"~/src/name\"]. It stands in your own file alone", "")}

def settings():
  own, kits = {**FILES}, {}
  for key, value, about in re.findall(r"(?m)^(\S+) = (.*)  \(.*\)\n    (.*)\n", furb("config")):
    *kit, name = key.split(".", 2)
    (kits.setdefault(kit[1], {}) if kit else own)[name] = about, "" if value in ("nothing", '""') else f"`{value}`"
  def rows(those, before=""): return [[f"`{before}{name}`", cell(about), cell(value) if len(value) < 60 else "see `furb config`"] for name, (about, value) in sorted(those.items()) if name != "on"]
  out = [MADE, "# Settings and kits\n", """furb works with no setting at all. What you set stands in `~/.config/furb/furb.toml`, and what a project shares in `.furb/furb.toml` of its folder.

You can say it to furb in your own words, open the form with `/config` or F6, run `furb config <key> <value>`, or edit the file. It counts at once, with no restart. `furb config` tells each setting, its value, and the file and the line that gives it.
""", "## For all of furb\n", table(["Setting", "What it does", "At the start"], rows(own)), "\n## Kits\n", """A kit is one power of furb: a folder with a little Python in it. You can turn each one off, change it, or put your own in its place: [write a kit](../kits/README.md).
""", table(["Kit", "What it gives", "At the start"], [[f"[{name}](#{name})" if len(one) > 1 else name, cell(one["on"][0]), "on" if "true" in one["on"][1] else "off"] for name, one in sorted(kits.items())])]
  for name, one in sorted(kits.items()):
    if len(one) > 1: out += [f"\n### {name}\n", table(["Setting", "What it does", "At the start"], rows(one, f"kits.{name}."))]
  return "\n".join(out) + "\n"

def listed():
  """What the kits list as commands of people: (name, its words, the kit). One with no words of its own has an empty text."""
  for path in sorted(ROOT.glob("kits/*/agent.py")):
    for node in ast.parse(path.read_text()).body:
      if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "COMMANDS":
        for name, about in eval(compile(ast.Expression(node.value), str(path), "eval"), {"dict": dict}).items(): yield name, about, path.parent.name

def typed():
  """Each command that a person can give in the window, by where it comes from."""
  got = {name: (about, kit) for name, about, kit in listed() if about and about[0] != "/"}
  for path in sorted([*ROOT.glob("crates/furb-client/widgets/*.py"), *ROOT.glob("kits/*/window.py")]):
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
  text = re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)  # a link within code is an example
  for link in re.findall(r"\]\(([^)#\s]+)[^)]*\)|(?:src|srcset|href)=\"([^\"#]+)\"", text):
    link = link[0] or link[1]
    if "://" not in link and not (path.parent / link).exists(): yield f"{path.relative_to(ROOT)}: {link} leads to nothing"

def unknown(path, text, settings, commands):
  """What a page tells a person to type and the program does not know: a setting, a command of the window or one of the shell."""
  quiet = {name for name, *_ in listed()}  # one with no words of its own stands in no page
  typed = re.findall(r"`([^`\n]+)`", re.sub(r"```\w*\n(.*?)```", lambda m: "".join(f"`{line}`\n" for line in re.split(r"\n|&&|\|(?!\|)", m[1]) if "`" not in line), text, flags=re.S))
  for one in map(str.strip, typed):
    if (m := re.match(r"(?:furb config |/config )?(kits(?:\.\w+)+)", one)) and m[1] not in settings and not re.fullmatch(r"kits\.\w+\.on", m[1]): yield f"{path.relative_to(ROOT)}: {m[1]} is no setting"
    if (m := re.fullmatch(r"/([a-z_]+)(?: .*)?", one)) and f"`/{m[1]}`" not in commands and m[1] not in quiet and f"def {m[1]}(" not in text: yield f"{path.relative_to(ROOT)}: /{m[1]} is no command"
    if (m := re.match(r"furb ([a-z]+)\b(?!:)", one)) and f"`furb {m[1]}`" not in commands: yield f"{path.relative_to(ROOT)}: furb {m[1]} is no command"

def faults(made, pages):
  for name, text in made.items():
    if not (ROOT / name).exists() or (ROOT / name).read_text() != text: yield f"{name} is not what the program says now: uv run -q --no-project xtask/check/pages.py --write"
  known = [(ROOT / name).read_text() for name in PAGES]
  for path, text in pages.items():
    yield from dead(path, text)
    if path.name != "AGENTS.md" and str(path.relative_to(ROOT)) not in PAGES: yield from unknown(path, text, *known)

def looks(readme, mark, film):
  """What the first page must have: that furb asks for no approval and where that is safe, a mark of pixels in one ink on the grid of an icon, and a film with no background of its own that is drawn from at least two pixels for each one of the page."""
  if not all(word in readme.split("## Install")[-1].split("```sh\ncurl")[0] for word in ("without asking", "in a container")): yield "README.md does not say before the install that furb asks for no approval, and that a container is the way to be safe"
  if 'viewBox="0 0 16 16"' not in mark or re.search(r"<path[^>]*d=\"[^\"]*\.", mark) or not {*re.findall(r'fill="([^"]+)"', mark)} <= {"#000", "#fff"}: yield "the mark is not black or white alone, of whole pixels on a grid of 16"
  shown = re.search(r'docs/film\.webp" width="(\d+)"', readme)
  if not shown or int.from_bytes(film[24:27], "little") + 1 < 2 * int(shown[1]) or not film[20] & 16: yield "the film is not sharp at the width of the page, or brings a background of its own"

def judged(readme, kept, film, widgets):
  """What docs/readers.json holds of two readers of different makers who did not know furb: the words of README.md that they read, a sentence that both would strike, and what each took from the first screen. The film follows a window that changed within eight days."""
  if hashlib.sha256(re.sub(r"\]\([^)]*\)|href=\"[^\"]*\"|\d", "", readme).encode()).hexdigest() != kept["read"]: yield "README.md has other words, link targets and numbers aside, than the two readers of docs/readers.json judged: let two new ones read it"
  yield from (f"README.md still says what both readers would strike: {one}" for one in kept["struck"] if one in readme)
  if len(kept["first"]) < 2 or "not said" in kept["first"]: yield "a reader did not find on the first screen why furb and not another"
  if widgets - film > 8 * 86400: yield "the film is more than eight days older than the window that it shows: docs/film.py makes it anew"

def main():
  made = {name: make() for name, make in PAGES.items()} if {"--write", "--fresh"} & {*sys.argv} else {}
  if "--write" in sys.argv:
    for name, text in made.items(): (ROOT / name).write_text(text)
    return print(f"{', '.join(made)} stand as the program says")
  pages = {path: path.read_text() for path in [ROOT / "README.md", ROOT / "llms.txt", ROOT / "kits/README.md", *sorted((ROOT / "docs").glob("*.md"))] if path.exists() and not path.name.endswith(".local.md")}
  found = [*faults(made, pages)]
  planted = [*faults({"docs/settings.md": "old"}, {ROOT / "docs/planted.md": "[here](nowhere.md) `/nothing` `furb config kits.nothing.more 1`\n```sh\ncd x\nfurb nothing \"a\"\n```\n"})]
  if len(planted) != 5: found.append(f"the control saw {len(planted)} of 5 planted faults")
  seen = (ROOT / "README.md").read_text(), (ROOT / "docs/film.webp").read_bytes()
  for name in "mark", "mark-dark": found += looks(seen[0], (ROOT / f"docs/{name}.svg").read_text(), seen[1])
  if len([*looks(seen[0].replace("without asking", ""), '<svg viewBox="0 0 24 24"><path fill="#f00" d="M1.5 0"/>', seen[1][:24] + bytes(6))]) != 3: found.append("the control did not see a first page with three faults")
  kept = json.loads((ROOT / "docs/readers.json").read_text())
  dates = [int(subprocess.run(["git", "log", "-1", "--format=%ct", "--", at], cwd=ROOT, check=True, capture_output=True, text=True).stdout) for at in (":/docs/film.webp", ":/crates/furb-client/widgets")]  # from the top, since a play can stand in a copy below target/
  found += judged(seen[0], kept, *dates)
  if len([*judged(seen[0] + "Boundless.", {"read": "", "struck": ["Boundless."], "first": ["not said"]}, 0, 9 * 86400)]) != 4: found.append("the control did not see a first page that nobody read, with a film that is old")
  charts = measured.made()
  found += [f"{name} is not as the runs in xtask/bench say: uv run -q --no-project docs/measured.py --write" for name in measured.late(charts)]
  if [*measured.late(charts | {"docs/measured.svg": charts["docs/measured.svg"].replace("9 of 10", "10 of 10")})][:1] != ["docs/measured.svg"]: found.append("the control did not see a chart with another number")
  sys.exit("\n".join(found) if found else print(f"{len(made)} pages were compared with the program, the links of {len(pages)} lead somewhere, what they tell a person to type is known, {len(charts) - 1} charts and their table are as the runs say, the first page has its words, its mark, its film and two readers, and 13 planted faults were seen"))

if __name__ == "__main__": main()
