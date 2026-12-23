"""Tell whether he finished what he says, by the sound of his voice: the model Smart Turn v3.2 of Pipecat (BSD), on this Mac.

A sentence that is whole in words can go on, and the voice shows it before the words do. A decision takes about 20 ms.
"""
import numpy as np
import onnxruntime
from huggingface_hub import hf_hub_download

RATE, SPAN = 16000, 8 * 16000  # The model takes the last 8 seconds, with the quiet before a shorter sound.


def filters():
    """The 80 bands of Whisper over the 201 bins of a window: even up to 1 kHz, then by a constant ratio."""
    ratio = np.log(6.4) / 27
    marks = np.linspace(0, 15 + np.log(8) / ratio, 82)
    edges = np.where(marks < 15, 200 * marks / 3, 1000 * np.exp((marks - 15) * ratio))
    bins, low, mid, high = np.linspace(0, RATE / 2, 201)[:, None], edges[:-2], edges[1:-1], edges[2:]
    return np.maximum(0, np.minimum((bins - low) / (mid - low), (high - bins) / (high - mid))) * 2 / (high - low)


FILTERS, WINDOW = filters(), np.hanning(401)[:-1]


def features(sound):
    """What Whisper takes from a sound of 8 seconds: 80 bands by 800 steps of 10 ms."""
    sound = np.pad(sound[-SPAN:], (max(0, SPAN - len(sound)), 0)).astype(np.float32)
    sound = (sound - sound.mean()) / np.sqrt(sound.var() + 1e-7)
    steps = np.lib.stride_tricks.sliding_window_view(np.pad(sound.astype(np.float64), 200, mode="reflect"), 400)[::160][:800]
    bands = np.log10(np.maximum(1e-10, np.abs(np.fft.rfft(steps * WINDOW)) ** 2 @ FILTERS)).T
    return ((np.maximum(bands, bands.max() - 8) + 4) / 4).astype(np.float32)


class Turn:
    def __init__(self):
        few = onnxruntime.SessionOptions()
        few.intra_op_num_threads = few.inter_op_num_threads = 1
        # One revision, so the disk of this Mac serves it with no network.
        path = hf_hub_download("pipecat-ai/smart-turn-v3", "smart-turn-v3.2-cpu.onnx", revision="f766f81d3cfdf7737ac64aad813d91bbfd56bf93")
        self.model = onnxruntime.InferenceSession(path, few, providers=["CPUExecutionProvider"])

    def ended(self, sound):
        """How likely it is that he finished, from 0 to 1. The sound ends 0.2 s after his last word."""
        return float(self.model.run(None, {"input_features": features(sound)[None]})[0].item())
