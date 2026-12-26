"""times.py N COMMAND ..: how often a play or a law is red by chance. It runs so many times, four at once, so each has others beside it, and a red one shows what stood there.

uv run -q --no-project -p 3.14 --with pyte python -B check/times.py 12 python -B check/play.py work-day.beside
PYTHONPATH=check uv run -q --no-project -p 3.14 --with pyte python -B check/times.py 12 python -B ../furb-voice/check.py held"""
import concurrent.futures, re, subprocess, sys, time

def once(n):
  begun = time.monotonic()
  ran = subprocess.run(sys.argv[2:], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, errors="replace")
  why = (re.findall(r"(?m)^(?:RED|BLIND).*", ran.stdout) or [f"exit {ran.returncode}"])[0] if ran.returncode else ""
  print(f"{n} {why[:300] or 'holds'}, {time.monotonic() - begun:.0f} s" + f"\n{ran.stdout[-4000:]}" * bool(why and why not in seen), flush=True)
  seen.add(why)  # the same fault shows its page once
  return bool(why)

if __name__ == "__main__":
  if not sys.argv[2:]: sys.exit(__doc__)
  seen = set()
  with concurrent.futures.ThreadPoolExecutor(4) as pool: red = sum(pool.map(once, range(1, int(sys.argv[1]) + 1)))
  print(f"{red} of {sys.argv[1]} red")
  sys.exit(bool(red))
