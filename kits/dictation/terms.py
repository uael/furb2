"""terms: the names that a speech model would not guess, for its glossary. They come from what was said in the session, from the names of its
files, from the glossaries of its skills and from the words that the person taught."""
import functools, glob, os, re, subprocess

ENDS = (("s", ""), ("es", ""), ("ies", "y"), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e"), ("er", ""), ("er", "e"), ("est", ""), ("est", "e"),
  ("ier", "y"), ("iest", "y"), ("ly", ""))
DEFINED = re.compile(r"\*\*([^*\n<>{}\[\]\\]{2,40})\*\*(?: \((?:spoken|private)[^)]*\))?:")
SPOKEN = re.compile(r"\*\*([^*\n]+)\*\* \(spoken: ([^)]*)\)")
NOISE = re.compile(r"```[\s\S]*?```|\(spoken:[^)]*\)|&\w+;|\b\w+['’]t\b")
PATHS = re.compile(r"(?:https?://|[~.]?/)\S+")
WORD = re.compile(r"(?<![\w$@./-])[^\W\d_][\w.-]*[^\W_]")
COINED = re.compile(r"[a-z]+(?:-[a-z]+)*")
HEARD = ("daemon: demon, démon", "daemons: demons, démons", "pull request: pool request, poule request, poule requête", "worktree: work tree, work free, word tree",
  "pull requests: pool requests, poules requests, poules requestes, poules requêtes, pull requestes, pull requestles", "rebase: rebas, rebass")  # what each model writes for a word of this craft
PLACES = ("~/.agents/AGENTS.md", "~/.agents/skills/*/SKILL.md", "AGENTS.md", "CLAUDE.md", ".agents/skills/*/SKILL.md", ".claude/skills/*/SKILL.md")


@functools.lru_cache(None)
def dictionary():
  try:
    return frozenset(open("/usr/share/dict/words", encoding="utf-8", errors="replace").read().lower().split("\n"))
  except OSError:
    return frozenset()


def english(word):
  """Whether English has the word, as it is or as a form of another. With no dictionary only the form of a word tells a name."""
  known = dictionary()
  if not known:
    return True
  stems = [word] + [word[:-len(end)] + put for end, put in ENDS if word.endswith(end)]
  twice = re.fullmatch(r"(.*(.))\2(?:ed|ing|er|est)", word)  # stopped, bigger
  return any(stem in known for stem in stems) or bool(twice) and twice[1] in known


def named(word, before):
  """Whether its form tells a name: a capital inside it, a short acronym that is no word, or a capital in the middle of a sentence."""
  inner = any(one.islower() and two.isupper() for one, two in zip(word, word[1:]))
  acronym = 2 <= len(word) <= 8 and word.isalpha() and word.isupper() and (len(word) < 4 or not english(word.lower()))
  proper = word[0].isupper() and len(before) == 2 and before[1] == " " and (before[0].islower() or before[0] == ",")
  return inner or acronym or proper


def glossaries(folder):
  """The glossary of each skill and of each file of rules that holds here."""
  found = []
  for place in PLACES:
    for path in glob.glob(os.path.join(folder, os.path.expanduser(place))):
      try:
        part = re.search(r"^## Glossary$[\s\S]*", open(path, encoding="utf-8", errors="replace").read(), re.M)
      except OSError:
        continue
      if part:
        found.append(part.group())
  return "\n".join(found)


def files(folder):
  """The names in this folder that nobody finds in a dictionary, without their endings."""
  try:
    done = subprocess.run(["git", "-C", folder, "ls-files", "-z"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
  except (OSError, subprocess.TimeoutExpired):
    return []
  parts = {part.split(".")[0] for path in done.stdout.decode(errors="replace").split("\0")[:20000] for part in path.split("/")[-2:]}
  return sorted((part for part in parts if 3 < len(part) < 30 and COINED.fullmatch(part) and not all(map(english, part.split("-")))), key=len)


def taught(words):
  """The words that the person taught, as ["kubectl: cubectl, cube cuttle"], each with what is heard in its place."""
  made = {}
  for one in words:
    term, _, forms = one.partition(":")
    made.setdefault(term.strip(), []).extend(form.strip() for form in forms.split(",") if form.strip())
  return {term: forms for term, forms in made.items() if term}


def terms(said, rules, words, names, most=300):
  """The most useful first: what the person taught, what a glossary defines, then what was said most. said holds [whether a person said it, text]."""
  score = {term: 10 ** 6 for term in taught(words)}

  def add(term, by):
    score[term] = score.get(term, 0) + by
  for term in DEFINED.findall(rules + "\n" + "\n".join(text for _, text in said)):
    if len(term.split()) <= 4:  # a model spells plain English by itself, and the smallest glossary has room for few
      add(term, 2 if all(english(word.lower()) and not word[1:].isupper() for word in term.split()) else 10)
  for person, text in said:
    prose = PATHS.sub(" ", NOISE.sub(" ", text))  # nobody says a path, a link or a block of code
    for match in WORD.finditer(prose):
      word = match[0]
      if len(word) > 40 or sum(sign.isdigit() for sign in word) > 4 or re.search(r"[._-]{2}", word):
        continue
      # A person who speaks another language says words that no English dictionary has, so there only the form of a word tells a name.
      coined = not person and COINED.fullmatch(word) and not all(map(english, word.split("-")))
      if named(word, prose[max(0, match.start() - 2):match.start()]) or coined:
        add(word, 3)
  for name in names[:60]:
    add(name, 1)
  return sorted(score, key=lambda term: -score[term])[:most]


def respell(text, rules, words, known=()):
  """The text with each term in its right spelling. What the person taught always holds. Of a glossary only a form that is one word, no
  English word and used nowhere else is safe: another can be what he meant. A known name gets its own capitals."""
  used = re.sub(r"\(spoken:[^)]*\)", "", rules).lower()
  pairs = [(form, term) for term, forms in taught(words).items() for form in forms]
  pairs += [(form, term) for term, forms in taught(HEARD).items() for form in forms]
  for term, forms in SPOKEN.findall(rules):
    for form in map(str.strip, forms.split(",")):
      if len(form) >= 4 and form.isalpha() and " " not in term and form.lower() not in used and not english(form.lower()):
        pairs.append((form, term))
  names = {term.lower(): term for term in reversed(known) if len(term) > 2 and " " not in term and not english(term.lower())}
  for form, term in [*sorted(pairs, key=lambda pair: -len(pair[0])), *names.items()]:
    text = re.sub(r"(?<![\w-])%s(?![\w-])" % re.escape(form).replace(r"\ ", r"[\s-]+"), lambda _: term, text, flags=re.I)
  return text
