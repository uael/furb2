//! trust: what a folder brings counts only once the person said yes to it, as it was then. He says so in his own file, in the part for that very
//! folder, so no file that somebody else wrote can say it for him.
use super::{Config, Layer, Source, Wish, given, on, parts, put, stamp, written};
use crate::{Kit, Known, Stamp, TRUST};
use furb_machine::files::{self, Outcome};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fs, io::{ErrorKind, Read as _}, path::{Path, PathBuf}};

/// What takes all that a folder brings, also what it brings later.
const ALL: &str = "*";
/// The most files and folders of a kit, and the most bytes in them, that a digest is made of.
const MOST: usize = 256;
const LARGEST: u64 = 8 << 20;
/// How many things one line names.
const NAMED: usize = 8;
/// How much of a value one line shows.
const SHOWN: usize = 300;
/// How much of a text that a kit handed over he is shown, and the longest name of one.
const READS: usize = 4000;
const LONGEST: usize = 300;
/// The file in the folder of a session with what its kits handed over. It outlives the daemon, so a yes after a restart takes what he read before.
const HANDED: &str = "handed.json";
pub(super) const ELSEWHERE: &str = "it counts only in the part of your own file for one folder, where /config trust yes writes it";

/// What the person said yes to in this folder: `*`, or a thing with its digest, such as `kit <name> <digest>` or `<key> <digest>`.
#[derive(Clone, Debug, Default)]
pub(super) struct Trust {
  said: Vec<String>,
  /// The file and the line that say it.
  pub(super) from: Option<(String, usize)>,
}

/// What this folder brings and nobody said yes to.
#[derive(Clone, Debug, Serialize)]
pub(super) struct Waiting {
  /// `kit <name>`, or the key of a setting.
  name: String,
  /// The digest of what stands there now. A kit with a link in it, or one that is too large, has none.
  digest: Option<String>,
  pub(super) file: String,
  pub(super) line: usize,
  /// The value of the setting, or what the kit says of itself.
  value: Value,
  /// How many signs of it are left out, for one that a kit handed over. That one stands in no file of settings, so its line is 0.
  more: usize,
  /// Where that value sends what furb asks, and with it a key of the person, in words for him.
  sends: Vec<String>,
  #[serde(skip)]
  pub(super) kit: Option<Kit>,
}

/// What a kit found in this folder and starts only after a yes, such as a server.
#[derive(Clone, PartialEq, Eq, Serialize, Deserialize)]
struct Handed {
  digest: String,
  /// Its text, or the first part of a long one, and how many signs that leaves out.
  text: String,
  more: usize,
}

fn handed(path: &Path) -> Outcome<BTreeMap<String, Handed>> {
  match fs::read(path) {
    Err(why) if why.kind() == ErrorKind::NotFound => Ok(BTreeMap::new()),
    got => got.map_err(|why| why.to_string()).and_then(|text| serde_json::from_slice(&text).map_err(|why| why.to_string())).map_err(|why| format!("{}: {why}", path.display())),
  }
}

impl Trust {
  fn all(&self) -> bool { self.said.iter().any(|one| one == ALL) }

  fn takes(&self, name: &str, digest: &str) -> bool {
    self.said.iter().any(|one| one.rsplit_once(' ') == Some((name, digest)))
  }

  pub(super) fn value(&self) -> Value { json!(self.said) }
}

/// Half of a digest tells two texts apart, and a line with many of them can still be read.
fn half(mut digest: String) -> String {
  digest.truncate(32);
  digest
}

fn of_value(key: &str, value: &Value) -> String { half(files::digest(json!([key, value]).to_string().as_bytes())) }

/// The digest of all that stands in the folder of a kit. The marks are from before each was read, so a change in between shows later.
fn of_kit(kit: &Path, stamps: &mut Vec<Stamp>) -> Option<String> {
  let (first, mut folders, mut left, mut all) = (stamps.len(), vec![kit.to_owned()], LARGEST, BTreeMap::new());
  while let Some(path) = folders.pop() {
    stamps.push((path.clone(), stamp(&path)));
    let about = fs::symlink_metadata(&path).ok()?;
    if stamps.len() - first > MOST {
      return None;
    } else if about.is_dir() {
      for one in fs::read_dir(&path).ok()? {
        folders.push(one.ok()?.path());
      }
    } else if about.is_file() {
      let mut bytes = Vec::new();
      let read = fs::File::open(&path).ok()?.take(left + 1).read_to_end(&mut bytes).ok()?;
      left = left.checked_sub(u64::try_from(read).ok()?)?;
      all.insert(path.strip_prefix(kit).ok()?.to_str()?.to_owned(), files::digest(&bytes));
    } else {
      return None;
    }
  }
  Some(half(files::digest(json!(all).to_string().as_bytes())))
}

/// What a stranger wrote, as one line holds it.
pub(super) fn escaped(text: &str) -> String { text.escape_debug().to_string().replace("\\\"", "\"").replace("\\'", "'") }

/// A name that a stranger chose.
fn plain(name: &str) -> String { escaped(&name.chars().take(80).collect::<String>()) }

/// Each address in a value, whole, with the secret that stands beside it. One with none is told too: a kit can have a key for it from elsewhere, as
/// from the environment for a service that it knows by name.
fn sends(value: &Value, key: Option<&Value>, to: &mut Vec<String>) {
  match value {
    Value::String(at) if at.contains("://") => {
      let key = key.map_or_else(|| "a key of yours can go".to_owned(), |key| format!("your key in {} goes", escaped(&written(key))));
      to.push(format!("{key} to {}", escaped(at)));
    }
    Value::Array(all) => all.iter().for_each(|one| sends(one, key, to)),
    Value::Object(all) => {
      let secret = |one: &&Value| ["file", "env", "keychain"].iter().any(|place| one.get(place).is_some_and(Value::is_string));
      let key = all.values().find(secret).or(key);
      all.values().for_each(|one| sends(one, key, to));
    }
    Value::Null | Value::Bool(_) | Value::Number(_) | Value::String(_) => {}
  }
}

fn listed<'a>(names: impl Iterator<Item = &'a str>) -> String {
  let mut names: Vec<String> = names.map(plain).collect();
  let more = names.len().saturating_sub(NAMED);
  names.truncate(NAMED);
  names.join(", ") + &if more == 0 { String::new() } else { format!(" and {more} more") }
}

/// Reading.
impl Config {
  /// Whether a part of the file of the person is for this very folder, or for the same one in the repository of this worktree.
  pub(super) fn exact(&self, part: &str) -> bool {
    let part = self.long(part);
    part == self.places.folder || self.origin.as_ref() == Some(&part)
  }

  /// Read what he said yes to, and what the kits handed over. While his file cannot be read, what `known` says of it stays.
  pub(super) fn trusted(&mut self, mine: Option<&Source>, known: &Known) {
    let file = self.places.short(&self.shipped.mine);
    let mut lost = mine.is_none() && self.wrong.iter().any(|one| one.file == file);
    let parts = mine.and_then(|mine| Some((mine, mine.doc.get("project")?.as_table_like()?)));
    for (mine, (path, part)) in parts.into_iter().flat_map(|(mine, all)| all.iter().map(move |part| (mine, part))) {
      let Some(part) = part.as_table_like().filter(|part| part.contains_key(TRUST) && self.exact(path)) else { continue };
      let from = (file.clone(), mine.line(part, TRUST));
      match given::<Vec<String>>(part.get(TRUST)) {
        Ok(said) => { self.trust.said.extend(said); self.trust.from = Some(from) }
        Err(why) => { self.refuse((from.0, from.1, Layer::Project), TRUST, why); lost = true }
      }
    }
    if lost && let Some((Value::Array(said), Some(from))) = known.get(TRUST) && from.0 == file {
      self.trust.said.extend(said.iter().filter_map(Value::as_str).map(str::to_owned));
      self.trust.from = Some(from.clone());
    }
    self.found();
  }

  /// Whether a kit in the folder of the project may be found. One that may not waits.
  pub(super) fn lets_kit(&mut self, name: &str, folder: &Path, read: impl FnOnce(&mut Self) -> Option<Kit>) -> bool {
    if self.trust.all() || *folder == self.shipped.home.join("kits").join(name) {
      return true;
    }
    let (digest, thing) = (of_kit(folder, &mut self.stamps), format!("kit {name}"));
    if digest.as_ref().is_some_and(|digest| self.trust.takes(&thing, digest)) {
      return true;
    }
    let (kit, file) = (read(self), self.places.short(&folder.join("kit.toml")));
    let about = kit.as_ref().and_then(|kit| kit.settings.first()).map_or("", |on| on.about.as_str());
    self.waits.push(Waiting { name: thing, digest, file, line: 1, value: json!(about), more: 0, sends: Vec::new(), kit });
    false
  }

  /// Whether this value of the file of the project may hold. One that may not waits.
  pub(super) fn lets(&mut self, key: &str, value: &Value, (file, line): (&str, usize)) -> bool {
    let lets = self.holds_yes(key, value);
    if !lets {
      let mut to = Vec::new();
      sends(value, None, &mut to);
      self.waits.push(Waiting { name: key.to_owned(), digest: Some(of_value(key, value)), file: file.to_owned(), line, value: value.clone(), more: 0, sends: to, kit: None });
    }
    lets
  }

  /// Whether he said yes to this value of the file of the project, or that file is his own.
  pub(super) fn holds_yes(&self, key: &str, value: &Value) -> bool { self.yes(key, &of_value(key, value)) }

  fn yes(&self, name: &str, digest: &str) -> bool { self.trust.all() || self.shared() == self.shipped.mine || self.trust.takes(name, digest) }

  /// Find what the kits of this session handed over and nobody said yes to.
  fn found(&mut self) {
    let Some(path) = self.handed() else { return };
    self.stamps.push((path.clone(), stamp(&path)));
    let folder = self.places.short(&self.places.folder);
    match handed(&path) {
      Ok(all) => for (name, Handed { digest, text, more }) in all {
        if !self.yes(&name, &digest) {
          self.waits.push(Waiting { name, digest: Some(digest), file: folder.clone(), line: 0, value: json!(text), more, sends: Vec::new(), kit: None });
        }
      },
      Err(why) => self.refuse((self.places.short(&path), 0, Layer::Default), "", why),
    }
  }

  fn handed(&self) -> Option<PathBuf> { Some(self.shipped.own.parent()?.join(HANDED)) }

  pub(super) fn waits_for(&self, key: &str) -> bool { self.waits.iter().any(|one| one.name == key) }
}

/// Asking.
impl Config {
  /// Whether each thing that a kit is about to run holds, by its name and its text: nothing for one that does, else why not, for a person. What
  /// waits is kept for him, and a thing with no text is gone.
  pub(crate) fn hand(&self, things: &BTreeMap<String, Option<String>>) -> Outcome<BTreeMap<String, String>> {
    let path = self.handed().ok_or("no session is open here")?;
    let lock = self.lock()?;
    let (was, mut said) = (handed(&path)?, BTreeMap::new());
    let mut all = was.clone();
    for (name, text) in things {
      all.remove(name);
      let digest = of_value(name, &json!(text));
      let why = match text {
        Some(_) if !self.is_thing(name) => format!("{} is no name for what a folder brings: it says on one line what that is, with its path, and is no setting and no kit", plain(name)),
        Some(text) if !self.yes(name, &digest) => {
          let (text, more) = (text.chars().take(READS).collect(), text.chars().count().saturating_sub(READS));
          all.insert(name.clone(), Handed { digest, text, more });
          format!("{} came with this folder, and nothing of it runs until a person says yes to it: he types /config trust yes himself. /config trust shows it", escaped(name))
        }
        _ => String::new(),
      };
      said.insert(name.clone(), why);
    }
    if all != was {
      files::replace(&path, json!(all).to_string().as_bytes()).map_err(|why| format!("{}: {why}", path.display()))?;
    }
    drop(lock);
    Ok(said)
  }

  /// Whether a kit may name a thing so. The yes to a setting or to a kit stands under its own name, and no other thing may take that.
  fn is_thing(&self, name: &str) -> bool {
    let taken = ["kit ", "kits.", "models."].iter().any(|head| name.starts_with(head)) || self.setting(name).is_ok();
    !taken && !name.trim().is_empty() && name.len() <= LONGEST && !name.chars().any(char::is_control)
  }

  /// What waits, by one digest of all of it, and the words that ask a person for it.
  pub(crate) fn waits(&self) -> Option<(String, String)> {
    if self.waits.is_empty() {
      return None;
    }
    let named: Vec<(&str, Option<&str>)> = self.waits.iter().map(|one| (one.name.as_str(), one.digest.as_deref())).collect();
    let what = files::digest(json!([self.places.folder, named]).to_string().as_bytes());
    let whole: Vec<&str> = named.iter().filter(|(_, digest)| digest.is_none()).map(|(name, _)| *name).collect();
    let whole = if whole.is_empty() { String::new() } else { format!(". Only all takes {}, which holds a link or is too large to compare", listed(whole.into_iter())) };
    let sends: Vec<&str> = self.waits.iter().flat_map(|one| &one.sends).map(String::as_str).collect();
    let sends = if sends.is_empty() { String::new() } else { format!(". After a yes {}", sends.join(", and ")) };
    Some((what, format!(
      "{} brings {}{sends}. Nothing of it counts before a person says yes: /config trust shows each, /config trust yes takes them as they are now, /config trust all also what comes later{whole}. In a terminal it is `furb config trust yes`",
      self.places.short(&self.places.folder), listed(named.iter().map(|(name, _)| *name)),
    )))
  }

  /// The kits that wait.
  pub(super) fn brought(&self) -> impl Iterator<Item = &Kit> { self.waits.iter().filter_map(|one| one.kit.as_ref()) }

  /// Each thing that waits, a line for each.
  pub(super) fn told_waits(&self) -> String {
    let told = |one: &Waiting| {
      if one.line == 0 {
        let text: String = one.value.as_str().unwrap_or_default().lines().flat_map(|line| ["    ".to_owned(), escaped(line), "\n".to_owned()]).collect();
        let cut = if one.more == 0 { String::new() } else { format!("    .. and {} signs more: read them where it stands, before you say yes\n", one.more) };
        return format!("{} waits\n{text}{cut}", escaped(&one.name));
      }
      let (value, file) = (escaped(&written(&one.value)), escaped(&one.file));
      let sends: String = one.sends.iter().flat_map(|to| ["    After a yes ", to, "\n"]).collect();
      let cut = if value.chars().count() > SHOWN { format!(" .. and more, which stands in {file}") } else { String::new() };
      format!("{} waits  ({file}:{})\n{sends}    {value:.SHOWN$}{cut}\n", plain(&one.name), one.line)
    };
    self.waits.iter().map(told).collect()
  }
}

/// Changing. Each takes the lock of the settings, which its caller holds.
impl Config {
  /// What `/config trust <word>` says: yes to all that waits as it is now, to all that ever comes, or to nothing any more.
  pub(super) fn meant(&self, word: &str) -> Option<Vec<String>> {
    match word {
      "yes" => Some(self.waits.iter().filter_map(|one| Some(format!("{} {}", one.name, one.digest.as_ref()?))).chain(self.trust.said.iter().cloned()).collect()),
      "all" => Some(vec![ALL.to_owned()]),
      "no" => Some(Vec::new()),
      _ => None,
    }
  }

  /// Write what he says yes to, and tell what counts from now on.
  pub(super) fn say(&self, asked: &Wish) -> Outcome<String> {
    if !matches!(asked.place.as_str(), "" | "here") {
      return Err(format!("{TRUST}: {ELSEWHERE}"));
    }
    let (want, lock) = (self.wants(TRUST, &asked.value)?, self.lock()?);
    if asked.value.as_str().is_some_and(|word| word.trim() == "yes") {
      self.accept(self.waits.iter().filter_map(|one| Some((one.name.as_str(), one.digest.clone()?))))?;
    } else {
      self.change(&self.shipped.mine, |doc| put(doc, &way(Some(self.here(doc)), TRUST), want.as_ref()))?;
    }
    drop(lock);
    let new = self.again(&Known::new()).kept();
    let from = new.trust.from.as_ref().map_or_else(String::new, |(file, line)| format!(" ({file}:{line})"));
    let folder = self.places.short(&self.places.folder);
    let now = if new.trust.all() {
      format!("all that {folder} brings counts, now and after each change{from}")
    } else if new.trust.said.is_empty() {
      format!("nothing that {folder} brings counts")
    } else {
      format!("from {folder} these count, each as it is now: {}{from}", listed(new.trust.said.iter().filter_map(|one| Some(one.rsplit_once(' ')?.0))))
    };
    Ok(new.waits().map_or(now.clone(), |(_, waits)| format!("{now}. {waits}")))
  }

  /// Take these things as they are, beside what he said yes to before. Of one thing only the newest digest stays. It reads what stands in the
  /// file now, since two changes can come before anybody reads the settings again.
  pub(super) fn accept<'a>(&self, more: impl Iterator<Item = (&'a str, String)>) -> Outcome<()> {
    self.change(&self.shipped.mine, |doc| {
      let to = way(Some(self.here(doc)), TRUST);
      let mut said: Vec<String> = given(to.iter().try_fold(doc.as_item(), |item, part| item.get(part)))?;
      if said.iter().any(|one| one == ALL) {
        return Ok(());
      }
      for (name, digest) in more {
        said.retain(|one| one.rsplit_once(' ').is_none_or(|(old, _)| old != name));
        said.push(format!("{name} {digest}"));
      }
      put(doc, &to, Some(&json!(said)))
    })
  }

  /// What `set` writes into the file of the project counts at once.
  pub(super) fn accept_value(&self, key: &str, value: &Value) -> Outcome<()> {
    self.accept([(key, of_value(key, value))].into_iter())
  }

  /// To turn a kit on that waits, for this folder or for all who have it, takes this one as it is now.
  pub(super) fn accept_kit(&self, asked: &Wish) -> Outcome<Option<Self>> {
    let turns = |one: &&Waiting| one.kit.as_ref().is_some_and(|kit| on(&kit.name) == asked.key);
    let Some(one) = self.waits.iter().find(turns).filter(|_| matches!(asked.place.as_str(), "here" | "project")) else { return Ok(None) };
    if self.wants(&asked.key, &asked.value)? != Some(json!(true)) {
      return Ok(None);
    }
    let digest = one.digest.clone().ok_or_else(|| format!("{} holds a link or is too large to compare, so only /config trust all takes it", plain(&one.name)))?;
    let lock = self.lock()?;
    self.accept([(one.name.as_str(), digest)].into_iter())?;
    drop(lock);
    Ok(Some(self.again(&Known::new())))
  }
}

/// The way to a key in a file, in the part of a folder when it is for one.
pub(super) fn way(part: Option<String>, key: &str) -> Vec<String> {
  part.map(|part| ["project".to_owned(), part]).into_iter().flatten().chain(parts(key).into_iter().map(str::to_owned)).collect()
}
