LINES = {"/pane npm run dev": {"command": "npm run dev"}, "/pane side=tab git diff": {"command": "git diff", "side": "tab"}, "/reveal a shot.png": {"what": "a shot.png"}}
PROGRAMS = ["p = Pane('block:1'); await p.type('x'); await p.press('ctrl+c'); await p.screen(grep('x'))", "print(await Pane('block:1').ended())", "await reveal('a.png')"]
