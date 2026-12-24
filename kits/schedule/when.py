#!/usr/bin/env python3
"""when.py: the next time of a job on the clock of this machine. It reads {"after": seconds since the epoch, "clock": [hour, minute, second], "days": days of the week from 0 for
Monday, or null, "date": [year, month, day] or null} and prints [seconds, that time in words]. A day has 23 or 25 hours when the summer time begins or ends, so it counts days and never seconds."""
import json, sys, time

asked = json.load(sys.stdin)
day = asked["date"] or time.localtime(asked["after"])[:3]
for more in range(1 if asked["date"] else 9):  # the time of today can be over, so a day of the week comes within eight days
  at = time.mktime((day[0], day[1], day[2] + more, *asked["clock"], 0, 0, -1))
  if at > asked["after"] and (asked["days"] is None or time.localtime(at).tm_wday in asked["days"]):
    print(json.dumps([at, time.strftime("%a %d %B at %H:%M" + ":%S" * bool(asked["clock"][2]) + " %Z", time.localtime(at))]))
    break
else:
  sys.exit("that time is over: " + "-".join("%02d" % one for one in day))
