//! finds: who waits for names, and the lists in which they are sought.
use super::{Host, Job, rare};
use crate::{Result, paths::{self, Found, Listed, Seek}, work::apart};
use compio::time::sleep;
use furb_machine::{files::Outcome, now};
use serde_json::{Value, json};
use std::{collections::BTreeMap, mem, path::PathBuf, sync::Arc, time::Duration};

/// A list is read anew for each word, so a file that came right before it is found, but no sooner than so many seconds after the last time. The one of
/// before is sought meanwhile.
const AGE: f64 = 1.0;
/// The lists of so many folders are held. The one that was read longest ago goes first.
const FOLDERS: usize = 4;

/// What a client seeks in the names of a folder, under the key of its line.
#[derive(Clone)]
struct Search {
  key: String,
  /// When he asked.
  at: f64,
  folder: PathBuf,
  seek: Seek,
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
  /// It began to be read at this time, or why that failed over what stood before.
  Stands { listed: Arc<Listed>, at: f64, why: String },
}

/// Reads the files of a folder, with those that git does not know yet when it is `whole`.
fn reads(folder: PathBuf, whole: bool, wait: f64) -> Job {
  let from = folder.clone();
  let read = async move {
    sleep(Duration::from_secs_f64(wait)).await;
    (now(), Listed::read(from, whole).await)
  };
  rare(read, move |host, got| host.listed(folder, whole, got))
}

/// The list of a folder as it stands now, which begins to be read when it is older than the question. There is none before the first read ends.
fn list(folders: &mut BTreeMap<PathBuf, Folder>, jobs: &mut Vec<Job>, Search { folder, at: asked, .. }: &Search) -> Option<(Arc<Listed>, String)> {
  let (stood, wait) = match folders.get(folder) {
    Some(Folder::Reads(was)) => return was.clone().map(|listed| (listed, String::new())),
    Some(Folder::Stands { listed, at, why }) => {
      let stood = Some((Arc::clone(listed), why.clone()));
      if at >= asked {
        return stood;
      }
      (stood, (at + AGE - now()).clamp(0.0, AGE))
    }
    None => (None, 0.0),
  };
  let read = |(folder, one): (&PathBuf, &Folder)| if let Folder::Stands { at, .. } = one { Some((*at, folder.clone())) } else { None };
  if stood.is_none() && folders.len() >= FOLDERS && let Some((_, oldest)) = folders.iter().filter_map(read).min_by(|a, b| a.0.total_cmp(&b.0)) {
    folders.remove(&oldest);
  }
  // What git holds comes in a moment, and what it does not know yet can take seconds. So the first list is the short one.
  jobs.push(reads(folder.clone(), stood.is_some(), wait));
  folders.insert(folder.clone(), Folder::Reads(stood.as_ref().map(|(listed, _)| Arc::clone(listed))));
  stood
}

impl Host {
  /// What a client seeks now, from the folder in which this agent works. It takes the place of what still waits, so a word for each key holds up none of
  /// its lines.
  pub(super) fn finds(&mut self, (client, key): (u64, String), to: &str, (word, folders, outside): (String, bool, bool)) -> Result<()> {
    let places = &self.home.places;
    let works = self.agents.get(to).and_then(|session| serde_json::from_str::<Value>(&session.works.now).ok());
    let folder = places.real(".", works.as_ref().and_then(|works| works.get("folder")?.as_str()).unwrap_or("."));
    let search = Search { key, at: now(), folder, seek: Seek { word, folders, within: (!outside).then(|| places.folder.clone()) } };
    // The calls of all agents are one client, so none of them takes the place of another.
    let Some(one) = self.clients.get_mut(&client) else {
      self.seeks(client, search, None);
      return Ok(());
    };
    let over = one.searches.next.replace(search);
    self.seek(client)?;
    over.map_or(Ok(()), |over| self.put(client, &json!({"seen": over.key}).to_string()))
  }

  /// Begin what a client seeks, once its last search has ended and the list stands.
  fn seek(&mut self, client: u64) -> Result<()> {
    let Some(one) = self.clients.get_mut(&client).filter(|one| !one.searches.runs) else { return Ok(()) };
    let Some(search) = one.searches.next.take() else { return Ok(()) };
    match list(&mut self.folders, &mut self.jobs, &search).or_else(|| search.seek.opens().then(Default::default)) {
      Some(known) => {
        one.searches.runs = true;
        let early = matches!(self.folders.get(&search.folder), Some(Folder::Reads(_))).then(|| search.clone());
        let over = mem::replace(&mut one.searches.early, early);
        self.seeks(client, search, Some(known));
        // It was answered from the list of before, and nobody seeks it again. So the client asks anew when he comes back to that word.
        return over.map_or(Ok(()), |over| self.put(client, &json!({"seen": over.key}).to_string()));
      }
      None => one.searches.next = Some(search),
    }
    Ok(())
  }

  /// Seek a name in a list, beside which stands why it is an old one. A call of an agent has none, and reads it.
  fn seeks(&mut self, client: u64, Search { key, folder, seek, .. }: Search, known: Option<(Arc<Listed>, String)>) {
    let places = Arc::clone(&self.home.places);
    let found = async move {
      let (listed, why) = if let Some(known) = known { known } else { (Arc::new(Listed::read(folder.clone(), true).await?), String::new()) };
      let found = apart(move || Ok(paths::find(&seek, &folder, &places.home, &listed))).await;
      found.map(|found| if found.fault.is_empty() { Found { fault: why, ..found } } else { found })
    };
    self.jobs.push(rare(found, move |host, got| host.sought(client, &key, got)));
  }

  /// A folder was read, so each search that waited for it begins, and what was sought in the list of before is sought again.
  fn listed(&mut self, folder: PathBuf, whole: bool, (at, got): (f64, Outcome<Listed>)) -> Result<()> {
    let was = if let Some(Folder::Reads(was)) = self.folders.remove(&folder) { was } else { None };
    let stands = |listed, why| Folder::Stands { listed, at, why };
    let one = match got {
      Ok(listed) if whole => stands(Arc::new(listed), String::new()),
      Ok(listed) => {
        self.jobs.push(reads(folder.clone(), true, 0.0));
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
      self.seek(client)?;
    }
    Ok(())
  }

  /// A search ended, and the newest word that came meanwhile is next.
  fn sought(&mut self, client: u64, key: &str, got: Outcome<Found>) -> Result<()> {
    if let Some(one) = self.clients.get_mut(&client) {
      one.searches.runs = false;
    }
    let found = got.unwrap_or_else(|fault| Found { fault, ..Found::default() });
    self.put(client, &json!({"seen": key, "fault": found.fault, "many": found.many, "paths": found.paths}).to_string())?;
    self.seek(client)
  }
}
