import subprocess
from breaks import FURB

def reasked(s):
  """A script that was cut asked furb again, and the model did all of the work a second time: with a key of its own it gets the answer of the first try."""
  (s.folder / "h/kits/scripted/words").write_text("await bash('echo once >> did; until [ -e go ]; do sleep 0.1; done')\nanswer('all is done')")
  begin = lambda *words: subprocess.Popen([FURB, *words], cwd=s.work, env=s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  def end(one):
    out, err = one.communicate(timeout=60)
    return one.returncode, out.strip(), err.strip()
  words = "ask", "--key", "nightly", "do the work"
  cut = begin(*words)
  s.until("the work", 60, lambda: s.file("did"))
  cut.kill(); cut.communicate()
  s.again()  # and the machine went down as well
  again = begin(*words)
  (s.work / "go").write_text("")
  law((got := end(again)) == (0, "all is done", ""), "asked again while the work ran it gives", got)
  law((got := end(begin(*words))) == (0, "all is done", ""), "asked again after the answer it gives", got)
  law(s.file("did") == "once\n", "the work was done", s.file("did"))
  law((got := end(begin(*words[:3], "other work")))[0] == 1 and "another event" in got[2], "the same key for other words gives", got)
  for n in range(2): law((got := end(begin("say", "--key", "count", "/bash echo x >> counted; echo said"))) == (0, "said", ""), f"a command with a key gives at try {n + 1}", got)
  law(s.file("counted") == "x\n", "a command with a key ran", s.file("counted"))
  law((got := end(begin("ask", "--key", "", "x")))[0] == 1, "an empty key gives", got)
