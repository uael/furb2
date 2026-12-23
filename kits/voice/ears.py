"""ears: finds speech in the sound of a phone, on this machine and at no cost."""
from collections import deque

import numpy as np
from silero_vad_lite import SileroVAD

RATE, STEP = 16000, 512
# In steps of 32 ms: kept before speech, enough of it to be speech, the quiet that ends a piece, and the most of one piece.
BEFORE, BEGINS, ENDS, LONGEST = 10, 5, 25, 1800
QUIET = ENDS * STEP / RATE
# The model of turn.py takes the last 8 s of what he said, across his pauses, with 0.2 s of quiet at its end. After a longer quiet than AFRESH he
# begins another turn.
SPAN, TAIL, AFRESH = 250, 6, 55


class Ears:
  def __init__(self):
    self.detector, self.rest, self.steps = SileroVAD(RATE), np.zeros(0, np.float32), []
    self.loud, self.quiet, self.speaks = 0, 0, False
    self.turn = None  # the model of turn.py, once it is there
    self.recent, self.since, self.calm = deque(maxlen=SPAN + ENDS), 0, 0  # the last steps, those since his turn began, and those since he spoke

  @property
  def idle(self):
    """Whether no speech is open, so what came before is done."""
    return not self.speaks and not self.loud

  def hear(self, pcm):
    """Take samples as int16. Gives True when he begins to speak, and what he said, up to a quiet, as (samples, about)."""
    self.rest = np.concatenate((self.rest, np.frombuffer(pcm, np.int16).astype(np.float32) / 32768))
    while len(self.rest) >= STEP:
      step, self.rest = np.ascontiguousarray(self.rest[:STEP]), self.rest[STEP:]
      self.steps.append(step)
      self.recent.append(step)
      self.since, self.calm = self.since + 1, 0 if self.speaks else self.calm + 1
      # Speech goes on at a lower likelihood than the one that starts it.
      if self.detector.process(memoryview(step)) > (0.35 if self.speaks else 0.5):
        self.loud, self.quiet = self.loud + 1, 0
      else:
        self.quiet += 1
        if not self.speaks and self.quiet > 2:
          self.loud = 0
      if not self.speaks and self.loud >= BEGINS:
        self.speaks = True
        if self.calm > AFRESH:
          self.since = len(self.steps)
        yield True
      elif not self.speaks:
        del self.steps[:-BEFORE - (self.loud + self.quiet if self.loud else 0)]
      elif self.quiet >= ENDS or len(self.steps) >= LONGEST:
        piece = np.concatenate(self.steps)
        # A start as loud as the rest says that the beginning was cut.
        about = {"seconds": round(len(piece) / RATE, 3), "peak": round(float(abs(piece).max()), 3), "start": round(float(abs(piece[:2 * STEP]).max()), 3)}
        # How likely it is by his voice that he finished. A piece that is only too long ends in the middle of his words.
        about["turn"] = 0 if self.quiet < ENDS else self.turn and round(self.turn.ended(np.concatenate([*self.recent][-self.since:][:TAIL - ENDS])), 3)
        self.steps, self.loud, self.speaks = self.steps[-BEFORE:], 0, False
        yield (piece * 32768).astype(np.int16).tobytes(), about
