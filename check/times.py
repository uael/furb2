"""times.py N COMMAND ..: how often a play or a law is red by chance. It runs so many times, four at once, so each has others beside it, and a red one shows what stood there.

uv run -q --no-project -p 3.14 --with pyte python -B check/times.py 12 python -B check/play.py work-day.beside
PYTHONPATH=check uv run -q --no-project -p 3.14 --with pyte python -B check/times.py 12 python -B ../furb-voice/check.py held"""
import concurrent.futures, re, subprocess, sys, time

def once(n):
  begun = time.monotonic()
  ran = subprocess.run(sys.argv[2:], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, errors="replace")
  why = (re.findall(r"(?m)^(?:RED|BLIND).*", ran.stdout) or [f"exit {ran.returncode}"])[0] if ran.returncode else ""
  return n, why, time.monotonic() - begun, ran.stdout[-4000:]

if __name__ == "__main__":
  if not sys.argv[2:]: sys.exit(__doc__)
  seen = []
  with concurrent.futures.ThreadPoolExecutor(4) as pool:
    for one in concurrent.futures.as_completed([pool.submit(once, n) for n in range(1, int(sys.argv[1]) + 1)]):
      n, why, took, page = one.result()
      print(f"{n} {why[:300] or 'holds'}, {took:.0f} s" + f"\n{page}" * bool(why and why not in seen), flush=True)  # the same fault shows its page once
      seen.append(why)
  print(f"{sum(map(bool, seen))} of {len(seen)} red")
  sys.exit(any(seen))
