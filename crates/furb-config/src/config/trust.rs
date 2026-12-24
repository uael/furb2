//! trust: what a folder brings counts only once the person said yes to it, as it was then. He says so in his own file, in the part for that very
//! folder, so no file that somebody else wrote can say it for him.
use super::{Config, Source, Wish, given, put, stamp};
use crate::{Stamp, TRUST};
use furb_machine::files::{self, Outcome};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use toml_edit::Document;
use std::{collections::BTreeMap, fs, io::{ErrorKind, Read as _}, path::{Path, PathBuf}};

/// What takes all that a folder brings, also what it brings later.
const ALL: &str = "*";
/// What stands in the folder of furb in a project: its settings and its kits, as one thing.
const OWN: &str = ".furb";
/// The most files and folders in there, and the most bytes in them, that a digest is made of.
const MOST: usize = 256;
const LARGEST: u64 = 8 << 20;
/// How many things one line names.
const NAMED: usize = 8;
/// How much of the text of a thing he is shown, and the longest name of one.
const READS: usize = 4000;
const LONGEST: usize = 300;
/// The file in the folder of a session with what its kits handed over. It outlives the daemon, so a yes after a restart takes what he read before.
const HANDED: &str = "handed.json";
pub(super) const ELSEWHERE: &str = "it counts only in the part of your own file for one folder, where /config trust yes writes it";

/// What the person said yes to in this folder: `*`, or a thing with its digest, such as `.furb <digest>`.
#[derive(Clone, Debug, Default)]
pub(super) struct Trust {
  said: Vec<String>,
  /// The file and the line that say it.
  pub(super) from: Option<(String, usize)>,
}

/// What a folder brings by a name: `.furb`, or what a kit found there and starts only after a yes, such as a server.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub(super) struct Thing {
  /// One with a link in it, or that is too large, has none.
  digest: Option<String>,
  /// What he reads before he says yes, or the first part of it, and how many signs that leaves out.
  text: String,
  more: usize,
}

impl Thing {
  fn of(digest: Option<String>, text: &str) -> Self { Self { digest, text: text.chars().take(READS).collect(), more: text.chars().count().saturating_sub(READS) } }
}

fn handed(path: &Path) -> Outcome<BTreeMap<String, Thing>> {
  match fs::read(path) {
    Err(why) if why.kind() == ErrorKind::NotFound => Ok(BTreeMap::new()),
    got => got.map_err(|why| why.to_string()).and_then(|text| serde_json::from_slice(&text).map_err(|why| why.to_string())).map_err(|why| format!("{}: {why}", path.display())),
  }
}

impl Trust {
  fn all(&self) -> bool { self.said.iter().any(|one| one == ALL) }

  fn takes(&self, name: &str, one: &Thing) -> bool {
    self.all() || one.digest.as_deref().is_some_and(|digest| self.said.iter().any(|said| said.rsplit_once(' ') == Some((name, digest))))
  }

  pub(super) fn value(&self) -> Value { json!(self.said) }
}

/// Half of a digest tells two texts apart, and a line with many of them can still be read.
fn half(mut digest: String) -> String {
  digest.truncate(32);
  digest
}

/// The digest of all files at these paths below a folder, and an empty one when there are none. The marks are from before each was read, so a change in
/// between shows later.
fn of_files(folder: &Path, mut paths: Vec<PathBuf>, stamps: &mut Vec<Stamp>) -> Option<String> {
  let (first, mut left, mut all) = (stamps.len(), LARGEST, BTreeMap::new());
  while let Some(path) = paths.pop() {
    stamps.push((path.clone(), stamp(&path)));
    let about = match fs::symlink_metadata(&path) {
      Err(why) if why.kind() == ErrorKind::NotFound => continue,
      about => about.ok()?,
    };
    if stamps.len() - first > MOST {
      return None;
    } else if about.is_dir() {
      for one in fs::read_dir(&path).ok()? {
        paths.push(one.ok()?.path());
      }
    } else if about.is_file() {
      let mut bytes = Vec::new();
      let read = fs::File::open(&path).ok()?.take(left + 1).read_to_end(&mut bytes).ok()?;
      left = left.checked_sub(u64::try_from(read).ok()?)?;
      all.insert(path.strip_prefix(folder).ok()?.to_str()?.to_owned(), files::digest(&bytes));
    } else {
      return None;
    }
  }
  Some(if all.is_empty() { String::new() } else { half(files::digest(json!(all).to_string().as_bytes())) })
}

/// What a stranger wrote, as one line holds it.
pub(super) fn escaped(text: &str) -> String { text.escape_debug().to_string().replace("\\\"", "\"").replace("\\'", "'") }

/// A name that a stranger chose.
fn plain(name: &str) -> String { escaped(&name.chars().take(80).collect::<String>()) }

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

  /// Read what he said yes to, and what the kits handed over.
  pub(super) fn trusted(&mut self, mine: Option<&Source>) {
    let parts = mine.and_then(|mine| Some((mine, mine.doc.get("project")?.as_table_like()?)));
    for (mine, (path, part)) in parts.into_iter().flat_map(|(mine, all)| all.iter().map(move |part| (mine, part))) {
      let Some(part) = part.as_table_like().filter(|part| part.contains_key(TRUST) && self.exact(path)) else { continue };
      let from = (mine.file.clone(), mine.line(part, TRUST));
      match given::<Vec<String>>(part.get(TRUST)) {
        Ok(said) => { self.trust.said.extend(said); self.trust.from = Some(from) }
        Err(why) => self.refuse(from, TRUST, why),
      }
    }
    let mut stamps = Vec::new();
    if let Some(one) = self.own(&mut stamps).filter(|one| !self.trust.takes(OWN, one)) {
      self.waits.insert(OWN.to_owned(), one);
    }
    self.stamps.extend(stamps);
    self.found();
  }

  /// What stands in `.furb` of this folder, or nothing when that is empty or the home of furb itself.
  fn own(&self, stamps: &mut Vec<Stamp>) -> Option<Thing> {
    let (folder, own) = (&self.places.folder, self.places.folder.join(OWN));
    if own == self.shipped.home {
      return None;
    }
    let digest = of_files(folder, vec![self.shared(), own.join("kits")], stamps);
    if digest.as_ref().is_some_and(String::is_empty) {
      return None;
    }
    let kits = fs::read_dir(own.join("kits")).into_iter().flatten().flatten().map(|kit| format!("kit {}\n", plain(&kit.file_name().to_string_lossy())));
    let mut text: Vec<String> = kits.collect();
    text.sort_unstable();
    text.extend(fs::read_to_string(self.shared()));
    Some(Thing::of(digest, &text.concat()))
  }

  /// Whether the settings and the kits of the project count.
  pub(super) fn counts(&self) -> bool { !self.waits.contains_key(OWN) }

  /// Where the home of furb keeps the settings of a project to which he said yes.
  fn agreed(&self, digest: &str) -> PathBuf { self.shipped.home.join("agreed").join(digest) }

  /// The settings of the project to which he said yes, while a change of them waits.
  pub(super) fn before(&self) -> Option<Source> {
    let mut digests = self.trust.said.iter().rev().filter_map(|one| one.strip_prefix(OWN)?.strip_prefix(' '));
    let text = digests.find_map(|digest| fs::read_to_string(self.agreed(digest)).ok())?;
    Some(Source { file: self.places.short(&self.shared()), doc: Document::parse(text).ok()? })
  }

  /// Find what the kits of this session handed over and nobody said yes to.
  fn found(&mut self) {
    let Some(path) = self.handed() else { return };
    self.stamps.push((path.clone(), stamp(&path)));
    match handed(&path) {
      Ok(all) => self.waits.extend(all.into_iter().filter(|(name, one)| !self.trust.takes(name, one))),
      Err(why) => self.refuse((self.places.short(&path), 0), "", why),
    }
  }

  fn handed(&self) -> Option<PathBuf> { Some(self.shipped.own.parent()?.join(HANDED)) }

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
      let one = text.as_ref().map(|text| Thing::of(Some(half(files::digest(json!([name, text]).to_string().as_bytes()))), text));
      let why = match one {
        Some(_) if name == OWN || name.trim().is_empty() || name.len() > LONGEST || name.chars().any(char::is_control) => format!("{} is no name for what a kit finds in a folder: it says on one line what that is, with its path", plain(name)),
        Some(one) if !self.trust.takes(name, &one) => {
          all.insert(name.clone(), one);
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

  /// What waits, by one digest of all of it, and the words that ask a person for it.
  pub(crate) fn waits(&self) -> Option<(String, String)> {
    if self.waits.is_empty() {
      return None;
    }
    let named: Vec<(&str, Option<&str>)> = self.waits.iter().map(|(name, one)| (name.as_str(), one.digest.as_deref())).collect();
    let what = files::digest(json!([self.places.folder, named]).to_string().as_bytes());
    let whole: Vec<&str> = named.iter().filter(|(_, digest)| digest.is_none()).map(|(name, _)| *name).collect();
    let whole = if whole.is_empty() { String::new() } else { format!(". Only all takes {}, which holds a link or is too large to compare", listed(whole.into_iter())) };
    Some((what, format!(
      "{} brings {}. Nothing of it counts before a person says yes: /config trust shows each, /config trust yes takes them as they are now, /config trust all also what comes later{whole}. In a terminal it is `furb config trust yes`",
      self.places.short(&self.places.folder), listed(named.iter().map(|(name, _)| *name)),
    )))
  }

  /// Each thing that waits, a line for each.
  pub(super) fn told_waits(&self) -> String {
    let told = |(name, one): (&String, &Thing)| {
      let text: String = one.text.lines().flat_map(|line| ["    ".to_owned(), escaped(line), "\n".to_owned()]).collect();
      let cut = if one.more == 0 { String::new() } else { format!("    .. and {} signs more: read them where it stands, before you say yes\n", one.more) };
      format!("{} waits\n{text}{cut}", escaped(name))
    };
    self.waits.iter().map(told).collect()
  }
}

/// Changing. Each takes the lock of the settings, which its caller holds.
impl Config {
  /// What `/config trust <word>` says: yes to all that waits as it is now, to all that ever comes, or to nothing any more.
  pub(super) fn meant(&self, word: &str) -> Option<Vec<String>> {
    match word {
      "yes" => Some(self.waits.iter().filter_map(|(name, one)| Some(format!("{name} {}", one.digest.as_ref()?))).chain(self.trust.said.iter().cloned()).collect()),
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
      self.accept(self.waits.iter().filter_map(|(name, one)| Some((name.as_str(), one.digest.clone()?))))?;
    } else {
      self.change(&self.shipped.mine, |doc| put(doc, &way(Some(self.here(doc)), TRUST), want.as_ref()))?;
    }
    drop(lock);
    let new = self.again();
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
    let more: Vec<_> = more.collect();
    if let Some((_, digest)) = more.iter().find(|(name, _)| *name == OWN) {
      self.agree(digest)?;
    }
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

  /// Keep the settings to which he says yes, by the digest that his file names, so that they hold while a change of them waits.
  fn agree(&self, digest: &str) -> Outcome<()> {
    let text = match fs::read(self.shared()) {
      Err(why) if why.kind() == ErrorKind::NotFound => return Ok(()),
      text => text.map_err(|why| format!("{}: {why}", self.shared().display()))?,
    };
    // The file can have changed since he read it, and then this text has another digest.
    if self.own(&mut Vec::new()).and_then(|one| one.digest).is_none_or(|now| now != digest) {
      return Ok(());
    }
    let path = self.agreed(digest);
    path.parent().map_or(Ok(()), fs::create_dir_all).and_then(|()| files::replace(&path, &text)).map_err(|why| format!("{}: {why}", path.display()))
  }

  /// Take `.furb` of this folder as it stands now, since furb itself just changed it.
  pub(super) fn accept_own(&self) -> Outcome<()> {
    self.own(&mut Vec::new()).and_then(|one| one.digest).map_or(Ok(()), |digest| self.accept([(OWN, digest)].into_iter()))
  }

  /// Why nobody changes the file of the project now: what he never said yes to stands beside it at this moment.
  pub(super) fn apart(&self) -> Option<String> {
    let strange = self.own(&mut Vec::new()).is_some_and(|one| !self.trust.takes(OWN, &one));
    strange.then(|| format!("what stands in {OWN} of this folder waits for a yes, so say that first: /config trust shows it, and /config trust yes takes it"))
  }
}

/// The way to a key in a file, in the part of a folder when it is for one.
pub(super) fn way(part: Option<String>, key: &str) -> Vec<String> {
  part.map(|part| ["project".to_owned(), part]).into_iter().flatten().chain(key.split('.').map(str::to_owned)).collect()
}
