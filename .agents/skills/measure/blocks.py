"""blocks.py: how much of the disk each folder really holds, for the question who fills it. A clone shares its blocks, and `du` counts it in full: 422 GB of clones held 1.6 GB. Each block is counted once, and `only here` is what goes free when the folder goes, as far as the other folders that you name show. `--since 60` takes only the files that changed in the last hour. On macOS alone:
uv run -q --no-project --with numpy python .agents/skills/measure/blocks.py [--since MINUTES] [--seconds 240] FOLDER.."""

import argparse, fcntl, os, stat, struct, time
from multiprocessing import Pool
import numpy as np

def extents(path, size, out):
  """Adds the place of each part of a file on the disk, in blocks of 4 KB."""
  fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
  try:
    at = 0
    while at < size:
      try: _, much, place = struct.unpack("=Iqq", fcntl.fcntl(fd, 65, struct.pack("=Iqq", 0, size - at, at)))  # F_LOG2PHYS_EXT
      except OSError: at += 1 << 20; continue  # a hole
      if much <= 0: break
      if place >= 0: out.append((place >> 12, (min(much, size - at) + 4095) >> 12))
      at += much
  finally: os.close(fd)

def looked(job):
  which, top, since, end = job; out, files, unread, size, cut, left = [], 0, 0, 0, False, [top]
  while left:
    if time.time() > end: cut = True; break
    path = left.pop()
    try:
      own = os.lstat(path)
      if stat.S_ISDIR(own.st_mode):
        if own.st_dev == os.lstat(top).st_dev: left += [one.path for one in os.scandir(path)]
      elif stat.S_ISREG(own.st_mode) and own.st_blocks and own.st_ctime > since: extents(path, own.st_size, out); files += 1; size += own.st_blocks * 512
    except OSError: unread += 1
  return which, files, unread, size, cut, np.array(out, dtype=np.int64).reshape(-1, 2)

def together(parts):
  """The bytes of all blocks, each counted once."""
  one = np.concatenate([np.zeros((0, 2), dtype=np.int64), *parts]); one = one[np.argsort(one[:, 0])]
  if not len(one): return 0
  end = np.maximum.accumulate(one[:, 0] + one[:, 1])
  return int(np.maximum(0, end - np.maximum(one[:, 0], np.concatenate(([0], end[:-1])))).sum()) * 4096

if __name__ == "__main__":
  words = argparse.ArgumentParser(description=__doc__); words.add_argument("--since", type=float); words.add_argument("--seconds", type=float, default=240); words.add_argument("folders", nargs="+")
  words = words.parse_args(); now = time.time(); tops = [os.path.realpath(one) for one in words.folders]; jobs = []
  for which, top in enumerate(tops):
    inside = [f"{top}/{name}" for name in os.listdir(top)] if os.path.isdir(top) else [top]
    jobs += [(which, one, now - 60 * words.since if words.since else 0, now + words.seconds) for one in inside if one not in tops]
  parts, told = [[] for _ in tops], np.zeros((len(tops), 4), dtype=np.int64)
  with Pool(8) as pool:
    for which, *numbers, found in pool.imap_unordered(looked, jobs, 4): parts[which].append(found); told[which] += numbers
  whole = together(sum(parts, [])); print(f"all together {whole / 1e9:.1f} GB on the disk, {told[:, 2].sum() / 1e9:.1f} by du")
  rows = [(together(own), whole - together(sum(parts[:which] + parts[which + 1:], [])), which) for which, own in enumerate(parts)]
  for real, alone, which in sorted(rows, reverse=True): print(f"{real / 1e9:8.1f} GB, only here {alone / 1e9:6.1f}, by du {told[which][2] / 1e9:6.1f}, {told[which][0]} files, {told[which][1]} not read, {told[which][3]} places cut: {words.folders[which]}")
