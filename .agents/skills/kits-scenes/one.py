"""one.py FUNCTION [WORDS]...: one scene of xtask/check/orders.py by its function, then each planted fault of the engine whose name holds one of these words. None is a scene that holds."""
import sys
sys.path.insert(0, "xtask/check")
import orders

scene, words = vars(orders)[sys.argv[1]], sys.argv[2:]
engine = next(name for name, text in orders.TEXTS.items() if "\ndef receive(kind" in text)
print("as it stands:", scene(orders.TEXTS, orders.Walk))
for fault, old, new in orders.PLANTS:
  if any(word in fault for word in words):
    times = orders.TEXTS[engine].count(old)
    print(f"{fault}:", scene({**orders.TEXTS, engine: orders.TEXTS[engine].replace(old, new)}, orders.Walk) if times == 1 else f"its place stands {times} times")
