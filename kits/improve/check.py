LINES = {"/test_on_past x = 1": {"text": "x = 1"}, "/change x = 1": {"text": "x = 1"}}
PROGRAMS = ["await change(furb.source)", "print(await test_on_past('x = 1', 'memory'))"]
