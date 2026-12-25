"""real: the same moments of furb and of other programs as a real terminal shows them, for a comparison that no drawing of ours can give. macOS alone, with Ghostty.

  uv run -q --no-project xtask/check/real.py OUT furb opencode claude pi codex crush herdr [STEP...]

Each program runs in a pty by the steps of eye.py, with the stand-ins of beside.py for the models, and each byte that it writes goes to one window of Ghostty at once.
A step can end with `::NAME`, and then OUT/PROGRAM-NAME.png is that window right after it, at full size. `::NAME::SECONDS` films it from before the step on: OUT/PROGRAM-NAME/ gets each new
frame with its time in its name, and the line of the step tells how many came and how far apart. OUT/PROGRAM-NAME/key holds the ms from the first frame to the step. `roll=110` turns the wheel up 110 times at 120 a second, `roll=-60` down.
LONG=1 gives an answer of 120 parts, for a scroll. FURB_ROOT names another tree. The window stays open for the next run, for 20 minutes at most, and `real.py end` closes it.
It begins behind the other programs. The images hold only that window, also while others cover it."""
# /// script
# requires-python = "==3.14.*"
# dependencies = ["pyte", "pillow", "freetype-py", "uharfbuzz", "pyobjc-framework-Quartz"]
# [tool.furb]  # no check: who judges the window calls it
# ///
import http.server, os, pathlib, pty, re, shutil, socket, subprocess, sys, tempfile, threading, time, types

AT, HOME, TITLE = "/tmp/furb-mirror.sock", pathlib.Path("/tmp/furb-mirror"), "furb-eyes"
STEPS = ["wait=0::start", "type=repair the sum::typed", "keys=<enter>", "until=The function subtracts", "wait=2.5::works", "until=(?s)adds now.*others", "wait=1.5::answer", "type=/::commands"]
MIRROR = """import os, socket, sys, tty
if os.path.exists(sys.argv[1]): os.unlink(sys.argv[1])
tty.setraw(0)
s = socket.socket(socket.AF_UNIX); s.bind(sys.argv[1]); s.listen(64); s.settimeout(1200)  # with a line of 1 the third who came was refused, and took the window for missing. After 20 minutes with nobody it goes: two stood for a day
while True:
  c, _ = s.accept(); c.settimeout(None)
  try:  # one who left while he stood in line ended the window for all
    size = os.get_terminal_size(); c.sendall(f"{size.columns}x{size.lines}\\n".encode())
    while got := c.recv(1 << 16): os.write(1, got)
  except OSError: pass
"""
FILM = """import AVFoundation
import CoreImage
import ScreenCaptureKit
final class Out: NSObject, SCStreamOutput, @unchecked Sendable {
  let folder: String, context = CIContext(), space = CGColorSpace(name: CGColorSpace.sRGB)!
  var times: [Double] = []
  init(_ folder: String) { self.folder = folder }
  func stream(_ s: SCStream, didOutputSampleBuffer b: CMSampleBuffer, of type: SCStreamOutputType) {
    guard type == .screen, let info = (CMSampleBufferGetSampleAttachmentsArray(b, createIfNecessary: false) as? [[SCStreamFrameInfo: Any]])?.first,
      let raw = info[.status] as? Int, SCFrameStatus(rawValue: raw) == .complete, let pixels = b.imageBuffer else { return }
    times.append(CMSampleBufferGetPresentationTimeStamp(b).seconds)
    let name = String(format: "%@/%04d-%06.0fms.jpg", folder, times.count, (times.last! - times[0]) * 1000)
    try? context.writeJPEGRepresentation(of: CIImage(cvPixelBuffer: pixels), to: URL(fileURLWithPath: name), colorSpace: space, options: [:])
  }
}
let args = CommandLine.arguments, out = Out(args[3])
try? FileManager.default.createDirectory(atPath: args[3], withIntermediateDirectories: true)
let all = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: false)
guard let window = all.windows.first(where: { $0.windowID == CGWindowID(args[1])! }) else { print("no such window"); exit(1) }
let config = SCStreamConfiguration()
config.width = Int(window.frame.width); config.height = Int(window.frame.height)
config.minimumFrameInterval = CMTime(value: 1, timescale: 120); config.queueDepth = 8; config.showsCursor = false
let stream = SCStream(filter: SCContentFilter(desktopIndependentWindow: window), configuration: config, delegate: nil)
try stream.addStreamOutput(out, type: .screen, sampleHandlerQueue: DispatchQueue(label: "frames", qos: .userInteractive))
try await stream.startCapture()
for _ in 0..<1000 where out.times.isEmpty { try await Task.sleep(for: .milliseconds(10)) }  // on a busy machine the first frame came seconds after the start, so the step was over before the film began
print("films"); fflush(stdout)
try await Task.sleep(for: .seconds(Double(args[2])!))
try await stream.stopCapture()
let gaps = zip(out.times.dropFirst(), out.times).map { ($0 - $1) * 1000 }.sorted()
print("\\(out.times.count) frames" + (gaps.isEmpty ? "" : String(format: ", %.1f ms apart at the median, %.1f at most", gaps[gaps.count / 2], gaps.last!)) + (out.times.first.map { String(format: ", from %.4f", $0) } ?? ""))
"""

def window():
  import Quartz
  for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionAll, 0):
    at = w["kCGWindowBounds"]
    if w.get("kCGWindowOwnerName") == "Ghostty" and w.get("kCGWindowName") == TITLE and at["Width"] > 300 and at["Height"] > 200: return w["kCGWindowNumber"]
def mirror(size):
  """The way into that window, which begins when none is open. It gets a folder to open with its start: an app that `open -g` starts with none has no window before it was active once, and a second `open` for it brought none in three starts of three.
  So the program at the front stays there. `open` by its whole path, since eye.py puts a stand-in of that name into PATH: for a day no window came."""
  s = socket.socket(socket.AF_UNIX)
  try: s.connect(AT)
  except OSError:
    HOME.mkdir(exist_ok=True); (HOME / "mirror.py").write_text(MIRROR)
    if not os.path.exists("/Applications/Ghostty.app"): sys.exit("Ghostty is not in /Applications, and a comparison needs a real terminal")
    subprocess.run(["/usr/bin/open", "-g", "-n", "-a", "Ghostty", str(HOME), "--args", "--config-default-files=false", "--window-save-state=never", f"--window-width={size[0]}", f"--window-height={size[1]}", "--window-padding-x=0", "--window-padding-y=0",
                    "--font-size=13", "--background=14191f", f"--title={TITLE}", "--confirm-close-surface=false", "--quit-after-last-window-closed=true", "--macos-titlebar-style=hidden", f"--command=/usr/bin/python3 {HOME}/mirror.py {AT}"], check=True)
    for _ in range(600):  # at a load of 300 it came 30 s after its start
      time.sleep(0.1)
      try: s.connect(AT); break
      except OSError: s.close(); s = socket.socket(socket.AF_UNIX)
    else: sys.exit("no window of Ghostty came")
  return s, tuple(map(int, s.recv(99).decode().split("x")))

def film(path, seconds):
  if not (HOME / "film").exists() or (HOME / "film.swift").read_text() != FILM:
    HOME.mkdir(exist_ok=True); (HOME / "film.swift").write_text(FILM)
    subprocess.run(["swiftc", "-O", str(HOME / "film.swift"), "-o", str(HOME / "film")], check=True, stderr=subprocess.DEVNULL)
  shutil.rmtree(path, ignore_errors=True)  # the frames of an older film stood among the new ones, and two judges would have read both as one
  made = subprocess.Popen([str(HOME / "film"), str(window()), seconds, str(path)], stdout=subprocess.PIPE, text=True)
  made.stdout.readline(); time.sleep(0.2)
  return made

def main(out, words):
  import beside, eye
  names = [w for w in words if not re.match(r"\w+=", w)] or ["furb", *beside.RIVALS]
  steps = [w for w in words if re.match(r"\w+=", w)] or STEPS
  beside.REPLIES[1] = beside.REPLIES[1][0], "sleep 6; echo '1 passed'"
  if os.environ.get("LONG"):
    beside.REPLIES[:] = [("I read the account first.", "echo read"), ("\n\n".join(f"Part {n} of the account says what was seen on day {n}, which file it touched and why the test of that day held in the end." for n in range(1, 121)) + "\n\nThat is all of it.", "")]
    beside.time = types.SimpleNamespace(sleep=lambda s: time.sleep(s / 10), monotonic=time.monotonic)
  ours = "\n---\n".join((f"say({text!r})\n" + (f"print(await bash({command!r}, ok=(0, 1)))" if command else "")) for text, command in beside.REPLIES)
  to, size = mirror((140, 44))
  out.mkdir(parents=True, exist_ok=True)
  mine, fork, take = set(), pty.fork, os.read
  def forked():
    pid, fd = fork()
    if pid: mine.add(fd)
    return pid, fd
  def taken(fd, n):
    got = take(fd, n)
    if fd in mine: to.sendall(got)
    return got
  pty.fork, os.read = forked, taken
  for name in names:
    if name in beside.RIVALS and not shutil.which(name): print(f"{name}: it is not on this machine"); continue
    mine.clear(); to.sendall(b"\x1b[<u\x1b[?1049l\x1bc")
    if name in beside.RIVALS:
      base = pathlib.Path(tempfile.mkdtemp(prefix="beside-", dir="/tmp")).resolve()
      (base / "home").mkdir(); (base / "room").mkdir()
      server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), beside.Stand)
      threading.Thread(target=server.serve_forever, daemon=True).start()
      start, env, ready = beside.RIVALS[name](base / "home", base / "room", f"http://127.0.0.1:{server.server_port}")
      w = beside.terminal()(start, base / "room", env, size)
    else: ready, w = r"to main|● script", eye.staged((ours, False), size, outside=False)
    hand, step = eye.Hand(w), "its start"
    hand.most = 40
    try:
      w.until(ready, 40); hand.rest(0.3, 2)
      for one in steps:
        step, kept, seconds = (one.split("::") + ["", ""])[:3]
        films, pressed = film(out / f"{name}-{kept}", seconds) if seconds else None, time.monotonic()  # a frame bears its time on the same clock
        if step[:5] == "roll=":
          began, turns = time.monotonic(), int(step[5:])
          for n in range(abs(turns)):
            os.write(w.fd, b"\x1b[<%d;40;15M" % (64 if turns > 0 else 65))
            while (left := began + (n + 1) / 120 - time.monotonic()) > 0: w.read(left)
          hand.rest(0.3, 2)
        else: hand.play([step])
        if films:
          while films.poll() is None: w.read(0.03)
          said, _, first = films.stdout.read().strip().partition(", from ")
          if first: (out / f"{name}-{kept}/key").write_text(f"{(pressed - float(first)) * 1000:.0f}")  # without it a judge took a film that began later for a slower answer
          print(f"{name}: {step}: {said}")
        if kept:
          time.sleep(0.25)
          for _ in range(20):  # on a busy machine it now and then says "could not create image from window", and holds a moment later
            if not subprocess.run(["screencapture", "-x", "-o", "-l", str(window()), str(out / f"{name}-{kept}.png")]).returncode: break
            time.sleep(0.5)
          else: raise OSError("screencapture gave no picture of the window in 20 tries")
      print(f"{name}: {len(steps)} steps")
    except (AssertionError, ValueError, OSError) as why: print(f"{name}: failed at {step}: {str(why)[:700]}")
    finally: w.over()

if __name__ == "__main__":
  if len(sys.argv) < 2: sys.exit(__doc__)
  if sys.argv[1] == "end": sys.exit(subprocess.run(["pkill", "-f", "[-]-title=furb-eyes"]).returncode)
  main(pathlib.Path(sys.argv[1]).expanduser().resolve(), sys.argv[2:])
