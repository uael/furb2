"""look: which providers /add_provider can add by their name, for the window: each with the variable of its key, and those whose key stands here first."""
import json, os, sys

sys.dont_write_bytecode = True  # the folder of a kit holds only what its author wrote
from openai import SERVICES, STATE, adds, dev, load

why = None
try:
  all_ = dev(15)
except Exception as no:  # with no network the list that was read before still names them
  all_, why = load(os.path.join(STATE, 'dev', 'providers.json')) or {}, 'The list of models.dev cannot be read now: %s' % (getattr(no, 'reason', None) or no)
has = lambda name: bool(os.environ.get(name))
rows = [[name, next(filter(has, one['env']), None) or next(iter(one['env']), ''), any(map(has, one['env']))] for name, one in sorted(all_.items()) if adds(one)]
rows = [row for row in rows if not (row[0] in SERVICES and has(SERVICES[row[0]][1]))]  # that one answers already
print(json.dumps({'why': why} if why and not rows else {'adds': sorted(rows, key=lambda row: not row[2])}))
