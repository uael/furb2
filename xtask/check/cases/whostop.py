import re

def whostop(s):
  """An agent read that it was stopped and not by whom, and seven replies of it went to find that out."""
  for n, one in enumerate(({"to": "main"}, {})):  # by its name, and all that goes on
    s.ask(f"long{n}", f"long{n} = program.get()\nawait asyncio.sleep(90)")
    name = s.answer(s.ask(f"name{n}", f"while 'long{n}' not in globals(): await asyncio.sleep(0.02)\nanswer(long{n})"))
    s.send({"key": f"stop{n}", **one, "stop": name if one else ""})
    s.until("the stop", 30, lambda: any(said[1:2] and str(said[-1]).startswith("@") for said in s.said("stop", calls=False)[n:]))
    read = s.answer(s.ask(f"read{n}", f"answer([text for who, text in history if who == 'from {name}'])"))
    law(any(re.search(r"stopped by @\w+", text) for text in read), "the agent reads", read, "of", s.said("stop", calls=False))
