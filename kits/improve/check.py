LINES = {"/test_on_past x = 1": {"text": "x = 1"}, "/replace_code x = 1": {"text": "x = 1"}}
PROGRAMS = ["await replace_code(furb.source)", "print(await test_on_past('x = 1', 'memory'))"]
