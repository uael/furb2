//! slot: where one window keeps what its widgets keep. Each open window holds one alone by a lock, so two windows of one person have two drafts.
//! One that was opened on an agent has a slot of that agent, so neither takes the draft or the view of the other.
use super::{PAUSE, now};
use crate::{Fault, Result};
use furb_machine::{files::{self, Kind}, held};
use rustix::process::{Pid, getpid, test_kill_process};
use serde_json::{Value, json};
use std::{fs, io::{self, BufReader, Read as _}, os::unix::fs::FileExt as _, path::{Path, PathBuf}, thread::{self, JoinHandle}};

const STATE: Kind = Kind { name: "window", version: 1 };
/// How long after a disk refused a text it is tried again.
const AGAIN: f64 = 1.0;

/// What must outlive one window, in one file. The lock stands beside it, since a file that is replaced can hold none.
pub(super) struct Slot {
  name: String,
  /// Where it stands as [`Kept`], in JSON.
  pub(super) path: PathBuf,
  lock: fs::File,
  /// This process left it as the build before.
  pub(super) mine: bool,
  /// When it goes to the disk, with no end once it is on its way. A disk that refuses it ends nothing: it stays due until the disk takes it.
  pub(super) due: f64,
  writes: Option<JoinHandle<io::Result<()>>>,
  /// Why the disk refused it last.
  pub(super) refused: Option<String>,
}

/// What the widgets keep, each line that went out in the name of the person and may go again, and the page in its parts and as it was drawn, both in JSON.
/// No sandbox sees the lines.
type Kept = (Value, Vec<Value>, Left);

/// The page that a window leaves: its parts and the page as the widgets gave it, both in JSON, and how many empty rows stood under the end of the feed.
pub(super) type Left = (String, String, usize);

impl Slot {
  /// Take a slot that no other window holds. One whose window becomes a newer build at this moment is still its own.
  fn take(folder: &Path, name: &str) -> Result<Option<Self>> {
    let (path, mut left) = (folder.join(format!("window.{name}.lock")), String::new());
    let Some(mut lock) = held(&path).map_err(Fault::at(&path))? else { return Ok(None) };
    lock.read_to_string(&mut left).map_err(Fault::at(&path))?;
    let left = left.parse().ok().and_then(Pid::from_raw);
    let mine = left == Some(getpid());
    let comes = !mine && left.is_some_and(|pid| test_kill_process(pid).is_ok());
    Ok((!comes).then(|| Self { name: name.to_owned(), path: path.with_extension("json"), lock, mine, due: f64::INFINITY, writes: None, refused: None }))
  }

  /// The slot of a window that opens, on an agent or on none: the one that it left as the build before, else that of the window which closed last
  /// and was opened so, else a new one beside those that are open. With it comes what the window begins with, and what the widgets of each one kept that is closed now.
  pub(super) fn open(folder: &Path, agent: &str) -> Result<(Self, Kept, Vec<Value>)> {
    if agent.contains('/') {
      return Err(Fault(format!("no agent has the name {agent}")));
    }
    // Windows open one after the other, so none meets a slot that another one only looks at.
    let door = folder.join("window.lock");
    let _door = fs::OpenOptions::new().write(true).create(true).truncate(false).open(&door).and_then(|file| file.lock().map(|()| file)).map_err(Fault::at(&door))?;
    let mut names: Vec<_> = fs::read_dir(folder).map_err(Fault::at(folder))?.flatten().filter_map(|one| {
      let name = one.file_name().to_str()?.strip_prefix("window.")?.to_owned();
      let name = name.strip_suffix(".json")?.to_owned();
      Some((of(&name) == agent, one.metadata().and_then(|file| file.modified()).ok(), name))
    }).collect();
    names.sort_unstable_by(|one, two| two.cmp(one));
    let mut free: Vec<Self> = names.iter().filter_map(|(.., name)| Self::take(folder, name).ok().flatten()).collect();
    let own = free.iter().position(|one| one.mine).or_else(|| free.iter().position(|one| of(&one.name) == agent));
    let slot = if let Some(own) = own { free.remove(own) } else {
      let mut why = Fault(format!("no window can keep its draft in {}", folder.display()));
      let new = (1..=names.len() + 64).find_map(|n| Self::take(folder, &if agent.is_empty() { n.to_string() } else { format!("{agent}@{n}") }).map_err(|one| why = one).ok()?);
      new.ok_or(why)?
    };
    let mut all = match names.first() {
      Some((.., name)) if own.is_none() => (kept(&folder.join(format!("window.{name}.json")))?.0, Vec::new(), Left::default()),
      _ => kept(&slot.path)?,
    };
    if own.is_none() && let Some(state) = all.0.as_object_mut() {
      state.retain(|name, _| !matches!(name.as_str(), "draft" | "sent" | "places" | "panels" | "form" | "held"));
    }
    let mut others = Vec::new();
    for other in &free {
      // What cannot be read now stays there for a later window.
      if let Ok(theirs) = kept(&other.path) {
        others.push(slot.sends_for(other, theirs, &mut all)?);
      }
    }
    slot.lock.set_len(0).map_err(Fault::at(folder))?;
    Ok((slot, all, others))
  }

  /// Take over what the window of another slot never sent, and give the rest. A kill between the two writes leaves an event twice, and its key makes
  /// it count once.
  fn sends_for(&self, other: &Self, (mut theirs, lines, page): Kept, (state, own, left): &mut Kept) -> Result<Value> {
    let sent = theirs.as_object_mut().and_then(|theirs| theirs.remove("sent")).filter(|sent| *sent != json!({}));
    let Some(Value::Object(sent)) = sent else { return Ok(theirs) };
    if state.is_null() {
      *state = json!({});
    }
    if let Some(state) = state.as_object_mut() {
      state.entry("sent").or_insert_with(|| json!({})).as_object_mut().into_iter().for_each(|own| own.extend(sent.clone()));
    }
    own.splice(..0, lines);
    for (one, text) in [(self, json!([state, own, left])), (other, json!([theirs, [], page]))] {
      files::keep(&one.path, STATE, "", text.to_string().as_bytes()).map_err(Fault::at(&one.path))?;
    }
    Ok(theirs)
  }

  /// Write it once its time came, beside the window, since a disk that is busy takes as long as some frames. With no end of the time it was tried
  /// before this returns. It says why the disk refuses it, once until the disk takes it again. The state is one whole value of JSON, so it reaches no line.
  #[expect(clippy::disallowed_methods, reason = "the next one, and the end of the window, wait for it")]
  pub(super) fn keep(&mut self, (state, lines, left): (&str, &[Value], &Left), now: f64) -> Option<String> {
    let whole = now.is_infinite();
    let news = self.hears(whole);
    if self.due > now || self.due.is_infinite() {
      return news;
    }
    if self.writes.is_some() {
      self.due = now + PAUSE;
      return news;
    }
    let (path, state, lines, left) = (self.path.clone(), state.to_owned(), Value::from(lines), left.clone());
    self.due = f64::INFINITY;
    self.writes = Some(thread::spawn(move || files::keep(&path, STATE, "", format!("[{state},{lines},{}]", json!(left)).as_bytes())));
    let late = self.hears(whole);
    news.or(late)
  }

  /// Take the end of the write that is on its way.
  fn hears(&mut self, waits: bool) -> Option<String> {
    let done = self.writes.take_if(|one| waits || one.is_finished())?.join();
    let told = self.refused.take().is_some();
    let why = done.unwrap_or_else(|_| Err(io::Error::other("its writer ended"))).err()?;
    self.due = self.due.min(now() + AGAIN);
    self.refused = Some(Fault::at(&self.path)(why).to_string());
    self.refused.clone().filter(|_| !told)
  }

  /// Let go of it for the build that takes the place of this process. Its number stands at the start, wherever the last read of the file ended.
  pub(super) fn leave(&self) -> Result<()> {
    self.lock.write_all_at(getpid().to_string().as_bytes(), 0).map_err(Fault::at(&self.path))
  }

  /// The file beside it for his own editor.
  pub(super) fn edit(&self) -> PathBuf {
    self.path.with_file_name(format!("edit.{}.md", self.name))
  }
}

/// The agent on which the window of a slot was opened.
fn of(name: &str) -> &str {
  name.rsplit_once('@').map_or("", |(agent, _)| agent)
}

/// What a window kept, or nothing when no file stands there. One that gives nothing was torn: it is set aside, and the widgets tell their person of it. One
/// of an older furb holds the state alone. One that the disk does not give is an error, since the next write would take its place.
pub(super) fn kept(path: &Path) -> Result<Kept> {
  let stood = path.exists();
  let read = files::kept(path, STATE).map_err(Fault::at(path))?.map(|kept| -> serde_json::Result<Kept> {
    let all: Value = serde_json::from_reader(BufReader::new(kept.file()))?;
    if all.is_array() { serde_json::from_value(all) } else { Ok((all, Vec::new(), Left::default())) }
  });
  match read {
    Some(Ok(all)) => return Ok(all),
    None if !stood => return Ok(Kept::default()),
    Some(Err(why)) if why.is_io() => return Err(Fault::at(path)(why)),
    Some(Err(_)) => drop(files::aside(path).map_err(Fault::at(path))?),
    None => {}
  }
  Ok((json!({"torn": path}), Vec::new(), Left::default()))
}

#[cfg(test)]
mod tests {
  use super::{super::Ask, *};
  use std::{env, process};

  /// What a widget keeps stands in one file with the lines that may go out in the name of the person.
  #[test]
  fn no_widget_can_write_a_line_that_goes_out_for_the_person() {
    let planted = r#"{}],[{"key":"x","say":"hi"}"#;
    assert!(serde_json::from_str::<Vec<Ask>>(&format!(r#"[["keep",{planted},null]]"#)).is_err(), "it ends its own value and begins another one");
    let folder = env::temp_dir().join(format!("furb-slot-{}", process::id()));
    fs::create_dir_all(&folder).unwrap();
    let said = json!([["keep", planted, null]]).to_string();
    let asked: Vec<Ask> = serde_json::from_str(&said).unwrap();
    let mut slot = Slot::open(&folder, "").unwrap().0;
    slot.due = 0.0;
    let left = ("parts".to_owned(), "tree".to_owned(), 2);
    assert_eq!(slot.keep((asked[0].1.get(), &[json!({"key": "a"})], &left), f64::INFINITY), None);
    assert_eq!(kept(&slot.path).unwrap(), (json!(planted), vec![json!({"key": "a"})], left));
    fs::remove_dir_all(folder).unwrap();
  }
}
