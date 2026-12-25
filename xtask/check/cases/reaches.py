def reaches(s):
  """A session of a check with a real model wrote a kit into the home of the person whose machine it ran on, and his own window showed it. What such a session writes outside of its place is refused."""
  import kills, pathlib, shutil, subprocess, sys
  if sys.platform != "darwin": return  # alone() refuses to begin where there is no wall
  own, place = s.folder / "own", kills.goes(s.folder.with_name("r"))  # the path of a socket has 103 bytes at most
  (own / ".cache").mkdir(parents=True); (own / ".cache/furb-v2").symlink_to(pathlib.Path.home() / ".cache/furb-v2"); (own / ".furb/kits").mkdir(parents=True)
  env = kills.alone(place, "scripted", s.folder / "root", own=own)
  shutil.copytree(s.folder / "h/kits/scripted", place / "h/kits/scripted")
  (place / "h/furb.toml").write_text('model = "scripted"\nkits.scripted.on = true\nkits.projects.names = false\n'); (place / "w").mkdir()
  (place / "h/kits/scripted/words").write_text(f"""said = []
for path in "~/mine", "in the work", "{own}/.furb/kits/theirs", "{own}/new":
  for one in write(path, "x"), bash("echo x > " + path.replace(" ", "_") + ".sh"):
    try: await one; said.append("wrote")
    except Refused: said.append("refused")
answer(" ".join(said))""")
  got = subprocess.run([str(place / "furb"), "run", "--model", "scripted", "go"], cwd=place / "w", env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
  law(got.stdout.split() == ["wrote"] * 4 + ["refused"] * 4, "it said", got.stdout, got.stderr[-600:])
  law((place / "home/mine").exists() and (place / "home/mine.sh").exists(), "what it wrote into its own home is not there")
  law(not [*own.rglob("theirs*"), *own.glob("new*")], "it wrote into the home of the person", [*own.rglob("*")][:9])
