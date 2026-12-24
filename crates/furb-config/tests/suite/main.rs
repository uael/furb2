//! The settings as their caller sees them, on folders that the test makes.
#![cfg(test)]
#![expect(clippy::disallowed_methods, reason = "a test writes as anybody does, also in place")]

use furb_config::{Config, Known, Shipped};
use furb_machine::files::Places;
use std::{env, fs, path::Path, process};

fn kit(root: &Path, name: &str) {
  let folder = root.join("kits").join(name);
  fs::create_dir_all(&folder).unwrap();
  fs::write(folder.join("kit.toml"), format!("about = \"The kit {name}.\"\n")).unwrap();
}

/// Each kit of furb went off while the folder of its build was deleted, and a look can come in the middle of that.
#[test]
fn a_kit_of_the_build_goes_only_when_it_alone_is_gone() {
  let top = env::temp_dir().join(format!("furb-config-{}", process::id()));
  let (root, away) = (top.join("root"), top.join("away"));
  kit(&root, "a");
  kit(&root, "b");
  let shipped = Shipped { root: root.clone(), home: top.join("home"), mine: top.join("mine.toml"), own: top.join("own/furb.toml") };
  let places = Places { folder: top.join("work"), home: top.clone(), furb: root.clone(), kept: top.join("home"), own: None };
  let none = Known::new();
  let stand = |config: &Config| ["a", "b"].map(|name| config.kit(name).is_some());

  let whole = Config::read(&shipped, &places, &none);
  assert_eq!(stand(&whole), [true, true]);
  fs::remove_dir_all(root.join("kits/a")).unwrap();
  let half = whole.again(&none);
  assert_eq!(stand(&half), [true, true], "a look in the middle of a deletion");
  assert!(half.stale(), "the next look reads all again");

  // The rest goes too, so nobody took the first one away.
  fs::rename(&root, &away).unwrap();
  let gone = half.again(&none).again(&none);
  assert_eq!(stand(&gone), [true, true], "the whole folder is gone");
  assert!(gone.told("").unwrap().contains("those of before stay"), "nothing says that it is gone");
  assert!(!gone.stale(), "nothing changes any more");
  kit(&away, "a");
  fs::rename(&away, &root).unwrap();
  assert_eq!(stand(&gone.again(&none)), [true, true]);

  // Here the build goes on without it, as after a landing that took a kit away.
  fs::remove_dir_all(root.join("kits/a")).unwrap();
  let without = gone.again(&none).again(&none);
  assert_eq!(stand(&without), [false, true]);
  assert!(!without.stale());
  let line = "kits/a/kit.toml:0: it is gone, so the kit a is off. It comes back with this file";
  assert!(without.told("").unwrap().contains(line), "a kit went off and nothing says so: {:?}", without.told(""));
  assert!(without.again(&none).told("").unwrap().contains(line), "the look after it says no more that it is gone");
  assert!(!Config::read(&shipped, &places, &none).told("").unwrap_or_default().contains(line), "a new start names a kit that it never had");
  kit(&root, "a");
  let back = without.again(&none);
  assert_eq!(stand(&back), [true, true], "the kit is back");
  assert!(!back.told("").unwrap_or_default().contains(line), "the kit is back, and the line says that it is gone");
  fs::remove_dir_all(&top).unwrap();
}
