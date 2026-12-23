"""mutants.py FILE.py NAME... -- COMMAND: which single edits of these functions does a check not see?

  python3 .agents/skills/testing/mutants.py kits/ceiling/agent.py _hold _spent -- uv run -q --no-project check/orders.py an agent has a ceiling

It makes each edit that still compiles in a copy of your tree, one at a time: a statement is dropped, a condition is turned round, one part of an
`and` or an `or` goes, a filter of a comprehension lets all through. Then it runs COMMAND there. An edit SURVIVES when the command holds: either no
rule asks for that code, so it can go, or a rule has no proof, so write one. It first runs the command on the right text, and stops when that
fails. An edit that raises is caught too and proves little, so read what survives and not the count. For one edit of Rust take trial.py --plant with --build."""
import ast, shutil, subprocess, sys
import trial

def edits(path, raw, names):
  """Each edit as (what it does, the whole new text)."""
  tree, starts = ast.parse(raw), [0]
  for line in raw.splitlines(True): starts.append(starts[-1] + len(line))
  place = lambda node: (starts[node.lineno - 1] + node.col_offset, starts[node.end_lineno - 1] + node.end_col_offset)
  text = lambda node: raw[slice(*place(node))].decode()
  inside = [one for one in ast.walk(tree) if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and one.name in names]
  if missing := {*names} - {one.name for one in inside}: sys.exit(f"{path} has no {', '.join(missing)}")
  found = []
  for node in (node for one in inside for node in ast.walk(one)):
    if isinstance(node, (ast.Expr, ast.Assign, ast.AugAssign, ast.Delete, ast.Return, ast.Raise)) and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)): found.append(("drop", node, "pass"))
    if isinstance(node, (ast.If, ast.IfExp, ast.While)): found.append(("turn round", node.test, f"(not ({text(node.test)}))"))
    if isinstance(node, ast.comprehension): found += [("let all through", test, "True") for test in node.ifs]
    if isinstance(node, ast.BoolOp):
      word = " and " if isinstance(node.op, ast.And) else " or "
      found += [("leave out", left, node, "(" + word.join(f"({text(one)})" for one in node.values if one is not left) + ")") for left in node.values]
  for what, said, *rest in found:
    node, new = rest if len(rest) == 2 else (said, *rest)
    start, end = place(node)
    whole = raw[:start] + new.encode() + raw[end:]
    try: compile(whole, path, "exec")
    except SyntaxError: continue
    yield f"{node.lineno}: {what}: {' '.join(text(said).split())[:110]}", whole

def holds(command, at, tree, most):
  """Whether it ended well within its time. What runs for ever sees the edit too."""
  try: got = trial.runs(command, at, tree, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=most)
  except subprocess.TimeoutExpired: return False, "it never ended"
  return not got.returncode, got.stdout[-1500:]

def main():
  if "--" not in sys.argv[3:]: sys.exit(__doc__)
  cut = sys.argv.index("--")
  file, names, command = sys.argv[1], sys.argv[2:cut], sys.argv[cut + 1:]
  tree, to = trial.copy(name="mutants")
  try:
    good, said = holds(command, to, tree, 600)
    if not good: sys.exit(f"on the right text this fails, so it shows nothing:\n{said}")
    raw, left, count = (to / file).read_bytes(), 0, 0
    for what, whole in edits(file, raw, names):
      (to / file).write_bytes(whole); count += 1
      if holds(command, to, tree, 120)[0]: left += 1; print(f"SURVIVES {what}", flush=True)
    print(f"{count} edits, {left} survive")
    return left > 0
  finally: shutil.rmtree(to, ignore_errors=True)

if __name__ == "__main__": sys.exit(main())
