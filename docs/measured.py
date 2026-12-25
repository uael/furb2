"""The charts and the table of the part Measured in README.md, made from the runs in xtask/bench.

  uv run -q --no-project docs/measured.py --write   draws docs/measured*.svg and writes the block between the two marks of README.md
  uv run -q --no-project docs/measured.py           says what differs from the recorded runs, and ends with 1

GitHub shows the file that fits: light or dark by the theme of the reader, narrow on a phone, where the wide one would be too small to read."""
import re, subprocess, sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = "ten"
MODELS = {"sonnet": ("Claude Sonnet 5.6", "bc7f4a56b", "claude"), "opus": ("Claude Opus 5.6", "44c1d0d79", "claude", "--alone", "yes"), "astra": ("GPT-6.3 Astra", "4fc7e837d", "codex")}  # its name, the build of furb that played it, the harness of its maker, and what else chooses its runs: with --alone the others count by that label too, so all played in the same hours
AGENTS = {"furb": "furb", "claude": "Claude Code", "codex": "Codex"}
MARKS = "<!-- made by docs/measured.py -->\n", "<!-- end of what docs/measured.py makes -->"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
INKS = {"": dict(text="#1f2328", quiet="#59636e", empty="#d1d9e0", furb="#bc4c00", other="#818b98"),
        "-dark": dict(text="#f0f6fc", quiet="#9198a1", empty="#3d444d", furb="#f0883e", other="#8b949e")}


def measured():
  """Each model with its agents: [name, [[agent, solved, tasks, dollars, calls, minutes]]]."""
  made = []
  for model, (name, label, beside, *more) in MODELS.items():
    said = subprocess.run(["uv", "run", "-q", "--no-project", "-p", "3.14", "python", "-I", "xtask/bench/bench.py", "table", "--model", model, "--tasks", TASKS, "--label", label, *more], cwd=ROOT, text=True, capture_output=True).stdout
    table = [[cell.strip() for cell in line.strip("| ").split("|")] for line in said.split("\n\n")[0].splitlines() if line.startswith("|")]
    found = {row[0]: dict(zip(table[0], row)) for row in table if len(row) == len(table[0]) and re.fullmatch(r"\d+ of \d+", row[1])}
    rows = [[AGENTS[key], *map(int, found[key]["solved"].split(" of ")), float(found[key]["dollars"]), int(found[key]["calls"]), int(found[key]["seconds"]) / 60] for key in ("furb", beside) if key in found]
    if len(rows) < 2: sys.exit(f"xtask/bench lacks furb or {beside} for {model}: {said[-600:]}")
    made.append([name, rows])
  return made


def words(row): return [f"{row[1]} of {row[2]}", f"${row[3]:.2f}", f"{row[4]}", f"{row[5]:.1f}"]


def chart(models, ink, narrow):
  """One SVG. Each column has one scale for all models, so that any two bars of it compare."""
  most = [max(row[at] for _, rows in models for row in rows) for at in (3, 4, 5)]
  if narrow: width, step, starts, long, size = 360, 36, (90, 162, 230, 296), (60, 56, 54, 62), 12
  else: width, step, starts, long, size = 840, 26, (124, 336, 536, 688), (120, 140, 100, 104), 14
  out, y = [], 14
  def text(x, y, said, fill="text", weight=400, size=size): out.append(f'<text x="{x}" y="{y}" fill="{ink[fill]}" font-weight="{weight}" font-size="{size}">{escape(said)}</text>')
  def bar(x, y, wide, high, fill): out.append(f'<rect x="{x:g}" y="{y:g}" width="{wide:.1f}" height="{high}" rx="{min(high, wide) / 2 if high < 5 else 2:g}" fill="{ink[fill]}"/>')
  for x, said in zip(starts, ("Solved", "Cost", "Replies", "Minutes")): text(x, y, said, "quiet", size=size - 1 + narrow)
  for name, rows in models:
    y += 34
    text(0, y, name, weight=600)
    out.append(f'<path d="M0 {y + 9}H{width}" stroke="{ink["empty"]}"/>')
    y += 6 if narrow else 5
    for row in rows:
      y += step - 8 if row is rows[0] and narrow else step
      own = "furb" if row[0] == "furb" else "other"
      weight = 600 if own == "furb" else 400
      text(0, y, row[0], weight=weight)
      high, top = (4, y + 7) if narrow else (12, y - 11)
      part = long[0] / 10
      for n in range(row[2]): bar(starts[0] + n * part, top, part - 2, high, own if n < row[1] else "empty")
      for n, said in enumerate(words(row)):
        wide = part * row[2] if n == 0 else max(2, long[n] * row[n + 2] / most[n - 1])
        if n: bar(starts[n], top, wide, high, own)
        text(starts[n] + (0 if narrow else (long[0] if n == 0 else wide) + 7), y, said, weight=weight)
    y += 8
  y += 32 if narrow else 24
  text(0, y, "Cost, replies and minutes are averages for each task." if narrow else "Cost, replies and minutes are averages for each task, so a shorter bar is better.", "quiet", size=12)
  if narrow: text(0, y := y + 17, "There a shorter bar is better.", "quiet")
  return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{y + 6}" viewBox="0 0 {width} {y + 6}" font-family="{FONT}"><title>What was measured</title>\n' + "\n".join(out) + "\n</svg>\n"


def block(models):
  """What README.md shows: the chart that fits, and the same numbers as a table for who cannot see it."""
  told = " ".join(f"{name}: " + ", ".join(f"{row[0]} solved {said[0]} for {said[1]}, {said[2]} replies and {said[3]} minutes" for row in rows for said in [words(row)]) + "." for name, rows in models)
  sources = [("(max-width: 767px) and (prefers-color-scheme: dark)", "-narrow-dark"), ("(max-width: 767px)", "-narrow"), ("(prefers-color-scheme: dark)", "-dark")]
  picture = "<picture>" + "".join(f'<source media="{when}" srcset="docs/measured{which}.svg">' for when, which in sources) + f'<img src="docs/measured.svg" alt="{escape(told)}"></picture>'
  rows = [f"| {name if row is those[0] else ''} | " + " | ".join([row[0], *words(row)]) + " |" for name, those in models for row in those]
  return f"{MARKS[0]}{picture}\n\n<details>\n<summary>The same numbers as a table</summary>\n\n| Model | Agent | Solved | Cost | Replies | Minutes |\n|---|---|---|---|---|---|\n" + "\n".join(rows) + f"\n\n</details>\n{MARKS[1]}"


def made():
  """Each file as the runs say it: the four charts, and README.md with its block."""
  models = measured()
  files = {f"docs/measured{narrow}{dark}.svg": chart(models, ink, bool(narrow)) for narrow in ("", "-narrow") for dark, ink in INKS.items()}
  page = (ROOT / "README.md").read_text()
  if any(page.count(mark) != 1 for mark in MARKS): sys.exit("README.md lacks the two marks between which the numbers stand: " + " ".join(MARKS))
  return files | {"README.md": page[:page.index(MARKS[0])] + block(models) + page[page.index(MARKS[1]) + len(MARKS[1]):]}


def late(files):
  """Those of these files that stand otherwise in the repository."""
  return {name: text for name, text in files.items() if not (ROOT / name).exists() or (ROOT / name).read_text() != text}


if __name__ == "__main__":
  late = late(made())
  if "--write" in sys.argv:
    for name, text in late.items(): (ROOT / name).write_text(text)
    print("made " + (", ".join(late) or "nothing: all of it is as the runs say"))
  elif late: sys.exit("not as the runs in xtask/bench say: " + ", ".join(late) + ". Make them by uv run -q --no-project docs/measured.py --write")
