import json

def righted(s):
  """An agent never read that a person let somebody in, gave him another right or took it away, so it went on with who was out. It reads each once with its next turn, and none wakes a model."""
  for may in "speak", "read", "read", "nothing": s.allow("bob", may)
  s.rest()
  law(not s.said("reply"), "a right that changed asked a model")
  got = json.loads(s.answer(s.ask("a", "answer(json.dumps([text for name, text in history if name[:4] == 'furb' and '@bob' in text]))")))
  law([next((word for word in ("speak", "read", "ended") if word in text), text) for text in got] == ["speak", "read", "ended"], "the agent read of three changes", got)
