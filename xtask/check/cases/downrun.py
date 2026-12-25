import subprocess, sys

def downrun(s):
  """The host of a model was down, and `furb run` said nothing for a quarter of an hour. Its daemon knew why all the time."""
  import shutil
  home = s.folder.parents[2] / f"furb-{os.getpid()}d"  # a session of a run has a longer name, and the path of its socket has a bound
  shutil.copytree(s.folder / "h", home, ignore=shutil.ignore_patterns("sessions", "*.part", "*.new"))
  script = lambda tries: (home / "kits/scripted/script.py").write_text(f"""#!{sys.executable}
import json, time
for n in range(1, {tries}):
  print(json.dumps({{"waits": f"busy: the house is full. Try {{n + 1}} comes soon", "until": time.time() + 0.05, "tries": n}}), flush=True); time.sleep(0.05)
print(json.dumps({{"text": "answer('it came')"}}), flush=True)
print(json.dumps({{"done": {{"used": 9}}}}), flush=True)
""")
  def run():
    got = subprocess.run([s.program, "run", "go"], cwd=s.work, env=s.env | {"FURB_HOME": str(home)}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=90)
    return got.returncode, got.stdout.strip(), got.stderr
  try:
    script(4); code, out, told = run()
    law((code, out) == (0, "it came") and told.count("the house is full") == 3, "with a host that comes back it ends with", code, out, told[-900:])
    script(4000); code, out, told = run()
    law(code == 1 and not out and "the house is full" in told and "this run ends" in told, "with a host that is down it ends with", code, out, told[-900:])
  finally: shutil.rmtree(home, ignore_errors=True)
