"""look: how many whole days his phone still reaches this machine, for the window: none when nothing ends soon, and -1 once the sign-in has ended."""
import calendar, json, sys, time

sys.dont_write_bytecode = True  # the folder of a kit holds only what its author wrote
from tailnet import asks

now, days = asks(status=True) or {}, None
if now.get("state") == "NeedsLogin" and not now["url"]: days = -1  # with an address he is on his way already
elif now.get("ends"): days = max(0, int(calendar.timegm(time.strptime(now["ends"][:19], "%Y-%m-%dT%H:%M:%S")) - time.time()) // 86400)
print(json.dumps({"days": days if days is not None and days < 7 else None, "name": now.get("name", "").split(".")[0] or "this machine"}))
