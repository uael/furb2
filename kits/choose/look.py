"""look.py of choose: the text that a question links to."""
import os

def text(path, folder):
  path = os.path.join(folder, os.path.expanduser(path))
  if not os.path.isfile(path) or os.path.getsize(path) > 400000: return ""
  with open(path, encoding="utf-8", errors="replace") as file: return file.read()
