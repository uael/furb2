"""emoji: a sign by its name, as :rocket. The names are those of Unicode, with the short ones that people know from chats."""
import unicodedata

SHORT = {"+1": "thumbs up sign", "-1": "thumbs down sign", "tada": "party popper", "heart": "heavy black heart", "smile": "smiling face with open mouth and smiling eyes", "joy": "face with tears of joy", "sob": "loudly crying face",
         "pray": "person with folded hands", "check": "white heavy check mark", "x": "cross mark", "warning": "warning sign", "lol": "rolling on the floor laughing", "idea": "electric light bulb", "clap": "clapping hands sign", "wave": "waving hand sign", "ok": "ok hand sign"}

@functools.lru_cache(1)
def emojis():
  """Each emoji by its name, made at the first word that asks for one."""
  signs = [*range(0x1F300, 0x1F650), *range(0x1F680, 0x1F700), *range(0x1F900, 0x1FB00), 0x2705, 0x274C, 0x2728, 0x2753, 0x2757, 0x2B50, 0x26A1, 0x2615, 0x231B, 0x23F0]
  made = {name.lower(): chr(n) for n in signs if (name := unicodedata.name(chr(n), "")) and unicodedata.east_asian_width(chr(n)) == "W" and "MODIFIER" not in name}
  return made | {"heavy black heart": "\u2764\ufe0f", "warning sign": "\u26a0\ufe0f"}

@complete(":")
def emoji(so):
  """Those whose name begins with these letters, then those with a word that does. One letter alone offers nothing, since `:D` and a list are no name."""
  low, all_ = so.lower(), emojis()
  if len(low) < 2 or not re.search(r"\w", low): return []
  short_ = [[all_[name], word_] for word_, name in SHORT.items() if word_.startswith(low) and name in all_]
  got = sorted((n for n in all_ if re.search(rf"\b{re.escape(low.replace('_', ' '))}", n)), key=lambda n: (not n.startswith(low), len(n)))
  made = {}
  for sign_, name in short_ + [[all_[n], n] for n in got]: made.setdefault(sign_, name)
  return [[sign_, name] for sign_, name in made.items()][:40]
emoji.sorts = emoji.whole = True  # whole: what is taken stands in place of the sign too
