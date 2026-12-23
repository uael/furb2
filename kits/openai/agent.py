"""openai: the models of OpenRouter, and of each other service that speaks as OpenAI does."""

# What follows is in no text that you read at your start. await read("furb:kits/openai/agent.py", span()) shows it.

@on("kit")
def _served(name, *_):
  """A service changed, such as its key, so what waits for it is asked again at once."""
  if name != __name__: return
  was, me.openai = getattr(me, "openai", None), settings.get("services")
  if was not in (None, me.openai) and me.model.split("/")[0] in ("openrouter", *(one.get("name") for one in was + me.openai)): _again()
