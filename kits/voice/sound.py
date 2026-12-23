"""Sound in 4 bits a sample (IMA ADPCM), as `page.html` writes and reads it: a quarter of the bytes of PCM.

Each packet starts with the state of the coder, a sample as int16 and an index as uint16, so it reads alone.
"""
from array import array
import struct

STEPS = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130,
         143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282,
         1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630,
         9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]
MOVES = [-1, -1, -1, -1, 2, 4, 6, 8]


def pack(pcm, index=0):
    """The packet of an even count of samples, and the index at which the next one starts."""
    guess, out, half = pcm[0], bytearray(struct.pack("<hH", pcm[0], index)), None
    for sample in pcm:
        step, gap, code = STEPS[index], sample - guess, 0
        if gap < 0:
            code, gap = 8, -gap
        move = step >> 3
        if gap >= step:
            code, gap, move = code | 4, gap - step, move + step
        if gap >= step >> 1:
            code, gap, move = code | 2, gap - (step >> 1), move + (step >> 1)
        if gap >= step >> 2:
            code, move = code | 1, move + (step >> 2)
        guess = max(-32768, guess - move) if code & 8 else min(32767, guess + move)
        index = min(88, max(0, index + MOVES[code & 7]))
        if half is None:
            half = code
        else:
            out.append(half | code << 4)
            half = None
    return bytes(out), index


def unpack(packet):
    guess, index = struct.unpack_from("<hH", packet)
    out = array("h")
    for byte in packet[4:]:
        for code in (byte & 15, byte >> 4):
            step = STEPS[index]
            move = (step >> 3) + (step if code & 4 else 0) + (step >> 1 if code & 2 else 0) + (step >> 2 if code & 1 else 0)
            guess = max(-32768, guess - move) if code & 8 else min(32767, guess + move)
            index = min(88, max(0, index + MOVES[code & 7]))
            out.append(guess)
    return out
