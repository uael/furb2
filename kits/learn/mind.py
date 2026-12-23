"""learn: before your past shrinks, what it taught is written where the next mind reads it."""

def learn():
  """Ask yourself what the work taught that stands in no text yet, and write it there. It starts by itself before your past shrinks."""
  return prompt(list[str], "What did your past teach that stands in no text yet? A rule, a wish or a correction that a person gave, in his words. A cause that was hard to find. A way that failed, and why. "
    "Read first what the texts say already: a line that is wrong is changed, and no second one joins it. Then write each where who needs it will read it: the AGENTS.md of the folder that it is about, or a skill when only some tasks need it. "
    f"{'Do it as $' + settings['skill'] + ' says. ' if settings['skill'] else ''}Answer with the paths that you changed, or with none when it taught nothing new.")

@on("shrink")
def _before(): return learn()
