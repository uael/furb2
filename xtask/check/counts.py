"""counts.py: what each path of furb takes from the global allocator, and the lines of furb that take it.

  cargo xtask check counts             each path against its bound
  uv run xtask/check/counts.py key call      these paths alone, each with the functions that take the most. CARGO_PROFILE_DEV_DEBUG=line-tables-only in front names the lines, for a build of its own

The bounds stand in the tests that it runs. It exits 1 when one does not hold."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.counts]
# when = "change"
# builds = "tests"
# ///
import json, os, re, subprocess, sys
from kills import ROOT

PATHS = {"message": "a_message", "call": "a_step_with_an_call", "key": "a_key", "open": "an_open"}

FRAME = re.compile(r"(?m)^ +\d+: <?(.+)(?:\n +at (.+))?")
STD = {"core", "std", "alloc", "__rustc", "furb"}

def places(out, most=40):
  """The lines of furb that reached the allocator most, through which crate, how often and for how many bytes a round. An open has some 200, and the first of them make most of its calls."""
  found = {}
  for name, rounds, size, trace in re.findall(r"(?m)(?:^|\.\.\. )@(\w+) (\d+) (\d+)\n((?: .*\n)+)", out):
    frames = FRAME.findall(trace)
    own = next((n for n, (what, _) in enumerate(frames) if what.startswith("furb") and "::count::" not in what), len(frames) - 1)
    crates = (what.split("::")[0] for what, _ in reversed(frames[:own]))
    through = next((crate for crate in crates if crate not in STD and not re.search(r"[ \[(&]", crate)), "")
    one = found.setdefault(name, {}).setdefault((frames[own][1].split("crates/")[-1] or frames[own][0], through), [0, 0])
    one[0] += 1 / int(rounds); one[1] += int(size) / int(rounds)
  for name, all in found.items():
    lines = sorted(all.items(), key=lambda one: -one[1][0])
    for (place, through), (calls, size) in lines[:most]: yield f"  {name} {calls:8.2f} calls {size:9.0f} bytes  {place:<48} {through}"
    if rest := lines[most:]: yield f"  {name} {len(rest)} more places with {sum(calls for _, (calls, _) in rest):.0f} calls"

def main(names):
  if wrong := [name for name in names if name not in PATHS]: sys.exit(f"no path is named {', '.join(wrong)}: take {', '.join(PATHS)}")
  if names: os.environ["FURB_TRACE"] = "1"  # a trace has many lines, so these run one at a time
  words = ["--nocapture", *(["--test-threads", "1"] if names else []), *(f"counts::{PATHS[name]}" for name in names or PATHS)]
  built = os.environ.get("FURB_TESTS")  # what xtask/check/all.py built, since cargo waits while anybody builds in the same folder
  runs = [([program, *words], folder) for program, folder in json.loads(open(built).read())] if built else [(["cargo", "test", "-j", "4", "--workspace", "--no-fail-fast", "--", *words], ROOT)]
  got = [subprocess.run(run, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for run, folder in runs]
  text, wrong = "".join(one.stdout for one in got), any(one.returncode for one in got)
  told = re.findall(rf"(?m)(?:^|\.\.\. )( *(?:{'|'.join(PATHS)})\b.* calls.*)$", text)
  print(*told, *places(text), sep="\n")
  missing = {name for name in names or PATHS if not any(line.split(":")[0].strip() == name for line in told)}
  over = re.findall(r"(?m)^a \w+ takes .*", text)
  if wrong or missing: print(*over or [text[-1500:]], f"FAULT not counted: {sorted(missing)}" if missing else "", sep="\n")
  return bool(wrong or missing)

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
