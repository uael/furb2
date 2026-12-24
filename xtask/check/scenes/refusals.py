WORDS = 'got = await ask(str, "Which name?", to="@people")\nsay("The name is " + got)\n---\ndoors = await ask(int, "How many doors?", to="@people")\nsay(f"There are {doors} doors")'
PLANT = '@on("refused")\ndef gone(one, why): state("draft").text = state("put by").text = ""\n'

import os, signal, struct, sys

def refusals(w):
  """An answer that he typed is never lost: when somebody else was faster, or it is a word where a number is asked, it stands in the input with the reason, or behind ctrl+s when he writes something else by then."""
  w.until("to main +script"); w.type("go\r"); w.until("Which name")
  other = sys.modules["__main__"].Window(w.base)
  try:
    other.until("Which name"); other.rest(1.5); w.type("\t"); w.rest(0.5); w.type("Rosalind"); w.until("Rosalind"); other.type("\t"); other.rest(0.5); other.type("Bob"); other.until("Bob")
    [pid] = struct.unpack("<I", (w.session() / "lock").read_bytes()[:4])
    os.kill(pid, signal.SIGSTOP)
    try: other.type("\r"); other.rest(0.5); w.type("\r"); w.rest(0.5); w.type("next one"); w.rest(0.5)
    finally: os.kill(pid, signal.SIGCONT)
    w.until("The name is Bob"); w.until("answered first|has its answer"); w.until("(?m)^ +┃ next one"); w.type("\x13"); w.until("(?m)^ +┃ Rosalind")
  finally: other.kill()
  w.type("\x15"); w.rest(0.5); w.type("\x13"); w.until("(?m)^ +┃ next one"); w.type("\x15go\r"); w.until("How many doors"); w.rest(1.5); w.type("\t"); w.rest(0.5); w.type("many\r")
  w.until("it needs a whole number"); w.until("› many"); w.type("\x7f\x7f\x7f\x7f7\r"); w.until("There are 7 doors")
