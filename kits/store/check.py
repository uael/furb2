LINES = {"/install ada/kits kit=one": {"repository": "ada/kits", "kit": "one"}}
PROGRAMS = ["print(await install('ada/furb-kit'))", "await upgrade()", "await uninstall('kit')", "await install('ada/kits', kit='one', version='v1')"]
