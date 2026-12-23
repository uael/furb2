# furb: another kernel
# The host sends this in the place of another engine, with the text of the kernel as its last line, so a kernel of any age takes it.
hooks = defaultdict(list)  # the one that takes an engine puts the old hooks back, and adds those that it finds here
def _renew(code):
  import sys
  space = vars(sys.modules["kernel"]); old = dict(space)
  try:
    exec(compile(code, "kernel", "exec"), space)
    space["renewed"](old, code)
  except BaseException:
    space.clear(); space.update(old)
    raise
