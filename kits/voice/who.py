"""Tell whose voice a sound holds: the model ResNet34-LM of WeSpeaker (CC BY 4.0), learned on VoxCeleb, on this Mac.

It makes 256 numbers of a sound, and two sounds of one person point the same way.
"""
import numpy as np
import onnxruntime
from huggingface_hub import hf_hub_download

RATE = 16000
# How near two voices are goes from -1 to 1. With voices of `say` one person came to 0.33 at least for 1 s and to 0.61 for 2 s, two came to 0.31 at most.
# So a voice is another one below FAR, and only with less than FAINT of his usual level: to pass over his own words is the worse fault.
FAR, FAINT = 0.25, 0.5
KNOWN, MANY = 3, 20  # so many of his long pieces make his voice known, and the last ones count most
NOBODY = {"voice": [], "count": 0, "peak": 0}


def filters():
    """The 80 bands of Kaldi over the 257 bins of a window: even in mel, from 20 Hz to 8 kHz."""
    mel = lambda hertz: 1127 * np.log(1 + hertz / 700)
    marks, bins = np.linspace(mel(20), mel(RATE / 2), 82), mel(np.arange(257) * RATE / 512)[:, None]
    low, mid, high = marks[:-2], marks[1:-1], marks[2:]
    return np.maximum(0, np.minimum((bins - low) / (mid - low), (high - bins) / (high - mid)))


FILTERS, WINDOW = filters(), np.hamming(400)


def features(sound):
    """80 bands for each 10 ms, less their mean, so a microphone or a room colors them less."""
    steps = np.lib.stride_tricks.sliding_window_view(sound.astype(np.float64), 400)[::160]
    steps = steps - steps.mean(1, keepdims=True)
    steps = np.concatenate((steps[:, :1] * 0.03, steps[:, 1:] - 0.97 * steps[:, :-1]), 1) * WINDOW
    bands = np.log(np.maximum(np.abs(np.fft.rfft(steps, 512)) ** 2 @ FILTERS, 1.2e-7))
    return (bands - bands.mean(0)).astype(np.float32)


class Who:
    def __init__(self):
        few = onnxruntime.SessionOptions()
        few.intra_op_num_threads = few.inter_op_num_threads = 1
        # One revision, so the disk of this Mac serves it with no network.
        path = hf_hub_download("Wespeaker/wespeaker-voxceleb-resnet34-LM", "voxceleb_resnet34_LM.onnx", revision="f0c48c298fd835726c27956a5d617bad7115627e")
        self.model = onnxruntime.InferenceSession(path, few, providers=["CPUExecutionProvider"])

    def voice(self, sound):
        """The 256 numbers of a sound as int16, with a length of 1."""
        got = self.model.run(None, {"feats": features(sound)[None]})[0][0]
        return got / np.linalg.norm(got)

    def beside(self, pcm, peak, mine):
        """How near a piece of ears.py is to his voice, whether somebody beside him said it, and what is known of his voice from here on. A long
        and loud piece teaches it. When such a piece is far from it, the voice that was learned is in doubt, and after some of them learned anew."""
        sound, count = np.frombuffer(pcm, np.int16)[8 * 512:-20 * 512], mine["count"]  # with less of the quiet around it
        if len(sound) < RATE // 2:
            return None, False, mine
        voice = self.voice(sound)
        old = np.array(mine["voice"]) if count else voice
        near, faint = float(voice @ old / np.linalg.norm(old)), peak < FAINT * mine["peak"]
        far = count >= KNOWN and near < FAR
        if len(sound) >= 1.5 * RATE and not faint:
            share = 1 / (count + 1)
            learned = {"voice": [round(float(one), 4) for one in old + (voice - old) * share], "count": min(count + 1, MANY), "peak": mine["peak"] + (peak - mine["peak"]) * share}
            mine = {**mine, "count": count - 1} if far else learned
        return round(near, 2) if count else None, far and faint, mine
