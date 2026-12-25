def grows(s):
  """A build that changed no text gave each agent all of its kits again, each kit looked for all files anew, and each answer stood in the log once more: 60 MB in half an hour."""
  import shutil, socket
  def skill(n): return f"---\nname: s{n}\ndescription: {'What it is for. ' * 80}\n---\n"
  for n in range(60):
    at = s.folder / f"home/.agents/skills/s{n}/SKILL.md"; at.parent.mkdir(parents=True); at.write_text(skill(n))
  (s.work / "AGENTS.md").write_text("How to work here. " * 400)
  s.again()
  s.answer(s.ask("first", "await bash('true')\nanswer(1)")); s.rest()
  def size(): return s.rows("select (select count(*) from log), (select coalesce(sum(length(said)), 0) from log) + (select sum(length(said)) from long)")[0]
  def spent(work):
    was = size(); work(); s.rest(); return [now - old for now, old in zip(size(), was)]
  def build(n):
    s.end(); root = s.folder / f"root{n}"; shutil.copytree(s.folder / "root", root); s.env["FURB_ROOT"] = str(root); s.begin_again()
    s.answer(s.ask(f"build{n}", "answer(1)"))
  # Some 24 rows of each build are of its start and its ask, whatever it brings: kits that look for more files there raise that. The kits again are ten times the bytes.
  builds = spent(lambda: [build(n) for n in range(4)])
  work = spent(lambda: [s.answer(s.ask(f"work{n}", "await bash('true')\nanswer(1)")) for n in range(10)])
  law(builds[0] <= 130 and builds[1] <= 20_000, "four builds with the same texts add (rows, bytes)", builds)
  law(work[0] <= 360 and work[1] <= 60_000, "ten asks with a command each add (rows, bytes)", work)
  looks = spent(lambda: [s.answer(s.ask(f"look{n}", f"await files(['~/.agents/skills/*/SKILL.md'], most=1000 + {n % 2})\nanswer(1)")) for n in range(8)])
  law(looks[1] <= 200_000, "eight looks that give two answers of 60 kB add (rows, bytes)", looks)
  heads = """at = '~/.agents/skills/*/SKILL.md'
named = lambda got: {path: hashlib.sha256(text.encode()).hexdigest() for path, text in got}
parts, wholes = await files([at], most=1000), await files([at])
answer([len(parts), *[len(await files([at], *how)) for how in [(named(parts), 1000), (named(wholes), 1000), (named(wholes),), (named(parts), 900), (named(parts),)]]])"""
  told = s.answer(s.ask("heads", heads))
  law(told == [60, 0, 0, 0, 60, 60], "who holds the head or the whole of 60 texts, and asks for heads or wholes, gets", told)
  print("rows and bytes of", {"four builds": builds, "ten asks": work, "eight looks": looks})
  link = socket.socket(socket.AF_UNIX); link.connect(str(s.place / "socket")); link.settimeout(20); link.sendall(json.dumps({"entries": {}, "last": 400}).encode() + b"\n")
  got = b""
  while b'"open"' not in got or got.count(b'{"entry"') < min(400, size()[0]): got += link.recv(1 << 20)
  link.close()
  most = {}
  for line in got.split(b"\n"): most[line[:60]] = most.get(line[:60], 0) + len(line)
  print("bytes of a window that opens:", len(got))
  law(len(got) < 210_000 and b'"left":' in got, "a window that opens reads", len(got), "bytes for its last 400 rows, most of them in", sorted(most.items(), key=lambda one: -one[1])[:6])
  [row] = s.rows("select max(row) from log where key glob 'done files*' and long is not null")[0]
  law(len(json.dumps(s.send({"look": "whole", "to": "main", "past": row}))) > 1000, "a look at a row that came short gives", s.send({"look": "whole", "to": "main", "past": row}))
