def kitless(s):
  """With each kit off nothing answered. The room said so three times, named no way out, and went on waiting for a person after a kit had come from outside."""
  toml, script = s.folder / "h/furb.toml", s.folder / "h/kits/scripted"
  names = [one.parent.name for one in sorted((s.folder / "root/kits").glob("*/kit.toml"))]
  off = 'model = "scripted"\n' + "".join(f"kits.{name}.on = false\n" for name in [*names, "scripted"])
  (script / "words").write_text("say('here again')")
  s.rest(); toml.write_text(off); s.again()
  s.send({"key": "hi", "to": "main", "say": "hi"})
  name = s.question("I cannot go on: no kit that is on answers for the model scripted. Turn one on: /config kits.scripted.on true, or `furb config kits.scripted.on true` in a terminal. What now?")
  law(len(s.said("reply")) == 1, "it was tried", len(s.said("reply")), "times")
  toml.write_text(off.replace("kits.scripted.on = false", "kits.scripted.on = true"))
  s.until("an answer once the kit is there, with nobody pressing anything", 20, lambda: any(said[4] == "here again" for said in s.said("say")))
  law((name,) not in s.rows("select name from call"), "the question still stands")
