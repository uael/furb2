"""ear: what hears. Each kind gives its sound as 16 kHz in one channel, 16 bits a sample, to heard(bytes), some 20 times a second. On macOS the
queue of the system is called with no build and no install, it follows the input that the person chooses, and its light is on only while it runs."""
import ctypes as c, os, shutil, subprocess, sys, threading, time, wave

RATE = 16000
PIECE = RATE // 20 * 2  # the bytes of 50 ms


class Deaf(Exception):
  """Why nothing can be heard, as a person reads it."""


class Played:
  """A WAV file in the place of the microphone, as fast as it was spoken."""
  def __init__(self, path, heard):
    try:
      with wave.open(path) as file:
        if (file.getframerate(), file.getnchannels(), file.getsampwidth()) != (RATE, 1, 2):
          raise Deaf("%s is no WAV file of 16 kHz with one channel of 16 bits" % path)
        self.sound = file.readframes(file.getnframes())
    except (OSError, EOFError, wave.Error) as why:
      raise Deaf("%s does not play: %s" % (path, why))
    self.over = threading.Event()
    threading.Thread(target=self.play, args=(heard,), daemon=True).start()

  def play(self, heard):
    began = time.monotonic()
    for at in range(0, 1 << 40, PIECE):
      if self.over.wait(max(0, began + at / 2 / RATE - time.monotonic())):
        return
      heard((self.sound[at:at + PIECE] + bytes(PIECE))[:PIECE])  # after its end it is a quiet room

  def close(self):
    self.over.set()


class Piped:
  """A recorder of Linux that writes what it hears."""
  WAYS = (["parec", "--format=s16le", "--rate=16000", "--channels=1", "--latency-msec=50"], ["pw-record", "--format=s16", "--rate=16000", "--channels=1", "-"],
    ["arecord", "-q", "-t", "raw", "-f", "S16_LE", "-r", "16000", "-c", "1"])

  def __init__(self, heard):
    way = next((way for way in self.WAYS if shutil.which(way[0])), None)
    if not way:
      raise Deaf("no recorder stands here: install pulseaudio-utils, pipewire or alsa-utils")
    self.child = subprocess.Popen(way, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    threading.Thread(target=self.read, args=(heard,), daemon=True).start()

  def read(self, heard):
    while True:
      sound = self.child.stdout.read(PIECE)
      if not sound:
        return
      heard(sound)

  def close(self):
    self.child.kill()
    self.child.wait()


class Form(c.Structure):
  _fields_ = [("rate", c.c_double)] + [(name, c.c_uint32) for name in ("id", "flags", "packet", "frames", "frame", "channels", "bits", "none")]


class Buffer(c.Structure):
  _fields_ = [("most", c.c_uint32), ("data", c.c_void_p), ("size", c.c_uint32), ("user", c.c_void_p), ("packets", c.c_uint32), ("each", c.c_void_p), ("count", c.c_uint32)]


HEARD = c.CFUNCTYPE(None, c.c_void_p, c.c_void_p, c.POINTER(Buffer), c.c_void_p, c.c_uint32, c.c_void_p)


class Mac:
  """The input of macOS, by AudioQueue. Made ready it hears nothing, and open() starts it."""
  def __init__(self):
    self.box = c.CDLL("/System/Library/Frameworks/AudioToolbox.framework/AudioToolbox")
    self.heard, self.queue, self.took = None, c.c_void_p(), HEARD(self.take)
    form = Form(RATE, 0x6C70636D, 12, 2, 1, 2, 1, 16, 0)  # lpcm, signed and packed
    self.sure(self.box.AudioQueueNewInput(c.byref(form), self.took, None, None, None, 0, c.byref(self.queue)))
    self.buffers = [c.POINTER(Buffer)() for _ in range(6)]
    for one in self.buffers:
      self.sure(self.box.AudioQueueAllocateBuffer(self.queue, PIECE, c.byref(one)))

  def sure(self, code):
    if code:
      raise Deaf("macOS gives no microphone (%d): choose an input in System Settings, Sound" % code)

  def take(self, _user, _queue, buffer, *_):
    heard = self.heard
    if heard:
      sound = c.string_at(buffer.contents.data, buffer.contents.size)
      self.box.AudioQueueEnqueueBuffer(self.queue, buffer, 0, None)
      if sound:
        heard(sound)

  def open(self, heard):
    self.heard = heard
    for one in self.buffers:
      self.sure(self.box.AudioQueueEnqueueBuffer(self.queue, one, 0, None))
    self.sure(self.box.AudioQueueStart(self.queue, None))
    return self

  def close(self):
    """Take what it holds still, then let go of the input, whose light goes out."""
    self.box.AudioQueueFlush(self.queue)
    self.box.AudioQueueStop(self.queue, True)
    self.heard = None
    self.box.AudioQueueDispose(self.queue, True)


def allowed():
  """Whether macOS lets this terminal hear: yes, no, or asks, when a person has not said yet."""
  c.CDLL("/System/Library/Frameworks/AVFoundation.framework/AVFoundation")
  runtime = c.CDLL("/usr/lib/libobjc.dylib")
  runtime.objc_getClass.restype = runtime.sel_registerName.restype = c.c_void_p
  send = lambda kind, *takes: c.CFUNCTYPE(kind, c.c_void_p, c.c_void_p, *takes)(("objc_msgSend", runtime))
  name = lambda text: c.c_void_p(runtime.sel_registerName(text))
  kind = send(c.c_void_p, c.c_char_p)(runtime.objc_getClass(b"NSString"), name(b"stringWithUTF8String:"), b"soun")
  return {0: "asks", 3: "yes"}.get(send(c.c_long, c.c_void_p)(runtime.objc_getClass(b"AVCaptureDevice"), name(b"authorizationStatusForMediaType:"), kind), "no")


def ready():
  """The microphone made ready, where that can be done with no sound taken."""
  return Mac() if sys.platform == "darwin" else None


def opened(path, heard, made=None):
  """Hear from now on: from a WAV file when a path is given, else from the input of this machine."""
  if path:
    return Played(os.path.expanduser(path), heard)
  return (made or Mac()).open(heard) if sys.platform == "darwin" else Piped(heard)
