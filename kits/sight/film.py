"""The frames of a film as PNG files that a terminal draws, made once by what the machine has for that: ffmpeg, macOS itself, or ImageMagick for a GIF."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
import see

MOST, WIDE = 64, 360  # frames of one film, and their pixels
MAC = r"""ObjC.import('AppKit'); ObjC.import('AVFoundation'); ObjC.import('CoreMedia')
function run([path, out, most, wide]) {
  const keep = (rep, n) => rep.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $()).writeToFileAtomically(`${out}/${String(n).padStart(3, '0')}.png`, true)
  if (/\.gif$/i.test(path)) {
    const rep = $.NSBitmapImageRep.imageRepWithContentsOfFile(path), many = rep.valueForProperty('NSImageFrameCount').js, step = Math.ceil(many / most)
    let long = 0
    for (let n = 0; n < many; n++) {
      rep.setPropertyWithValue('NSImageCurrentFrame', n); long += rep.valueForProperty('NSImageCurrentFrameDuration').js
      if (n % step == 0) keep(rep, n / step)
    }
    return long / Math.ceil(many / step)
  }
  const film = $.NSClassFromString('AVURLAsset').assetWithURL($.NSURL.fileURLWithPath(path)), long = $.CMTimeGetSeconds(film.duration), made = $.NSClassFromString('AVAssetImageGenerator').assetImageGeneratorWithAsset(film)
  if (!(long > 0)) return 0
  const each = Math.max(1 / 8, long / most)
  made.appliesPreferredTrackTransform = true; made.maximumSize = {width: +wide, height: +wide}
  made.requestedTimeToleranceBefore = made.requestedTimeToleranceAfter = $.CMTimeMakeWithSeconds(each / 2, 600)
  for (let n = 0; n * each < long && n < most; n++) {
    const one = made.copyCGImageAtTimeActualTimeError($.CMTimeMakeWithSeconds(n * each, 600), null, null)
    keep($.NSBitmapImageRep.alloc.initWithCGImage(one), n)
  }
  return each
}"""


def ran(*words):
  return subprocess.run(words, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60).stdout.decode(errors='replace')


def by_ffmpeg(path, out):
  long = re.search(r'Duration: (\d+):(\d+):([\d.]+)', ran('ffmpeg', '-hide_banner', '-i', path))
  if not long:
    return 0
  each = max(1 / 8, (int(long[1]) * 3600 + int(long[2]) * 60 + float(long[3])) / MOST)
  ran('ffmpeg', '-v', 'error', '-i', path, '-vf', "fps=%f,scale='min(%d,iw)':-2" % (1 / each, WIDE), '-frames:v', str(MOST), os.path.join(out, '%03d.png'))
  return each


def by_mac(path, out):
  each = float(ran('osascript', '-l', 'JavaScript', '-e', MAC, path, out, str(MOST), str(WIDE)).strip() or 0)
  if path.lower().endswith('.gif') and (see.known(open(path, 'rb').read(32)) or (0, 0))[1] > WIDE:
    ran('sips', '-Z', str(WIDE), *glob.glob(os.path.join(out, '*.png')))
  return each


def by_magick(path, out):
  if not path.lower().endswith('.gif'):
    return 0
  waits = [int(one) for one in ran('magick', 'identify', '-format', '%T ', path).split()]
  ran('magick', path, '-coalesce', '-resize', '%dx>' % WIDE, os.path.join(out, '%03d.png'))
  every, step = sorted(glob.glob(os.path.join(out, '*.png'))), -(-len(waits) // MOST)
  for n, one in enumerate(every):
    if n % step:
      os.remove(one)
  return (sum(waits) or 10 * len(waits)) / 100 / len(every[::step])


def key_of(path):
  about = os.stat(path)
  return hashlib.sha256(('%s %d %f' % (os.path.realpath(path), about.st_size, about.st_mtime)).encode()).hexdigest()


def begins(mark):
  """Whether nobody makes these frames now: a look comes each ten seconds, and one program for a film is enough."""
  try:
    if time.time() - os.stat(mark).st_mtime < 200:
      return False
  except OSError:
    os.makedirs(os.path.dirname(mark), exist_ok=True)
  open(mark, 'w').close()
  return True


def told(path):
  """What frames() kept. A look may take ten seconds and a film more, so a program of its own makes them, and the next look finds them."""
  path = os.path.expanduser(path)
  kept, until = os.path.join(see.FOLDER, key_of(path) + '.film'), time.monotonic() + 8
  if not os.path.exists(kept) and begins(kept + '.made'):
    subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
  while not os.path.exists(kept):
    if time.monotonic() > until:
      return {}
    time.sleep(0.1)
  with open(kept) as file:
    return json.load(file)


def frames(path):
  """Where they stand, and how many seconds each one stays, or why there are none. One that lasts longer than a minute runs faster, so that something moves."""
  key = key_of(path)
  for tool, way in ('ffmpeg', by_ffmpeg), ('osascript', by_mac), ('magick', by_magick):
    if not shutil.which(tool):
      continue
    with tempfile.TemporaryDirectory() as out:
      try:
        each = way(path, out)
        those = [open(one, 'rb').read() for one in sorted(glob.glob(os.path.join(out, '*.png')))]
      except (OSError, ValueError, ZeroDivisionError, subprocess.SubprocessError):
        continue
      if each and those:
        got = {'each': min(1, each), 'frames': [see.keep('%s.%03d.png' % (key, n), one) for n, one in enumerate(those)]}
        return see.keep(key + '.film', json.dumps(got).encode())
  see.keep(key + '.film', b'{"why": "nothing here reads its frames"}')


if __name__ == '__main__':
  frames(sys.argv[1])
