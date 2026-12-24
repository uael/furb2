import subprocess
from kills import FURB

def unasked(s):
  """`furb ask` waited for ever once somebody else had stopped its question."""
  (s.folder / "h/kits/scripted/words").write_text("await asyncio.sleep(60)")
  p = subprocess.Popen([FURB, "ask", "hi"], cwd=s.work, env=s.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
  try:
    s.until("the ask", 20, lambda: s.said("ask", calls=False)); [(row,)] = s.rows("select max(row) from entry where kind = 'ask'")
    s.send({"key": "x", "to": "main", "stop": f"ask{row}"})
    code = p.wait(10); told = p.stdout.read(); law(code == 1 and "stop" in told, "it ends with", code, told)
  finally: p.kill()
