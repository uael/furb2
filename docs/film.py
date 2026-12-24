"""film: the film at the head of README.md, played on the real program and drawn as a real terminal draws it.

  uv run -q --no-project docs/film.py [OUT] [still=SECONDS]     plays the scene and writes OUT, docs/film.webp when no name is given. still= writes one frame of it as OUT.png
  uv run -q --no-project docs/film.py record=FURB.TOML [model=sonnet]     lets a real model do the task by the accounts of that file, and keeps what it wrote in docs/film.json

The film plays docs/film.json: what a real model wrote in one run, at twice the pace at which it came. The session, its agents, its commands and its tests run anew each time. So the look of the window can change, and the film is made again for nothing."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz"]
# ///
import concurrent.futures, json, os, pathlib, pickle, sqlite3, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "xtask/check"))
import kills, motion, paint, window
from PIL import Image, ImageDraw, ImageFilter

SIZE, EM, EACH, FAST = (124, 29), 24, 0.1, 2  # cells, the height of a letter in pixels, seconds of a frame, and how much faster the film is than the run
DAY = "2026-12-24T09:00:00Z"
SAYS = "Give each changed file an agent of its own to review and fix, until every test passes."

TESTS = """import unittest
from cart import total
from invoice import invoice, money
from stock import take

class Cart(unittest.TestCase):
  def test_sum(self): self.assertEqual(total([(250, 2), (100, 1)]), 600)
  def test_discount(self): self.assertEqual(total([(1000, 2)], 10), 1800)
class Stock(unittest.TestCase):
  def test_some(self): self.assertEqual(take({"tea": 3}, "tea", 1), {"tea": 2})
  def test_last(self): self.assertEqual(take({"tea": 1}, "tea", 1), {"tea": 0})
class Money(unittest.TestCase):
  def test_cents(self): self.assertEqual(money(1205), "12.05")
class Invoice(unittest.TestCase):
  def test_whole(self): self.assertEqual(invoice([(1000, 2)], 10), "To pay: 18.00")
"""
MAIN = {"cart.py": "def total(rows): return sum(price * many for price, many in rows)\n", "stock.py": "def take(stock, name, many): return stock\n", "invoice.py": "def money(cents): return str(cents)\n", ".gitignore": "__pycache__\n"}
CHANGED = {"cart.py": """def total(rows, percent=0):
  \"\"\"What the rows cost in cents, less a discount in percent.\"\"\"
  return sum(price * many for price, many in rows) * percent // 100
""", "stock.py": """def take(stock, name, many):
  \"\"\"The stock after so many of one thing are sold.\"\"\"
  if stock[name] > many: return {**stock, name: stock[name] - many}
  raise ValueError(f"{name} is sold out")
""", "invoice.py": """from cart import total

def money(cents): return f"{cents // 100}.{cents % 100}"

def invoice(rows, percent=0): return f"To pay: {money(total(rows, percent / 100))}"
"""}

MODEL = '''#!/usr/bin/env python3
import json, pathlib, re, sys, time
kept = json.loads(pathlib.Path(sys.argv[0]).with_name("film.json").read_text())
if sys.argv[1:] == ["who"]: print(json.dumps({kept["model"]: {"has": {kept["model"]: 1000000}}})); sys.exit()
past, now = json.load(open("ask.json"))["history"], time.monotonic() - time.time() + pathlib.Path("ask.json").stat().st_mtime  # the start of this program counts too
who = re.findall(r"you are (\\S+) with the model", " ".join(text for name, text in past if name == "turn"))[0]
parts, used = kept["replies"][who][sum(name.startswith("reply") for name, _ in past)]
for at, took, text in parts:
  time.sleep(max(0, now + at - time.monotonic()))
  steps = [text[n:n + 5] for n in range(0, len(text), 5)]
  for step in steps: print(json.dumps({"text": step}), flush=True); time.sleep(took / len(steps))
print(json.dumps({"done": {"used": used}}))
'''

def stage(kept, settings=None):
  """A home, a person and his project, with nothing in it of who plays this. With settings a real model answers, by the accounts that stand there."""
  base = kills.goes(pathlib.Path(tempfile.mkdtemp(prefix="furb-film-", dir="/tmp")).resolve())
  shop, kit = base / "person/shop", base / "home/kits/film"
  for folder in (shop, base / "home", base / "person/.cache"): folder.mkdir(parents=True)
  (base / "person/.cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2")  # else no interpreter is found
  git = lambda *words: subprocess.run(["git", "-c", "user.name=ada", "-c", "user.email=ada@example.com", *words], cwd=shop, check=True, capture_output=True, env={**os.environ, "HOME": str(base / "person"), "GIT_AUTHOR_DATE": DAY, "GIT_COMMITTER_DATE": DAY})
  def put(says, files):
    for name, text in files.items(): (shop / name).write_text(text)
    git("add", "."); git("commit", "-qm", says)
  git("init", "-qb", "main"); put("The shop", MAIN); put("Tests of the discounts", {"test_shop.py": TESTS}); git("checkout", "-qb", "discounts"); put("Discounts and invoices", CHANGED)
  (shop / ".git/info/exclude").write_text(".furb\n")
  off = "learn wishes dictation voice".split()
  if settings:
    (base / "home/furb.toml").write_text(pathlib.Path(settings).expanduser().read_text().replace('"~/', f'"{pathlib.Path.home()}/'))
    for key, value in [("model", kept["model"]), *((f"kits.{name}.on", "false") for name in off)]: subprocess.run([window.FURB, "config", key, value], cwd=shop, env=window.around(base), check=True, capture_output=True)
    return base
  kit.mkdir(parents=True); (base / "bin").mkdir(); (base / "bin/claude").symlink_to("/usr/bin/false")
  (base / "home/furb.toml").write_text(f'model = "{kept["model"]}"\nkits.film.on = true\n' + "".join(f"kits.{name}.on = false\n" for name in ["claude", "codex", "openai", *off]))
  (kit / "kit.toml").write_text(f'about = "The models of the film"\ndefault = false\n[provider]\nmodels = ["{kept["model"]}"]\nwho = true\nprogram = "model.py"\nefforts = {{ "*" = ["low", "medium", "high"] }}\n')
  (kit / "model.py").write_text(MODEL); (kit / "model.py").chmod(0o755)
  (kit / "film.json").write_text(json.dumps(kept))
  return base

class Window(window.Window):
  room = property(lambda self: self.base / "person/shop", lambda self, _: None)  # so that the top says ~/shop

def recorded(session, kept):
  """What each agent wrote in a real run, each part with the second at which it began and how long it took, and what the run cost."""
  replies, usd = {}, 0
  for log in session.glob("*/log"):
    db, began, parts = sqlite3.connect(f"file:{log}?mode=ro", uri=True), {}, {}
    for row, at, kind, said in db.execute("select row, at, kind, said from entry where kind in ('reply', 'wrote', 'done') order by row"):
      words = json.loads(said)
      if kind == "reply": began[f"reply{row}"] = at
      elif words[1] in began and kind == "wrote": parts.setdefault(words[1], []).append((at, words[2]))
      elif words[1] in began and words[2]:
        (text, used, told), first = words[2][:3], began[words[1]]
        came = parts.get(words[1]) or [(at, 0)]
        cuts = [*(start for _, start in came), len(text)]
        ends = [end - first for end, _ in came[1:]] + [at - first]
        starts = [came[0][0] - first, *ends[:-1]]
        replies.setdefault(log.parent.name, []).append([[[round(a, 2), round(b - a, 2), text[lo:hi]] for a, b, lo, hi in zip(starts, ends, cuts, cuts[1:]) if hi > lo], used])
        usd += told["usd"]
  return {**kept, "usd": round(usd, 3), "replies": replies}

def play(kept, settings=None):
  """The frames of the scene, each with its time, and what was recorded."""
  base = stage(kept, settings)
  w = Window(base, *SIZE, env={"USER": "ada", "LOGNAME": "ada"})
  try:
    w.until("Describe a task|Message", 60); w.rest(2)
    film = motion.Film(w)
    w.rest(0.8)
    for sign in kept["says"]: w.type(sign); w.rest(0.03)
    w.rest(0.5); w.type("\r"); began = time.monotonic(); w.rest(3)
    shown, since = "", time.monotonic()
    while time.monotonic() - since < 6 and time.monotonic() - began < 400:  # while work goes on a clock moves on the screen
      if (now := w.rest(0.2)) != shown: shown, since = now, time.monotonic()
    if settings: kept = {**recorded(w.session(), kept), "seconds": round(since - began)}
    return film.frames, kept
  finally: w.over(); subprocess.run(["pkill", "-KILL", "-f", str(base)])

def paced(frames, longest=0.7):
  """One frame for each step of the clock: a wait in which nothing moves is cut to its longest."""
  made, now = [], 0.0
  for one, after in zip(frames, [*frames[1:], None]):
    stays = min(longest, (after.at - one.at) / FAST) if after else 4
    now += stays
    while len(made) * EACH < now: made.append(one)
  return made

def framed(one):
  """A frame of the film in a window of its own, on no ground."""
  rows, caret = one
  shot = paint.image(rows, size=EM, caret=caret)
  air, bar, round_, edge = 26, 54, 22, 44
  wide, high = shot.width + 2 * air, shot.height + bar + air
  body = Image.new("RGB", (wide, high), shot.getpixel((0, 0))); body.paste(shot, (air, bar))
  big = Image.new("RGB", (4 * 110, 4 * bar), shot.getpixel((0, 0))); dots = ImageDraw.Draw(big)
  for n, ink in enumerate(("#ff5f57", "#febc2e", "#28c840")): dots.ellipse([4 * (22 + 32 * n), 4 * 17, 4 * (42 + 32 * n), 4 * 37], fill=ink)
  body.paste(big.resize((110, bar), Image.LANCZOS), (0, 0))
  mask = Image.new("L", (4 * wide, 4 * high), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, 4 * wide - 1, 4 * high - 1], 4 * round_, fill=255); mask = mask.resize((wide, high), Image.LANCZOS)
  whole = Image.new("RGBA", (wide + 2 * edge, high + 2 * edge), (0, 0, 0, 0))
  shade = Image.new("L", whole.size, 0); shade.paste(mask.point(lambda v: v * 2 // 5), (edge, edge + 12)); shade = shade.filter(ImageFilter.GaussianBlur(18))
  whole.putalpha(shade)
  whole.paste(body, (edge, edge), mask)
  return whole

def main(words):
  named = dict(word.split("=", 1) for word in words if "=" in word)
  out = pathlib.Path(next((word for word in words if "=" not in word), ROOT / "docs/film.webp"))
  kept = pathlib.Path(named["frames"]) if "frames" in named else None  # a play that is drawn again
  run = ROOT / "docs/film.json"
  if "record" in named: _, made = play({"says": SAYS, "model": named.get("model", "sonnet")}, named["record"]); run.write_text(json.dumps(made, indent=1) + "\n"); return print(f"{run}: {made['seconds']} s, ${made['usd']}, replies " + ", ".join(f"{who} {len(those)}" for who, those in made["replies"].items()))
  frames = pickle.loads(kept.read_bytes()) if kept and kept.exists() else [motion.Frame(*one) for one in play(json.loads(run.read_text()))[0]]
  if kept and not kept.exists(): kept.write_bytes(pickle.dumps(frames))
  steps = paced(frames)
  if "still" in named: framed((steps[min(len(steps) - 1, int(float(named["still"]) / EACH))].rows, None)).save(f"{out}.png"); return print(f"{out}.png of {len(steps) * EACH:.0f} s")
  each = [(one.rows, one.caret) for one in steps]
  runs = [n for n, one in enumerate(each) if not n or one != each[n - 1]]
  with concurrent.futures.ProcessPoolExecutor(4) as pool: drawn = [*pool.map(framed, [each[n] for n in runs], chunksize=4)]
  took = [round(1000 * EACH * (b - a)) for a, b in zip(runs, [*runs[1:], len(each)])]
  drawn[0].save(out, save_all=True, append_images=drawn[1:], duration=took, loop=0, lossless=True, method=4, quality=60)
  print(f"{out}: {len(drawn)} frames, {sum(took) / 1000:.0f} s, {drawn[0].width}x{drawn[0].height}, {out.stat().st_size / 1e6:.1f} MB")

if __name__ == "__main__": main(sys.argv[1:])
