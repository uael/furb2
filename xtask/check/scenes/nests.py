WORDS = 'ask(str, "how far", 6)\nsay("\\n".join(["<details open><summary>more</summary>"] * 3000 + ["the heart"] + ["</details>"] * 3000) + "\\n\\nthe end of it")'
PLANT = '@wrap("screen")\ndef raw(below): return text("nothing") if "the end of it" in str(below) else below\n'

def nests(w):
  """What is nested deeper than a window reads is one line that says so. Any agent and any guest could write it, and each window that showed it closed, and closed again at each open.
  A question of an agent to a number did so too."""
  w.until("to main +script"); w.type("hello\r"); w.until("nested too deep to show"); w.until("the end of it")
  w.kill(); w.open(); w.until("the end of it"); w.type("still here"); w.until("┃ still here")
