# Write a kit

A kit is a folder with a little Python. It gives the agents a function, you a command, and the window a new part. It works in every open session about a second after you save it.

The quickest way is to ask: "Make a kit that lists what the code still has to do." Here is what comes of it, by hand.

## A command and a function

Two files in `~/.furb/kits/todo/`. A kit in `.furb/kits/todo/` of a project belongs to that project alone.

`kit.toml`

```toml
about = "Lists what the code still has to do."
default = true
```

`agent.py`

```python
"""todo: `await todo("src")` lists what the code still has to do."""
COMMANDS = {"todo": "See what the code still has to do"}

async def todo(folder: str = ".") -> str:
  """Each TODO below a folder, with its place."""
  return await bash(f"git grep -n TODO -- {folder}")
```

Now `/todo src` works in the window, `furb say "/todo src"` in a shell, and `await todo("src")` in each program that a model writes. The model learns of it from the first line and the line below `def`, so write both for a reader who knows nothing else.

## A part of the window

`window.py` beside them:

```python
@wrap("top")
def hour(top):
  """The time, below the first row."""
  again(30)
  return column(top, text((clock(me.now), "dim")))
```

A widget is a function that gives what it shows. `wrap` takes what stands there and gives something around it. A fault in it shows as one line, and the part below stands in for it, so you cannot break your window.

## More

- `@on("message")` and its like run a function when something happens, and `@on("call")` at each thing that an agent begins.
- `[settings.name]` in `kit.toml` makes a setting. `/config` shows it with the others.
- `skills/<name>/SKILL.md` brings a skill, and a program beside the code can be a provider of models.
- `/install owner/repo` brings a kit from git, and `/upgrade` its newest version.
- The kits of furb are the best examples. [`kits/ceiling`](../kits/ceiling/agent.py) stops an agent at a budget. [`kits/git`](../kits/git/agent.py) has a view of its own.
- [How a kit is made and tested](../.agents/skills/kits/SKILL.md) is what the agents of furb read before they write one.
