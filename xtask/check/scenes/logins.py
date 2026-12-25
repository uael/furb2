WORDS = 'say("Ready.")'
PLANT = """@wrap("logins")
def _(below): return []
"""

def logins(w):
  """/login lists each provider that one can sign in to, letters find one of them, and esc leaves the draft as it was."""
  w.resize(100, 45); w.until("to main +script"); w.type("/login\r")
  w.until(r"Claude +(your Claude plan|signed in)"); w.until(r"ChatGPT on another device +(a code for any browser|signed in)"); w.until(r"OpenRouter +(all providers|signed in)")
  w.type("another"); w.until("Sign in +1 "); w.rest(0.3)
  assert "OpenRouter" not in w.text(), "a word that one row alone has left the others:\n" + w.text()
  w.type("\x1b"); w.until("(?s)^(?!.*Search providers)(?!.*for any browser)")
