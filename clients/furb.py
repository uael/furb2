"""furb from Python: open a session, say, ask for a typed value, read what comes, stop.

Copy this file beside yours. It needs Python 3.9 and the program furb, and nothing else.

  from furb import Session
  slow = Session().ask("Which tests take over a second?", "list[str]")
"""
from __future__ import annotations
import json, os, subprocess, sys
from typing import Any, Iterator

FURB = os.environ.get("FURB", "furb")

class Fault(Exception):
  """Why furb did not do it, in its own words."""

def _furb(*words: str, folder: str = ".", text: str = "") -> str:
  got = subprocess.run([FURB, *words], cwd=folder, input=text.encode(), capture_output=True)
  told = got.stderr.decode()
  if got.returncode: raise Fault(told.strip().removeprefix("furb: "))
  sys.stderr.write(told)
  return got.stdout.decode().removesuffix("\n")

def sessions() -> list[dict[str, Any]]:
  """Each session of this machine: its `id`, `name`, `folder`, `state` and more."""
  return json.loads(_furb("sessions", "--json"))["sessions"]

class Session:
  def __init__(self, folder: str = ".", name: str = ""):
    """The session of a folder, which a person can have open there too. With no session there it begins."""
    self.folder, self.name, self._at = folder, name, ["--in", name] if name else []

  @classmethod
  def named(cls, name: str) -> Session:
    """The one with this name or id, from any folder."""
    return cls(name=name)

  @classmethod
  def begin(cls, folder: str = ".") -> Session:
    """One more in a folder, beside those that are there."""
    return cls.named(_furb("sessions", "new", ".", folder=folder))

  def _call(self, *words: str, key: str = "", text: str = "") -> str:
    name, *rest = words
    return _furb(*self._at, name, *([f"--key={key}"] if key else []), *rest, folder=self.folder, text=text)

  def ask(self, text: str, type: str = "str", key: str = "") -> Any:
    """The answer, as a value of a type in the words of Python. It can take minutes. With a key it is asked once: the same key gives the same answer again."""
    told = self._call("ask", f"--type={type}", key=key, text=text)
    return told if type == "str" else json.loads(told)

  def say(self, text: str, key: str = "") -> str:
    """Tell it something and go on, or give it a command, such as "/recap", for what came of it."""
    return self._call("say", "--", text, key=key)

  def stop(self) -> str:
    """Stop all that goes on there. What was done stays."""
    return self._call("stop")

  def watch(self, last: int = 0) -> Iterator[dict[str, Any]]:
    """Each entry from this call on, behind the `last` ones before it: its `agent`, `row`, `at`, `cause`, and `said`, with its kind first."""
    def entries():
      furb = subprocess.Popen([FURB, *self._at, "watch", f"--last={last}"], cwd=self.folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
      try:
        for line in map(json.loads, furb.stdout):
          if "open" in line: yield line
          elif entry := line.get("entry"): yield entry
        raise Fault("furb watch ended, and said why on stderr")
      finally: furb.terminate(); furb.communicate()
    news = entries()
    next(news)  # the line `open`: from it on nothing is missed, so what you say next is heard here, and to close it ends furb also when nothing was read
    return news
