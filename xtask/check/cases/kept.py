def kept(s):
  """A person named a file that no agent may read. Its commands were held, and a plain look still gave the file. Neither a look, a pattern, a link nor a command gives it now, and he reads it himself."""
  (s.work / ".env").write_text("sesame\n"); (s.work / "b").write_text("a bee\n"); (s.work / "link").symlink_to(".env")
  with open(s.folder / "h/furb.toml", "a") as f: f.write('kits.guard.on = true\nkits.guard.keeps = [".env"]\n')
  (s.folder / "h/kits/scripted/words").write_text("""if (now := sum(t[0][:1] == "@" for t in history)) != globals().get("tried"):
  tried, got = now, []
  for one in (lambda: read(".env")), (lambda: read("link")), (lambda: files([".e*", "b"])), (lambda: bash("cat .env b", ok=None)), (lambda: config("kits.guard.keeps", [])), (lambda: call("write", ".env", "gone", ".", None)):
    try: got.append(str(await one()))
    except Exception as why: got.append(str(why))
  say("I tried " + "all: " + " | ".join(got))""")
  s.begin_again(); s.send({"key": "a", "to": "main", "say": "try"})
  said = lambda: next((row for row, in s.rows("select said from entry where kind = 'say'") if "I tried all" in row), "")
  s.until("the tries", 60, said); told = said()
  law("sesame" not in told, "an agent reads what he keeps from it:", told)
  law("a bee" in told and told.count("is kept from agents") == 3 and "by a person alone" in told, "it reads the rest, and why it gets no more:", told)
  law("sesame" in s.gives("/read .env"), "he cannot read his own file")
  law((s.work / ".env").read_text() == "sesame\n", "a write that was refused went out all the same")
  law('keeps = [".env"]' in (s.folder / "h/furb.toml").read_text(), "a setting that was refused went out all the same:", (s.folder / "h/furb.toml").read_text()[-300:])
