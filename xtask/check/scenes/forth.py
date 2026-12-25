import shutil, subprocess, sys
WORDS = 'say("heard")'
PLANT = '@on("drawn")\ndef lost(*_): state("draft").text = ""\n'

def forth(w):
  """An open window runs the furb of its session: a newer one, the one of before, and the next that lands. One that began while its session had gone back stayed on that build for good, and what a person set there was refused."""
  main = sys.modules["__main__"]
  w.until("to main +script"); w.type("half a wo"); w.until("half a wo")
  ready = w.base / "ready"; one = ready.resolve()
  def lands(word):
    new = one.with_name(word); shutil.copytree(one, new)
    path = new / "crates/furb-window/widgets/widgets.py"; text = path.read_text()
    assert (old := '("@", "files", "type @")') in text, "the foot has no such words, so this proves nothing"
    path.write_text(text.replace(old, f'("@", "{word}", "type @")'))
    if word == "deeds": (fresh := new / "kits/fresh").mkdir(); (fresh / "kit.toml").write_text('about = "of the newest alone"\n[settings.loud]\nabout = "how loud"\ndefault = 1\ntype = "number"\n'); (fresh / "agent.py").write_text('"""fresh: of the newest alone."""\n')
    (link := w.base / "next").symlink_to(new); link.replace(ready)
    w.until(f"@ {word}")
  lands("orders"); w.type("rd"); w.until("half a word")
  env = {name: value for name, value in main.around(w.base).items() if name != "FURB_ROOT"}
  back = subprocess.run([ready / "furb", "rollback"], cwd=w.room, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=main.LAST)
  assert not back.returncode, back.stdout + back.stderr
  w.until("@ files"); w.until("half a word"); w.rest(1); w.kill(); w.open(); w.until("@ files"); w.until("half a word"); w.rest(1)
  lands("deeds"); w.until("half a word"); w.rest(0.5)
  w.type("\x15/config kits.fresh.loud 7\r"); w.until("7"); w.rest(1)
  assert "fresh" in (w.base / "home/furb.toml").read_text(), "a setting that the newest alone knows was refused:\n" + w.text()
