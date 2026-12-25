#!/usr/bin/env python3
"""replay: answers as a model does, from the replies of one real run in run.json, at the pace at which they came. What they do is done anew each time: the agents, the commands, the files and the tests."""
import json, os, re, sys, time

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.json")) as file: kept = json.load(file)
if sys.argv[1:2] == ["who"]:
  names = json.load(sys.stdin)["models"]
  print(json.dumps({name: {**({"who": "none needed"} if "*" in name else {}), "has": {name.replace("*", kept["model"]): 1000000}} for name in names})); sys.exit()

with open("ask.json") as file: past = json.load(file)["history"]
now = time.monotonic() - time.time() + os.stat("ask.json").st_mtime  # the start of this program counts too
who = re.findall(r"you are (\S+) with the model", " ".join(text for name, text in past if name == "turn"))[-1]
wrote = [text.strip() for name, text in past if name.startswith("reply")]
heard = next((text for name, text in reversed(past) if name[:1] == "@" or name.startswith("reply")), "")  # his newest words, or a reply that came after them
left = [one for one in kept["replies"].get(who, []) if "".join(text for _, _, text in one[0]).strip() not in wrote]  # by its words and not by a count, since what he says between them gets a reply of its own
stopped = any(name.startswith("from reply") and text.startswith("stopped") for name, text in past)  # what it began is half done, so the kept words would tell what did not happen
spoke = heard and heard.strip() not in wrote  # he said something that no reply answered yet
if not spoke and (stopped or not left): parts, used = [[0, 0, "pass\n"]], 1000  # something else woke the agent, and there is nothing to tell
elif stopped or not left or spoke and kept["says"] not in heard:
  parts, used = [[0, 0, "say(" + json.dumps("This replay was stopped and does not go on: /demo plays it from the start." if stopped else "This replay is of one real run, so nobody reads what you write here. /login signs you in to a model of your own, and back in the card below leads to your session, where furb then answers.") + ")\n"]], 1000
else: parts, used = left[0]
for at, took, text in parts:
  time.sleep(max(0, now + at - time.monotonic()))
  steps = [text[n:n + 5] for n in range(0, len(text), 5)]
  for step in steps: print(json.dumps({"text": step}), flush=True); time.sleep(took / len(steps))
print(json.dumps({"done": {"used": used}}))
