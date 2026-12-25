from hands import Hand, config

F = "kits/store/window.py"

def early_list(change):
  """/kits typed before the window knows the settings still says of each kit below which heading it stands, once they come."""
  h = Hand(change, ("store",)); h.types("/kits"); h.key("enter"); h.step(far=1)
  said = config("kits.store.on", "kits.lamp.on")
  for one, on in zip(said["keys"], (True, False)): one["value"] = on
  h.line(config=said); h.rests()
  heads = [(one.name, one.under) for one in h.own["dialogs"][-1].rows()]
  assert heads[-2:] == [("kits.store.on", "On here"), ("kits.lamp.on", "Off")], heads

LAWS = [(early_list, None, {F: [("own.front = own.front or [", "own.front = own.front and [")]})]
