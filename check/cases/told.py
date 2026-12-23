def told(s):
  """What the program of a kit says that a model has, such as other kits and tools of its own, never reached a window that asked for the models."""
  kit = s.folder / "h/kits/tells"
  kit.mkdir()
  (kit / "kit.toml").write_text('about = "It answers."\ndefault = true\n[provider]\nmodels = ["told", "mute"]\nprogram = "tells.sh"\nwho = true\n')
  (kit / "tells.sh").write_text("""#!/bin/sh\necho '{"told": {"who": "ada", "has": {"deep": ["one", 1]}}, "mute": {"who": "bob"}}'\n""")
  (kit / "tells.sh").chmod(0o755)
  s.again()
  [got] = s.send({"look": "k", "models": True})
  has = {one["name"]: (one["who"], one.get("has", "nothing")) for one in got["models"] if one["kit"] == "tells"}
  law(has == {"told": ("ada", {"deep": ["one", 1]}), "mute": ("bob", None)}, "a window reads of the models", has)
