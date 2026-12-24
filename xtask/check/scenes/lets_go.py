import struct, time, zlib

WORDS = "\n---\n".join(f'say("![shot {n}](s{n}.png)\\n\\n" + "\\n\\n".join(f"line {{k}} of {n}" for k in range(4)))' for n in range(10))
PLANT = "held_for.images = 6000\n"

def png(n):
  part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
  return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 80, 40, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress((b"\0" + bytes((20 * n, 90, 200)) * 80) * 40)) + part(b"IEND", b"")

def lets_go(w):
  """After hours of work the terminal holds the images near the screen alone: each one that nobody saw for a while goes, here after two seconds in place of a minute."""
  w.kill()
  for n in range(10): (w.room / f"s{n}.png").write_bytes(png(n))
  (kit := w.base / "home/kits/early").mkdir(parents=True); (kit / "kit.toml").write_text('about = "mine"\ndefault = true\n')
  (kit / "window.py").write_text("if held_for.images == 60: held_for.images = 2\n")
  w.raw, w.terminal = b"", "kitty(0.41.1)"; w.open(); w.until("to main +script"); most = 0
  for n in range(10): w.type(f"go {n}\r"); w.until(f"line 3 of {n}"); w.rest(0.3); most = max(most, len(w.images()))
  assert most > 3, f"only {most} images came, so this proves nothing"
  w.rest(3); w.type("x"); w.rest(1); left = w.images()
  assert 0 < len(left) < 6, f"the terminal holds {len(left)} of ten images"
