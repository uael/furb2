# The interpreter

How the kernel runs an agent stands in the skill `design-agent`, and what a step keeps in `design-log`. A number behind a way is its weight, and the skill `design` says how one is taken back.

## Which interpreter

| Option | Weight | Why |
|---|---|---|
| **Stock CPython as a WebAssembly interpreter in the daemon** | 86 | No clock, chance, file or address enters but by a recorded event, so a past program cannot read the present. Programs that wait survive a KILL. A copy of an agent takes its running programs too. A step that goes wrong is undone. An open runs no past program again. |
| One native CPython process for each agent, which outlives the daemon | 72 | Native speed. In the sketch, 21 of 27 plain reads gave another value in a new process, so it needs a guard, and the guard had a hole. A lost process runs every past program again. |
| One native process for each agent, a child of the daemon | 68 | One path for each start, but its cost grows with the past. |
| Monty as published | 45 | Parts of Python are missing. |
| Lua | 30 | Models know Python better [inferred]. |

The price: on one mixed computation, the interpreter took 82 ms and native Python 36 ms. A program has no compiled package such as numpy.
A sandbox loads only in the interpreter that made it, so a session names its interpreter by digest and keeps it. It moves to another interpreter by a
replay from its first event, when each call comes out equal. The call `reply` holds the turns, and in them each traceback and repr in the words of
Python. So before the interpreter moves, play real sessions that met errors on the new one: a fault that it words otherwise stops them.
CPython 3.15 keeps WASI 0.1 for its whole life, and its main branch targets WASI 0.3 ([PEP 816](https://peps.python.org/pep-0816/)), so a Python after
it writes the shut imports of `interpreter/interpreter.c` anew: a port, and not a new version. The interpreter is not bound to wasmtime. V8 gave the
same memory byte for byte, but it has no fuel, so the bound of a step needs another form there.

`interpreter/build.sh` makes it from the source of CPython, and `check/interpreter.py` proves that two builds give the same bytes and that the
same events give the same memory. An earlier project ran stock CPython in WebAssembly too and left it: it kept the interpreter shut by patches from
inside, where here the host gives each import, so there is nothing to shut.
