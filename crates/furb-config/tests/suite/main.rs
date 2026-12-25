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

/// The settings of a kit that he took away had gone, and the head of their table alone was a fault in red in each session.
#[test]
fn the_empty_table_of_a_kit_that_is_gone_is_no_fault() {
  let top = env::temp_dir().join(format!("furb-config-empty-{}", process::id()));
  let (root, mine) = (top.join("root"), top.join("mine.toml"));
  kit(&root, "a");
  let shipped = Shipped { root: root.clone(), home: top.join("home"), mine: mine.clone(), own: top.join("own/furb.toml") };
  let places = Places { folder: top.join("work"), home: top.clone(), furb: root, kept: top.join("home"), own: None };
  let tells = |text: &str| { fs::write(&mine, text).unwrap(); Config::read(&shipped, &places).told("").unwrap().contains("no kit has the name gone") };
  assert!(tells("[kits.gone]\non = true\n"), "a line for a kit that is gone says nothing");
  assert!(!tells("[kits.gone]\n"), "an empty table is told as wrong");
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

/// A kit for a newer furb was refused with a fault of its settings, which this one could not read, and nothing said that furb is too old.
#[test]
fn a_kit_says_which_furb_it_needs() {
  let top = env::temp_dir().join(format!("furb-config-needs-{}", process::id()));
  let root = top.join("root");
  for name in ["a", "later", "torn"] {
    kit(&root, name);
  }
  let shipped = Shipped { root: root.clone(), home: top.join("home"), mine: top.join("mine.toml"), own: top.join("own/furb.toml") };
  let places = Places { folder: top.join("work"), home: top.clone(), furb: root.clone(), kept: top.join("home"), own: None };
  let gives = |name: &str, head: &str| fs::write(root.join("kits").join(name).join("kit.toml"), format!("about = \"The kit {name}.\"\n{head}\n")).unwrap();
  let stand = |config: &Config| ["a", "later", "torn"].map(|name| config.kit(name).is_some());
  let before = Config::read(&shipped, &places);
  assert_eq!(stand(&before), [true; 3], "a kit that names no furb");

  let ours = env!("CARGO_PKG_VERSION");
  let mut numbers = ours.split('.');
  // Of the same length or longer and with a smaller first digit, as 0.10 beside 0.9, so texts that are compared take it for an older one.
  let newer = format!("{}.1{}", numbers.next().unwrap(), "0".repeat(numbers.next().unwrap().len()));
  gives("later", &format!("furb = \"{newer}\"\n[settings.word]\ntype = \"of tomorrow\""));
  gives("torn", "furb = \"new\"");
  let (told, line) = (|config: &Config| config.told("").unwrap(), format!("kits/later/kit.toml:1: it needs furb {newer}, and this is furb {ours}: https://"));
  for config in [Config::read(&shipped, &places), before.again()] {
    assert!(!stand(&config)[1], "it runs on a furb that is too old");
    assert_eq!((told(&config).matches(&line).count(), told(&config).contains("of tomorrow")), (1, false), "{}", told(&config));
    assert!(told(&config).contains("The kit later is left out until then") && told(&config).contains("furb = \"new\" is no version"), "{}", told(&config));
  }
  for old in [ours, "0.1", "0"] {
    gives("later", &format!("furb = \"{old}\""));
    assert!(stand(&before.again())[1], "{old} is newer than {ours}");
  }
  fs::remove_dir_all(&top).unwrap();
}
