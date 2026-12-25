"""licenses: may furb hold each crate that Cargo.lock names, and does each one that it holds bring its notice?

Each crate is held to FITS in xtask/notices.py, by the license that its Cargo.toml gives. A license that is not there is a fault too, until somebody has read it.

  python3 xtask/check/licenses.py            all crates, with a planted fault for each law"""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.licenses]
# when = "change"
# on = "cargo"
# reads = ["Cargo.lock", "Cargo.toml", "crates/*/Cargo.toml", "xtask/Cargo.toml", "xtask/notices.py", "LICENSE", "LICENSE-KITS"]
# ///
import pathlib, sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import notices

PLANTS = {  # a license that a crate could name, and whether furb may hold it
  "GPL-2.0-only": False, "SSPL-1.0": False, "BUSL-1.1": False, "": False, None: False, "Some-New-1.0": False, "MIT AND GPL-2.0-only": False, "(MIT OR Apache-2.0) AND SSPL-1.0": False, "MIT OR": False, "Apache-2.0 WITH Some-exception": False,
  "MIT OR GPL-2.0-only": True, "MIT/Apache-2.0": True, "(MIT OR Apache-2.0) AND Unicode-3.0": True,
}

def main():
  faults = [f"FAULT {one['name']} {one['version']} comes under {one['license'] or 'no license'}, which xtask/notices.py does not name as one that fits" for one in notices.crates() if not notices.fits(one["license"])]
  faults += [f"NOT SEEN {license!r}" for license, holds in PLANTS.items() if notices.fits(license) != holds]
  text = notices.notices(["aarch64-apple-darwin", "x86_64-unknown-linux-musl"])
  # One license of tracing-core stands in a folder of that crate, compio names its license in Cargo.toml alone, and nucleo-matcher asks for the address of its source.
  faults += [f"FAULT the notices lack {part!r}" for part in ("Mathijs van de Nes", "the authors of compio", "https://crates.io/crates/nucleo-matcher/", "Mozilla Public License") if part not in text]
  print(*faults, f"{len(PLANTS)} planted licenses, {len(faults)} faults, {len(text) // 1000} KB of notices", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())
