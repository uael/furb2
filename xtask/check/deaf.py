"""deaf: does a window that somebody opens to look never open the microphone of the person who works at this machine?

One tried `/resume ` on a live session: the space at its end never went up, so furb took it for held, and wrote what was said in the room. It opens no microphone itself: it asks the
system what a program inside of each wall of xtask/check/eye.py may do."""
# /// script
# requires-python = ">=3.9"
# [tool.furb.deaf]
# when = "change"
# reads = ["xtask/check/eye.py", "xtask/check/deaf.py"]
# ///
import pathlib, re, subprocess, sys
EYE = (pathlib.Path(__file__).parent / "eye.py").read_text()
ASKS = """import ctypes, os; print(ctypes.CDLL("/usr/lib/libSystem.B.dylib").sandbox_check(os.getpid(), b"device-microphone", 0))"""

def hears(wall):
  """Whether a program behind this wall may open the microphone."""
  return subprocess.run(["/usr/bin/sandbox-exec", "-p", wall, sys.executable, "-c", ASKS], capture_output=True, text=True, timeout=20).stdout.strip() != "1"

def main():
  if sys.platform != "darwin": return print("a wall of this kind is of macOS alone")
  walls = re.findall(r"""(?:HELD = \"{3}|wall = f')(\(version 1\).*)""", EYE)
  heads = [re.match(r"\(version 1\)\(allow default\)(\(deny device-microphone\))?", wall)[0] for wall in walls]
  faults = [f"FAULT a window behind {wall[:90]} may hear the person" for wall, head in zip(walls, heads) if hears(head)]
  if len(walls) != 2: faults.append(f"FAULT {len(walls)} walls stand in eye.py, and not that of a bed and that of a live window")
  if not hears("(version 1)(allow default)"): faults.append("FAULT not seen: a wall that lets the microphone be opened")
  print(*faults, f"{len(walls)} walls, 1 planted fault: {len(faults)} faults", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
