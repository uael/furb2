"""pace: a voice faster or slower at the height that it has, on this machine, since not each model of speech takes a speed."""
import numpy as np


class Pace:
  """Lays pieces of 40 ms half over each other, each one from where it goes on best from the piece before. It takes samples as int16 as they come."""

  def __init__(self, pace, rate):
    self.pace, self.half, self.near = pace, rate // 50, rate // 100  # near: how far around its place a piece is looked for, which holds a whole swing of the deepest voice
    self.fade = np.linspace(0, 1, self.half, endpoint=False, dtype=np.float32)
    self.rest, self.held, self.tail, self.at, self.end = b"", np.zeros(0, np.float32), None, 0.0, 0  # at: the place of the next piece in what is held. end: up to where the last one took of it

  def __call__(self, part, last=False):
    part = self.rest + part
    whole = len(part) & ~1
    self.rest, out = part[whole:], []
    self.held = np.concatenate((self.held, np.frombuffer(part[:whole], np.int16).astype(np.float32)))
    while int(self.at) + self.near + 2 * self.half <= len(self.held):
      start = lo = max(0, int(self.at) - self.near)
      if self.tail is None:
        out.append(self.held[:self.half])
      else:
        around = self.held[lo:int(self.at) + self.near + self.half]
        loud = np.sqrt(np.convolve(around ** 2, np.ones(self.half, np.float32), "valid") + 1)
        start = lo + int((np.correlate(around, self.tail, "valid") / loud).argmax())
        out.append(self.tail * (1 - self.fade) + self.held[start:start + self.half] * self.fade)
      self.end = start + 2 * self.half
      self.tail = self.held[start + self.half:self.end]
      self.at += self.half * self.pace
      gone = min(max(0, int(self.at) - self.near), self.end)
      self.held, self.at, self.end = self.held[gone:], self.at - gone, self.end - gone
    if last:
      out += [self.held] if self.tail is None else [self.tail, self.held[self.end:]]
    return np.concatenate(out).clip(-32768, 32767).astype(np.int16).tobytes() if out else b""
