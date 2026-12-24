def kitgone(s):
  """The folder of one kit of the build went away under a session. The kit was off, its verbs were gone, and no line said so, or how it comes back."""
  kit, away = s.folder / "root/kits/plan", s.folder / "away"
  off = lambda: [said for said, in s.rows("select said from entry where kind = 'kit'") if json.loads(said)[1:] == ["plan", None]]
  law(s.answer(s.ask("a", "answer('plan' in kits)")) is True, "the kit is not on, so this proves nothing"); s.rest()
  kit.rename(away)
  said = lambda: "so the kit plan is off" in (told := s.gives("/config")) and "kits/plan/kit.toml" in told
  s.until("a line on the kit that is gone", 60, said)
  s.answer(s.ask("b", "answer(1)")); s.until("the end of the kit in the agent", 60, off); law(said(), "once the kit was off the line was gone")
  away.rename(kit); s.until("the end of that line", 60, lambda: not said())
  law(s.answer(s.ask("c", "answer('plan' in kits)")) is True, "the kit is back, and the agent has it not")
