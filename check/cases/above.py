def above(s):
  """The rules of the folders above the working folder reached no request of a model, also when they changed later."""
  (s.folder / "AGENTS.md").write_text("Rule one of above.\n")
  told = lambda n: s.answer(s.ask(f"told{n}", "await asyncio.sleep(0.3)\nanswer([[a, b] for a, b in history + inbox if a.endswith('/AGENTS.md')])"))
  s.send({"key": "forget", "to": "main", "command": "/forget keep=[] in short"})
  s.until("the file above", 20, lambda: any("Rule one" in text for _, text in told(time.monotonic())))
  [name] = {name for name, text in told("name") if "Rule one" in text}
  law(name[:1] in "~/" and ".." not in name, "the file above has the name", name)
  (s.folder / "AGENTS.md").write_text("Rule two of above.\n")
  law(any(a == f"from {name}" and "+Rule two" in text for a, text in told("later")), "after a change the agent reads", told("again"))
