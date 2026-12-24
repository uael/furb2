WORDS = 'say("Ready.")'
PLANT = """@complete("agent that stands still")
def _(_): return [["main", "working: a build"]]
"""

def resumes(w):
  """/resume offers whom it can wake: nobody while all goes on, in words, and then the one that he paused."""
  w.resize(100, 40); w.until("to main +script"); w.type("/resume "); w.until("No agent is paused or stopped")
  w.type("\x15/pause main\r"); w.until("paused"); w.rest(0.5)
  w.type("/resume "); w.until("(?m)^ +main +paused")
