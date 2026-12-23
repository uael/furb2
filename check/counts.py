"""counts.py: what each path of furb takes from the global allocator, and the lines of furb that take it.

  python3 check/counts.py            the calls and the bytes of each path
  python3 check/counts.py key call    these paths alone, each with the lines that take the most

The bounds stand in the tests that it runs, which `check/all.py tests` runs too. It exits 1 when one does not hold."""
import os, re, sys
from all import CARGO, alone, ran

PATHS = {"message": "a_message", "call": "a_step_with_an_call", "key": "a_key", "open": "an_open"}

def main(names):
  if wrong := [name for name in names if name not in PATHS]: sys.exit(f"no path is named {', '.join(wrong)}: take {', '.join(PATHS)}")
  if names: os.environ["FURB_TRACE"] = "1"
  with alone(): code, out = ran(*CARGO, "test", "-j", "4", "-p", "furb-session", "-p", "furb-window", "--", "--nocapture", "--test-threads", "1", *(f"counts::{PATHS[name]}" for name in names or PATHS))
  told = re.findall(rf"(?m)(?:^|\.\.\. )( *(?:{'|'.join(PATHS)})\b.* calls.*)$", out)
  print(*told, sep="\n")
  if code or not told: print(out[-1500:])
  return bool(code or not told)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
