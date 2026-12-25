"""A person turns the way of his phone on and off by one command, and names a device as he reads it, also one of several words."""
LINES = {"/tailnet end Red phone": {"act": "end", "device": "Red phone"}, "/tailnet on": {"act": "on"}}

def named(texts, Walk):
  """What he types reaches the program as he wrote it, and with no word it says how things stand."""
  for line, words in ("/tailnet", "''"), ("/tailnet on", "on"), ("/tailnet end Red phone; rm x", "end 'Red phone; rm x'"):
    w = Walk(texts, ["tailnet"]); w.step("kit", "tailnet", texts["tailnet"], {"folder": "/kits/tailnet"}); w.command(line)
    ran = [a[2][0] for a in w.open.values() if a[0] == "bash"]
    if ran != [f"python3 /kits/tailnet/tailnet.py {words}"]: return f"{line} runs {ran}"

SCENES = {"a device is named": named}
PLANTS = [("a name of several words falls apart", "return bash(shlex.join([", "return bash(' '.join(["), ("the name of the device is lost", "act, *[device] * bool(device)", "act")]
