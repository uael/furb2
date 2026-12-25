# The kit afar: sessions of other machines in the list

- A kit of its own (78), and no part of `kits/projects` (70): whoever has one machine turns nothing on, and that kit is whole without it. In the core (40) each daemon would hold links of ssh, with the keys of nobody.
- `watch.py` runs beside the window, where the person and his keys are, and not in the session, which can stand elsewhere. For each machine it holds one `furb sessions --json --watch` through ssh (85), so a change there is here in about two seconds. To ask each machine again every ten seconds (50) opened a login each time.
- It never asks for a passphrase or about a new machine (`BatchMode=yes`), since nobody sees its terminal. `furb <machine>:<folder>` by hand does that once, and until then the list says what ssh said.
- An id of such a row is all that leads there, `<id> <machine>:<folder>`, so a press goes by the way of each other session, and the window splits it at its first space. What reads an id as a name of a session here takes its first word.
- The kit gives its rows by `show("told_sessions", {"far": rows, "lost": wrong})`, and the core puts them behind those of here.
- A window that is itself on another machine shows the sessions of that one alone: the names in the setting count from where furb was begun.
- Not there yet: to rename, pause or put away a row of another machine. `furb sessions` acts on this one alone.
