def leaving(s):
  """A good text of a kit was refused for all of a session, since a helper ended while the text was tried: its memory still waited for a file, and so it asked no model."""
  kit, kids = s.folder / "h/kits/tells", [f"kid{n}" for n in range(6)]
  kit.mkdir(); (kit / "kit.toml").write_text('about = "It tells."\ndefault = true\n'); (kit / "agent.py").write_text("N = 1\n"); s.again()
  s.answer(s.ask("a", "answer(1)")); s.rest()
  for kid in kids: s.send({"key": kid, "to": kid, "begin": {"model": "", "given": {}}})
  hold = "def hold():\n  asking.set(None)\n  call('bash', 'sleep 600', '', 600, me.cwd, before_reply=True)\ncontextvars.copy_context().run(hold)\nanswer(1)"  # as a kit that looks at files before each reply
  for kid in kids: s.answer(s.ask(f"hold {kid}", hold, to=kid), kid)
  (kit / "agent.py").write_text("N = 2\nfor _ in range(3_000_000): pass\n")  # so the trial in a new agent takes a while, and the kids go in it
  for kid in kids: time.sleep(0.4); s.send({"key": f"end {kid}", "to": kid, "end": "keep"})
  told = lambda: [said for said in s.said("message", calls=False) if "is not taken" in str(said)]
  s.until("the new text", 60, lambda: told() or [said for said in s.said("kit", calls=False) if "N = 2" in str(said)])
  law(not told(), "a good text is refused:", told())
