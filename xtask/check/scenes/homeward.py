import json, os, shutil, subprocess, sys
NEEDS = ["invite"]
WORDS = 'say("heard")'
KITS = "he comes in by /invite"
PLANT = '@on("drawn")\ndef _(*_): brought.get(("key", "f12"), [])[:] = []\n'  # the press leads nowhere

def homeward(w):
  """From a session on another machine a press of his opens one of his own machine. The window refused that word there, so the only way back was `furb` in another terminal."""
  main = sys.modules["__main__"]
  w.until("to main +script")
  far = w.guest("bob"); shutil.copytree(w.base / "home/kits", w.base / "bob/kits", dirs_exist_ok=True); shutil.copy(w.base / "home/furb.toml", w.base / "bob"); far.until("to main +script")  # a window takes the kits of its own machine
  own = w.base / "ownroom"; own.mkdir(); env = {**main.around(w.base), "FURB_ROOT": os.environ.get("FURB_ROOT") or str(main.ROOT), **far.env}
  begun = subprocess.run([main.FURB, "say", "/run 40 + 2"], cwd=own, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=main.LAST)
  assert begun.stdout == "42\n", begun.stdout + begun.stderr
  (id,) = [one.name for one in (w.base / "bob/sessions").iterdir() if (one / "build.json").exists()]
  kit = w.base / "bob/kits/way"; kit.mkdir()
  (kit / "kit.toml").write_text('about = "the way home"\ndefault = true\n')
  (kit / "window.py").write_text(f'@key("f12")\ndef homeward(): do("session", {json.dumps(id)})\n@wrap("top")\ndef _(top): return column(top, "the way home is f12")\n')
  far.until("the way home is f12"); far.type("\x1b[24~")
  far.until("ownroom")
