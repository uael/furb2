"""live.py WORDS [SAY...]: play one session of the real daemon with a script in place of the model, and read what came of it.

WORDS is a file, or - for stdin. Its parts, each after a line with ---, are the replies in turn, and the last one comes again. The task has
the type str, so the script ends with answer(text). Then each SAY is said by a person. It prints the answer, each row of the log with why it
was cut, the calls that are open, the folders of jobs and what the daemon wrote, and it leaves nothing behind.

A case that needs more imports play() and gives it a function of the session, which runs after the answer: s.rows(sql), s.say(), s.until(),
s.end() and s.start() for a kill, s.place for its folder. It works on FURB, else on target/debug/furb."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb]  # no check: a person or a program calls it
# ///
import json, os, pathlib, shutil, sys, time
sys.dont_write_bytecode = True
import kills

def play(words, says=(), then=None, most=300, width=160):
  folder = kills.TMP / f"furb-live/{os.getpid()}"
  s = kills.Session(folder, 1)
  (folder / "h/kits/scripted/words").write_text(words)
  kills.TASK = [{"who": "check"}, {"key": "task", "to": "", "ask": "work", "answer_type": "str"}]
  s.start(); began = time.monotonic()
  try:
    s.until("door", 120, s.say).close()
    [(said,)] = s.until("answered", most, lambda: s.rows("select said from entry where kind = 'answer' and cause > 0"))
    print(f"answered after {time.monotonic() - began:.1f} s: {json.loads(said)[3]}")
    for n, text in enumerate(says):
      kills.TASK = [{"who": "ada"}, {"key": f"say{n}", "to": "", "say": text}]
      s.say().close(); s.until("message", 60, lambda: s.rows(f"select 1 from log where key like '%ada say{n}'"))
    if then: then(s)
    s.until("end of each call", 60, lambda: s.rows("select 1 where not exists (select 1 from call)"))
  except Exception as why: s.wrong.append(f"{type(why).__name__}: {why}")
  finally:
    s.end()
    for agent in sorted(p.parent.name for p in s.place.glob("*/log")):
      for row, cause, cut, said in s.rows("select row, cause, undone, said from entry order by row", agent): print(f"{'  ' * bool(cause)}{agent} {row} {said[:width]}{f' CUT: {cut[-width:]}' if cut else ''}")
      print("open", s.rows("select name from call", agent), "jobs", sorted(p.name for p in (s.place / agent / "jobs").iterdir()))
    print("wrong", s.wrong, "daemon", s.told() or "wrote nothing")
    shutil.rmtree(folder)
  return s.wrong

if __name__ == "__main__":
  if len(sys.argv) < 2: sys.exit(__doc__)
  sys.exit(bool(play(sys.stdin.read() if sys.argv[1] == "-" else pathlib.Path(sys.argv[1]).read_text(), sys.argv[2:])))
