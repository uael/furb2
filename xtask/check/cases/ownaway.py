def ownaway(s):
  """furb that began while a pull moved its files ended at once with `no folder above .. holds crates/furb-agent/text/engine.py`. It looks for them for a moment, and one with no folder at all still says so."""
  import kills, subprocess
  top = s.folder / "app"; text = top / "crates/furb-agent/text/engine.py"
  text.parent.mkdir(parents=True); kills.clone(top / "furb", 1)
  env = {name: value for name, value in s.env.items() if name[:4] != "FURB"}
  begins = lambda: subprocess.Popen([top / "furb", "--version"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  one = begins(); said = one.communicate(timeout=60)[0]
  law(one.returncode == 1 and "no folder above" in said, "a furb with no folder ends with", one.returncode, said)
  for _ in range(5):
    text.unlink(missing_ok=True); one = begins()
    try: one.wait(0.2)
    except subprocess.TimeoutExpired: pass
    text.write_text(""); said = one.communicate(timeout=60)[0]
    law(one.returncode == 0 and said.startswith("furb "), "while its files are away for a moment furb ends with", one.returncode, said)
