def farset(s):
  """Six agents waited for a model at its limit. A person set another one, and two of them never heard of it, since their memory was put away while the reply stood open."""
  import time
  toml = s.folder / "h/furb.toml"
  law(s.answer(s.ask("a", "await start_agent('far')\nanswer(1)")) == 1, "no agent began"); s.rest()
  (s.folder / "h/kits/scripted/words").write_text("pass\n\fanswer(7)")
  id, opened = s.ask("b", to="far"), "select 1 from call where name like 'reply%'"
  s.until("reply that waits", 30, lambda: s.rows(opened, "far"))
  time.sleep(14)  # its sandbox goes after 10 s with nothing to hear, and no file says so. When it is late this proves nothing and fails nothing, and the planted fault tells that
  toml.write_text("close = 11\n" + toml.read_text())
  s.until("setting in its log", 30, lambda: s.rows("""select 1 from entry where said like '["set","close",11%'""", "far"))
  law(s.rows(opened, "far"), "its reply ended, so this proves nothing")
  for n in range(4): (s.folder / f"go{n}.1").touch()
  law(s.answer(id, "far") == 7, "it answers", s.said("answer", "far"))
