def streams(s):
  """A command that floods its output says one line among its errors: the agent reads that line alone, while the command still runs, and of the flood what it picks."""
  id = s.ask("a", """job = bash("(echo 'a word is missing' >&2; seq 90000; while ! test -f go; do sleep 0.01; done) 2> $TMPDIR/err", show=grep("^90000$"))
wrong = await bash("until grep -s . $TMPDIR/err; do sleep 0.01; done", show=span())
runs = not job.done()
await bash("touch go")
out = await job
answer([runs, wrong.strip(), len(out.lines), "a word" in out])""")
  law(s.answer(id) == [True, "a word is missing", 90000, False], "the program knows", s.said("answer"))
  s.rest()
  law(s.answer(s.ask("b", "answer([sum(t[1].count('8999' + '9') for t in history), sum(t[1].count('\\n90000') for t in history)])")) == [0, 1], "the agent reads of the flood", s.said("answer"))
