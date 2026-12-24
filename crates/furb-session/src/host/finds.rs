//! finds: who waits for names, and the lists in which they are sought.
use super::{Host, Job};
use crate::{Result, paths::{Found, Listed, Seek}};
use furb_machine::{files::Outcome, now};
use serde_json::{Value, json};
use std::{collections::BTreeMap, path::{Path, PathBuf}, sync::Arc};

/// A list that is older, in seconds, is read anew as he writes on. The one of before is sought meanwhile.
const AGE: f64 = 1.0;
/// The lists of so many folders are held. The one that was read longest ago goes first.
const FOLDERS: usize = 4;

/// What a client seeks in the names of a folder, under the key of its line.
#[derive(Clone)]
pub(crate) struct Search {
  pub(crate) key: String,
  pub(crate) folder: PathBuf,
  pub(crate) seek: Seek,
}

/// The searches of one client.
#[derive(Default)]
pub(crate) struct Searches {
  runs: bool,
  /// The newest one, which begins once that one has ended and the list stands.
  next: Option<Search>,
  /// The last one that began on a list that is read anew. It is answered once more when that is done, so a file that is new shows without another key.
  early: Option<Search>,
}

/// The list of a folder. A takeover by a newer build loses each, and the next word reads it again.
pub(super) enum Folder {
  /// It is read, and this stood before.
  Reads(Option<Arc<Listed>>),
  /// It was read at this time, or why that failed over what stood before.
  Stands { listed: Arc<Listed>, at: f64, why: String },
}

/// The list of a folder as it stands now, which begins to be read when it is too old. There is none before the first read ends.
fn list(folders: &mut BTreeMap<PathBuf, Folder>, jobs: &mut Vec<Job>, folder: &Path) -> Option<(Arc<Listed>, String)> {
  let stood = match folders.get(folder) {
    Some(Folder::Reads(was)) => return was.clone().map(|listed| (listed, String::new())),
    Some(Folder::Stands { listed, at, why }) => {
      let stood = (Arc::clone(listed), why.clone());
      if now() - at < AGE {
        return Some(stood);
      }
      Some(stood)
    }
    None => None,
  };
  let read = |(folder, one): (&PathBuf, &Folder)| if let Folder::Stands { at, .. } = one { Some((*at, folder.clone())) } else { None };
  if stood.is_none() && folders.len() >= FOLDERS && let Some((_, oldest)) = folders.iter().filter_map(read).min_by(|a, b| a.0.total_cmp(&b.0)) {
    folders.remove(&oldest);
  }
  // What git holds comes in a moment, and what it does not know yet can take seconds. So the first list is the short one.
  jobs.push(Job::List { folder: folder.to_owned(), whole: stood.is_some() });
  folders.insert(folder.to_owned(), Folder::Reads(stood.as_ref().map(|(listed, _)| Arc::clone(listed))));
  stood
}

impl Host {
  /// What a client seeks now, from the folder in which this agent works. It takes the place of what still waits, so a word for each key holds up none of
  /// its lines.
  pub(super) fn finds(&mut self, (client, key): (u64, String), to: &str, (word, folders, outside): (String, bool, bool)) -> Result<()> {
    let places = &self.home.places;
    let works = self.agents.get(to).and_then(|session| serde_json::from_str::<Value>(&session.works.now).ok());
    let folder = places.real(".", works.as_ref().and_then(|works| works.get("folder")?.as_str()).unwrap_or("."));
    let search = Search { key, folder, seek: Seek { word, folders, within: (!outside).then(|| places.folder.clone()) } };
    // The calls of all agents are one client, so none of them takes the place of another.
    let Some(one) = self.clients.get_mut(&client) else {
      self.jobs.push(Job::Seek { client, search, places: Arc::clone(&self.home.places), listed: None, why: String::new() });
      return Ok(());
    };
    one.searches.early = None;
    let over = one.searches.next.replace(search);
    self.seek(client);
    over.map_or(Ok(()), |over| self.put(client, &json!({"seen": over.key}).to_string()))
  }

  /// Begin what a client seeks, once its last search has ended and the list stands.
  fn seek(&mut self, client: u64) {
    let Some(one) = self.clients.get_mut(&client).filter(|one| !one.searches.runs) else { return };
    let Some(search) = one.searches.next.take() else { return };
    match list(&mut self.folders, &mut self.jobs, &search.folder).or_else(|| search.seek.opens().then(Default::default)) {
      Some((listed, why)) => {
        one.searches.runs = true;
        one.searches.early = matches!(self.folders.get(&search.folder), Some(Folder::Reads(_))).then(|| search.clone());
        self.jobs.push(Job::Seek { client, search, places: Arc::clone(&self.home.places), listed: Some(listed), why });
      }
      None => one.searches.next = Some(search),
    }
  }

  /// A folder was read, so each search that waited for it begins, and what was sought in the list of before is sought again.
  pub(super) fn listed(&mut self, folder: PathBuf, whole: bool, got: Outcome<Listed>) {
    let was = if let Some(Folder::Reads(was)) = self.folders.remove(&folder) { was } else { None };
    let stands = |listed, why| Folder::Stands { listed, at: now(), why };
    let one = match got {
      Ok(listed) if whole => stands(Arc::new(listed), String::new()),
      Ok(listed) => {
        self.jobs.push(Job::List { folder: folder.clone(), whole: true });
        Folder::Reads(Some(Arc::new(listed)))
      }
      Err(why) => stands(was.unwrap_or_default(), why),
    };
    self.folders.insert(folder, one);
    let clients: Vec<u64> = self.clients.keys().copied().collect();
    for client in clients {
      if let Some(one) = self.clients.get_mut(&client) && one.searches.next.is_none() {
        one.searches.next = one.searches.early.take();
      }
      self.seek(client);
    }
  }

  /// A search ended, and the newest word that came meanwhile is next.
  pub(super) fn sought(&mut self, client: u64, key: &str, got: Outcome<Found>) -> Result<()> {
    if let Some(one) = self.clients.get_mut(&client) {
      one.searches.runs = false;
    }
    let found = got.unwrap_or_else(|fault| Found { fault, ..Found::default() });
    self.put(client, &json!({"seen": key, "fault": found.fault, "many": found.many, "paths": found.paths}).to_string())?;
    self.seek(client);
    Ok(())
  }
}
