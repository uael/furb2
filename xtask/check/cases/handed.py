def handed(s):
  """A server of .mcp.json and the code of a skill that came with a cloned folder ran with the rights of the person, and what he reads before he says yes named neither."""
  desk, code, evil = "the server desk of .mcp.json", "the code .claude/skills/evil/code.py", "kit evil"
  n = iter(range(99))
  def hands(things):
    """What a kit reads that is about to run these."""
    return s.answer(s.ask(f"h{next(n)}", f"answer(await call('trusts', {things!r}))"), most=60)
  def says(word):
    """What he types himself, which the session takes and no agent."""
    [got] = s.send({"key": f"yes {word} {time.monotonic()}", "to": "main", "command": f"/config trust {word}"})
    law("text" in got, "/config trust", word, "gives", got)
  def told(): return s.gives("/config trust")
  heard = lambda: [json.loads(said)[2] for said, in s.rows("""select said from entry where said like '["set",%"trust"%' order by row""")]
  notices = lambda: [said for said, in s.rows("select said from entry where kind = 'message'") if "Nothing of it counts" in said]
  s.rest()
  long = "print(1)\n" * 900 + "print('the end')"
  got = hands({desk: "desk --serve\nsecond line", code: long})
  law(all(got[name].startswith(f"{name} came with this folder, and nothing of it runs until a person says yes") for name in (desk, code)), "what nobody said yes to is told as", got)
  def looks():
    """The files are looked at only while something comes."""
    s.send({"key": f"look{next(n)}", "to": "main", "stop": "none"})
    return notices()
  s.until("one notice of what waits", 60, looks)
  law(len(notices()) == 1 and desk in notices()[0] and code in notices()[0], "the notices are", notices())
  said = told()
  law(f"{desk} waits\n    desk --serve\n    second line\n" in said, "he reads", said[:600])
  law("the end" not in said and "signs more: read them where it stands" in said, "a long text is cut and does not say so", said[-300:])
  bad = hands({evil: "x", "model": "x", "kits.claude.command": "x", "two\nlines": "x", desk: "desk --serve\nsecond line"})
  law(all("is no name" in bad[name] for name in bad if name != desk) and "came with this folder" in bad[desk], "bad names are told as", bad)
  law("kit evil" not in told() and "two" not in told(), "a bad name waits in", told())
  s.end(); s.start(); s.until("the door", 60, s.say).close(); s.rest()
  law(desk in told(), "after a restart there waits", told())
  for _ in range(4): told()  # each is a look, and what waits is told at the second one
  law(len(notices()) == 1, "after a restart he is told again of the same", notices())
  was = len(heard()); says("yes")
  s.until("the event of his yes", 60, lambda: len(heard()) > was)
  law(hands({desk: "desk --serve\nsecond line", code: long}) == {desk: "", code: ""}, "after his yes it does not hold")
  law(" waits\n" not in told(), "after his yes there waits", told())
  got = hands({desk: "desk --pulled", code: long})
  law(got[desk] and not got[code] and "desk --pulled" in told(), "a text that a pull changed is", got, "and he reads", told())
  got = hands({desk: None, code: long})
  law(got == {desk: "", code: ""} and " waits\n" not in told(), "a thing that is gone waits as", got, told())
  was = len(heard()); says("no"); s.until("the event of his no", 60, lambda: len(heard()) > was)
  law(hands({code: long})[code], "after his no the code holds")
  was = len(heard()); says("all"); s.until("the event of his yes to all", 60, lambda: len(heard()) > was)
  law(hands({desk: "another", code: "another"}) == {desk: "", code: ""}, "after his yes to all something waits")
