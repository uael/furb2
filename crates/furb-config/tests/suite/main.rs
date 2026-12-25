//! The settings as their caller sees them, on folders that the test makes.
#![cfg(test)]
#![expect(clippy::disallowed_methods, reason = "a test writes as anybody does, also in place")]

use furb_config::{Config, Shipped, Wish};
use furb_machine::files::Places;
use serde_json::{Value, json};
use std::{env, fs, path::Path, process};

fn kit(root: &Path, name: &str) {
  let folder = root.join("kits").join(name);
  fs::create_dir_all(&folder).unwrap();
  fs::write(folder.join("kit.toml"), format!("about = \"The kit {name}.\"\n")).unwrap();
}

/// Each kit of furb went off while the folder of its build was deleted, and a look can come in the middle of that.
#[test]
fn a_kit_of_the_build_stays_while_its_folder_goes() {
  let top = env::temp_dir().join(format!("furb-config-{}", process::id()));
  let (root, away) = (top.join("root"), top.join("away"));
  kit(&root, "a");
  kit(&root, "b");
  fs::write(root.join("furb"), "").unwrap();
  let shipped = Shipped { root: root.clone(), home: top.join("home"), mine: top.join("mine.toml"), own: top.join("own/furb.toml") };
  let places = Places { folder: top.join("work"), home: top.clone(), furb: root.clone(), kept: top.join("home"), own: None };
  let stand = |config: &Config| ["a", "b"].map(|name| config.kit(name).is_some());

  let whole = Config::read(&shipped, &places);
  assert_eq!(stand(&whole), [true, true]);
  fs::remove_dir_all(root.join("kits/a")).unwrap();
  assert!(!whole.stale(), "a look goes at a text beside a built program");
  let without = whole.again();
  assert_eq!(stand(&without), [false, true], "who calls for the texts gets them as they are");
  let line = "kits/a/kit.toml:0: it is gone, so the kit a is off. It comes back with this file";
  assert!(without.told("").unwrap().contains(line) && without.again().told("").unwrap().contains(line), "a kit went off and nothing says so");

  // The program goes first, so no part of what is left counts.
  fs::remove_file(root.join("furb")).unwrap();
  assert!(whole.stale(), "nobody hears that the build goes away");
  let half = whole.again();
  assert_eq!(stand(&half), [true, true], "a look in the middle of a deletion");
  fs::rename(&root, &away).unwrap();
  let gone = half.again();
  assert_eq!(stand(&gone), [true, true], "the whole folder is gone");
  assert!(gone.told("").unwrap().contains("those of before stay"), "nothing says that it is gone");
  kit(&away, "a");
  fs::write(away.join("furb"), "").unwrap();
  fs::rename(&away, &root).unwrap();
  let back = gone.again();
  assert_eq!(stand(&back), [true, true]);
  assert!(!back.stale() && !back.told("").unwrap_or_default().contains("those of before"), "it is back, and the line says that it is gone");
  fs::remove_dir_all(&top).unwrap();
}

/// A change through furb took his comments along, and one of an empty file wiped the settings that it still held.
#[test]
fn a_change_keeps_what_he_wrote() {
  let top = env::temp_dir().join(format!("furb-config-kept-{}", process::id()));
  let (root, mine) = (top.join("root"), top.join("mine.toml"));
  kit(&root, "a");
  let fields = "fields = { name = { type = \"text\", about = \"Its name.\" }, free = { type = \"text\", about = \"A day.\" } }";
  fs::write(root.join("kits/a/kit.toml"), format!("about = \"The kit a.\"\n[settings.accounts]\ntype = \"list of tables\"\nabout = \"Accounts.\"\n{fields}\n")).unwrap();
  fs::create_dir_all(top.join("home")).unwrap();
  let shipped = Shipped { root: root.clone(), home: top.join("home"), mine: mine.clone(), own: top.join("own/furb.toml") };
  let places = Places { folder: top.join("work"), home: top.clone(), furb: root, kept: top.join("home"), own: None };
  let set = |key: &str, value: Value| Config::read(&shipped, &places).set(&Wish { key: key.to_owned(), value, place: String::new() }).unwrap();
  let one = "# the first\n[[kits.a.accounts]]\nname = \"one\"\n# bills go to Anna\nfree = \"none\"\n";
  let two = "\n[[kits.a.accounts]]\n# renewed in March\nname = \"two\"\n";

  fs::write(&mine, format!("# my notes\n# model = \"fable\"\nclose = 20\nmemory = 40\n{one}{two}")).unwrap();
  set("close", json!("default"));
  assert_eq!(fs::read_to_string(&mine).unwrap(), format!("# my notes\n# model = \"fable\"\nmemory = 40\n{one}{two}"));
  set("kits.a.accounts", json!([{"name": "two", "free": "later"}, {"name": "one", "free": "none"}]));
  let kept = format!("# my notes\n# model = \"fable\"\nmemory = 40\n{two}free = \"later\"\n{one}");
  assert_eq!(fs::read_to_string(&mine).unwrap(), kept);

  assert!(!Config::read(&shipped, &places).stale());
  fs::write(&mine, "").unwrap();
  set("memory", json!(30));
  assert_eq!(fs::read_to_string(&mine).unwrap(), kept.replace("40", "30"), "a full disk left an empty file, and a change of it wiped the rest");
  fs::remove_file(&mine).unwrap();
  set("memory", json!(20));
  assert!(!fs::read_to_string(&mine).unwrap().contains("Anna"), "he deleted the file, and a change brought it back");
  fs::remove_dir_all(&top).unwrap();
}

/// `son` was saved among the models for simple tasks, and nothing said that there is no such model.
#[test]
fn a_setting_that_names_a_model_takes_none_that_nobody_answers_for() {
  let top = env::temp_dir().join(format!("furb-config-models-{}", process::id()));
  let (root, mine) = (top.join("root"), top.join("mine.toml"));
  kit(&root, "a");
  let own = "about = \"The kit a.\"\ndefault = true\n[provider]\nprogram = \"a.py\"\nmodels = [\"haiku\", \"opus\"]\n[settings.fallback]\ntype = \"model\"\ndefault = \"\"\nabout = \"Another one.\"\n";
  fs::write(root.join("kits/a/kit.toml"), own).unwrap();
  fs::write(&mine, "cheap = [\"away/one\"]\n").unwrap();
  let shipped = Shipped { root: root.clone(), home: top.join("home"), mine, own: top.join("own/furb.toml") };
  let config = Config::read(&shipped, &Places { folder: top.join("work"), home: top.clone(), furb: root, kept: top.join("home"), own: None });
  let wants = |key: &str, said: &str| config.wants(key, &json!(said));

  for (key, said) in [("cheap", "[\"away/one\", \"son\"]"), ("kits.a.fallback", "son"), ("model", "son")] {
    assert!(wants(key, said).unwrap_err().contains("answers for the model son"), "{key} takes a model that is none");
  }
  assert_eq!(wants("cheap", "[\"away/one\", \"haiku\"]").unwrap(), Some(json!(["away/one", "haiku"])), "what stood there stops a change");
  assert_eq!(["", "cheap", "opus"].map(|said| wants("kits.a.fallback", said).unwrap()), ["", "cheap", "opus"].map(|said| Some(json!(said))));
  fs::remove_dir_all(&top).unwrap();
}
