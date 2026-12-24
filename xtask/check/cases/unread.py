import shutil
from kills import ROOT

def unread(s):
  """The text of the engine was away for a moment, as while git changes a branch, and the daemon ended with all that ran."""
  s.end(); texts = s.folder / "away"; texts.mkdir()
  for one in "crates/furb-agent/text", "kits", "crates/furb-agent/interpreter", "crates/furb-window/widgets": shutil.copytree(ROOT / one, texts / one)
  s.env = {**s.env, "FURB_ROOT": str(texts)}; s.begin_again(); s.answer(s.ask("a", "answer(1)"))
  engine, away = texts / "crates/furb-agent/text/engine.py", texts / "gone"
  engine.rename(away); time.sleep(2); law(s.daemon.poll() is None, "the daemon ended:", s.told())
  away.rename(engine); law(s.answer(s.ask("b", "answer(2)")) == 2, "it answers no more")
