//! people: who may do what in a session, and who is there. One file beside the agents holds both, so no sandbox is asked and no model wakes: a
//! right counts from the moment at which it stands there, also while an agent computes or cannot go on.
use crate::{Fault, Result};
use furb_config::near;
use furb_log::kind;
use furb_machine::files::{Outcome, replace, there};
use furb_protocol::{May, person};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{collections::{BTreeMap, VecDeque}, fs::{self, File}, io, mem, path::{Path, PathBuf}, process::Command, time::{Duration, UNIX_EPOCH}};

/// How long a person whose last window closed still counts as here, in seconds: a link that comes back at once is no news.
const GRACE: f64 = 10.0;
/// So many keys of changes are kept, so one that comes twice counts once.
const KEYS: usize = 100;
/// How often the time of the file is set while somebody is here, in seconds. So a start after a kill knows until when he was.
const MARK: f64 = 3.0;

/// What an event of a person takes.
pub(crate) fn needs(said: &str) -> May {
  match kind(said) {
    "message" | "answered" | "stop" => May::Speak,
    "ask" => serde_json::from_str::<Vec<Value>>(said).map_or(May::Command, |words| {
      May::asking(words.get(2).and_then(Value::as_str).unwrap_or_default(), words.get(4).and_then(Value::as_array).is_some_and(|first_programs| !first_programs.is_empty()))
    }),
    _ => May::Command,
  }
}

/// The name of the account that this process runs as. The system gives it, and no variable that a client can set.
#[expect(clippy::disallowed_methods, reason = "it ends at once, and it runs once before the session begins")]
pub(crate) fn account() -> Result<String> {
  let done = Command::new("id").arg("-un").output().map_err(Fault::at("id"))?;
  let name = String::from_utf8_lossy(&done.stdout).trim().to_owned();
  if name.is_empty() { Err(Fault("this account has no name: id -un gives none".to_owned())) } else { Ok(format!("@{name}")) }
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
struct Person {
  may: May,
  /// Who gave him that right.
  by: String,
  /// Each agent that he ever chose, by the name of its birth, the last one first: to that one he speaks when he names nobody.
  chose: Vec<String>,
  here: bool,
  /// Since when he is gone, if he ever came.
  gone: Option<f64>,
  /// When a window of his was last open.
  #[serde(skip)]
  seen: f64,
  /// So many windows of his are open, or were when he was last here.
  #[serde(skip)]
  windows: usize,
}

/// What the file holds.
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
struct Book {
  people: BTreeMap<String, Person>,
  keys: VecDeque<String>,
}

#[derive(Debug)]
pub(crate) struct People {
  path: PathBuf,
  owner: String,
  /// The home of the owner, so a window anywhere can write `~` for it.
  home: String,
  book: Book,
  /// When this daemon began, since each window needs a moment to find it.
  began: f64,
  /// When the time of the file was last set.
  marked: f64,
  /// It grows with each change, so a client is told each one once.
  pub(crate) changed: u64,
}

impl People {
  /// The people of a session as its file names them.
  pub(crate) fn new(path: PathBuf, owner: String, home: &Path, now: f64) -> Result<Self> {
    let mut book: Book = match there(fs::read(&path)).map_err(Fault::at(&path))? {
      Some(text) => serde_json::from_slice(&text).map_err(|why| Fault(format!("{}: {why}. It says who may do what here, so furb does not go on without it. Mend it, or move it away to begin with nobody but you", path.display())))?,
      None => Book::default(),
    };
    let marked = fs::metadata(&path).and_then(|file| file.modified()).ok().and_then(|at| at.duration_since(UNIX_EPOCH).ok()).map_or(0.0, |at| at.as_secs_f64());
    for one in book.people.values_mut() {
      one.seen = marked;
    }
    book.people.entry(owner.clone()).or_default().may = May::Command;
    Ok(Self { path, owner, home: home.display().to_string(), book, began: now, marked, changed: 1 })
  }

  fn keep(&self, book: &Book) -> io::Result<()> {
    replace(&self.path, &serde_json::to_vec(book)?)
  }

  pub(crate) fn owner(&self) -> &str {
    &self.owner
  }

  /// The right of who speaks. The owner of the machine holds every one, since the files of the session are his, and so do his agents.
  pub(crate) fn may(&self, who: &str) -> May {
    if who == self.owner || !who.starts_with('@') { May::Command } else { self.book.people.get(who).map_or(May::Nothing, |one| one.may) }
  }

  /// Change what somebody may do, and give his right from before beside the one of now. The file holds it before it counts, and a key that it
  /// knows changes nothing.
  pub(crate) fn allow(&mut self, by: &str, (who, may): (&str, &str), key: String) -> Outcome<(String, [May; 2])> {
    let (who, may) = self.gives(by, who, may)?;
    let was = self.may(&who);
    if self.book.keys.contains(&key) {
      return Ok((who, [was, was]));
    }
    let mut book = self.book.clone();
    if may == May::Nothing {
      book.people.remove(&who);
    } else {
      let one = book.people.entry(who.clone()).or_default();
      (one.may, one.by) = (may, by.to_owned());
    }
    self.turn(book, key)?;
    Ok((who, [was, may]))
  }

  /// Take a changed book, with the key of the change. The file holds both before they count.
  fn turn(&mut self, mut book: Book, key: String) -> Outcome<()> {
    book.keys.push_back(key);
    if book.keys.len() > KEYS {
      book.keys.pop_front();
    }
    self.keep(&book).map_err(|why| format!("{}: {why}", self.path.display()))?;
    self.book = book;
    self.changed += 1;
    Ok(())
  }

  /// The agents that `who` chose, the last one first.
  pub(crate) fn chose(&self, who: &str) -> &[String] {
    self.book.people.get(who).map_or(&[], |one| &one.chose)
  }

  /// Keep to whom somebody speaks when he names nobody. A key that it knows changes nothing, so a line that comes late again takes back no later choice.
  pub(crate) fn choose(&mut self, who: &str, agent: &str, key: String) -> Outcome<()> {
    if self.book.keys.contains(&key) {
      return Ok(());
    }
    let mut book = self.book.clone();
    let Some(one) = book.people.get_mut(who) else { return Err(format!("a person who takes part here chooses to whom he speaks, and {who} is none")) };
    one.chose.retain(|other| other != agent);
    one.chose.insert(0, agent.to_owned());
    self.turn(book, key)
  }

  /// Who gets which right, when `by` may give it. An agent does what each speaker asks of it, so it takes rights and gives none: a speaker
  /// would get more than he has by asking for it.
  fn gives(&self, by: &str, who: &str, may: &str) -> Outcome<(String, May)> {
    let (who, may) = (person(who)?, May::of(may)?);
    if who == self.owner {
      Err(format!("{who} owns this machine and all that stands on it, so nobody gives or takes his rights"))
    } else if self.may(by) < May::Command {
      Err(format!("{by} may not change who takes part here"))
    } else if !by.starts_with('@') && may > self.may(&who) {
      Err(format!("only a person gives a right: he types /allow {} {} himself", who.trim_start_matches('@'), may.word()))
    } else {
      Ok((who, may))
    }
  }

  /// Whether somebody of this name takes part, or who may have been meant.
  pub(crate) fn known(&self, who: &str) -> Outcome<()> {
    if ["@people", "@everyone"].contains(&who) || self.may(who) > May::Nothing {
      return Ok(());
    }
    let here: Vec<&str> = self.book.people.keys().map(String::as_str).collect();
    Err(format!("nobody here has the name {who}{}. Here are {}", near(who, here.iter().copied()), here.join(", ")))
  }

  /// Keep who came and who is gone, when `open` says of a name how many windows of his are open.
  pub(crate) fn look(&mut self, open: impl Fn(&str) -> usize, now: f64) -> Result<()> {
    let (mut changed, mut any) = (false, false);
    for (name, one) in &mut self.book.people {
      let windows = open(name);
      let is = windows > 0;
      if is {
        (one.seen, any) = (now, true);
      } else if now < one.seen.max(self.began) + GRACE {
        continue;
      }
      // The file does not hold the number, so one that changed alone is told and not kept.
      self.changed += u64::from(is && one.here && mem::replace(&mut one.windows, windows) != windows);
      one.windows = windows;
      if one.here != is {
        (one.here, one.gone, changed) = (is, (!is).then_some(one.seen), true);
      }
    }
    if changed || any && now >= self.marked + MARK {
      self.marked = now;
      let at = UNIX_EPOCH + Duration::from_secs_f64(now);
      if changed || File::open(&self.path).and_then(|file| file.set_modified(at)).is_err() {
        self.changed += u64::from(changed);
        self.keep(&self.book).map_err(Fault::at(&self.path))?;
      }
    }
    Ok(())
  }

  /// When somebody next counts as gone.
  pub(crate) fn due(&self) -> f64 {
    self.book.people.values().filter(|one| one.here).map(|one| one.seen.max(self.began) + GRACE).fold(f64::INFINITY, f64::min)
  }

  /// Each person who takes part.
  pub(crate) fn all(&self) -> Value {
    self.book.people.iter().map(|(name, one)| json!({"name": name, "may": one.may, "owner": *name == self.owner, "here": one.here, "windows": one.windows, "gone": one.gone, "agent": one.chose.first()})).collect()
  }

  /// What a client is told: who he is, what he may do, who takes part, and where home is on this machine.
  pub(crate) fn told(&self, who: &str) -> Value {
    json!({"you": who, "may": self.may(who), "people": self.all(), "home": self.home})
  }
}

#[cfg(test)]
mod tests {
  use super::*;
  use std::{env, process};

  fn people(name: &str) -> People {
    let path = env::temp_dir().join(format!("furb-people-{}-{name}.json", process::id()));
    let _gone = fs::remove_file(&path);
    People::new(path, "@ada".to_owned(), Path::new("/Users/ada"), 100.0).unwrap()
  }

  #[test]
  fn a_right_stands_in_the_file_before_it_counts_and_a_key_counts_once() {
    let mut all = people("right");
    assert_eq!(all.allow("@ada", ("bob", "command"), "@ada k1".to_owned()), Ok(("@bob".to_owned(), [May::Nothing, May::Command])));
    assert_eq!(all.allow("@ada", ("bob", "read"), "@ada k2".to_owned()), Ok(("@bob".to_owned(), [May::Command, May::Read])));
    assert_eq!(all.allow("@ada", ("bob", "command"), "@ada k1".to_owned()), Ok(("@bob".to_owned(), [May::Read; 2])));
    let mut again = People::new(all.path.clone(), "@ada".to_owned(), Path::new("/Users/ada"), 200.0).unwrap();
    assert_eq!(["@ada", "@bob", "@eve", "main"].map(|who| again.may(who)), [May::Command, May::Read, May::Nothing, May::Command]);
    assert!(again.allow("@bob", ("eve", "read"), "@bob k1".to_owned()).is_err() && again.allow("@ada", ("ada", "read"), "@ada k3".to_owned()).is_err());
    again.allow("@ada", ("bob", "nothing"), "@ada k4".to_owned()).unwrap();
    assert!(again.known("@bob").is_err() && again.known("@people").is_ok());
    fs::remove_file(&all.path).unwrap();
  }

  #[test]
  fn who_comes_back_within_the_grace_was_never_gone_and_a_start_after_a_kill_knows_who_left() {
    let mut all = people("here");
    let gone = |all: &People| all.book.people["@ada"].gone;
    for (here, now) in [(true, 105.0), (false, 109.0), (true, 109.5), (false, 119.0)] {
      all.look(|_| usize::from(here), now).unwrap();
      assert_eq!((gone(&all), all.changed), (None, 2));
    }
    assert_eq!(all.due(), 119.5);
    let mut late = People::new(all.path.clone(), "@ada".to_owned(), Path::new("/Users/ada"), 300.0).unwrap();
    late.look(|_| 0, 310.0).unwrap();
    all.look(|_| 0, 119.5).unwrap();
    assert_eq!([gone(&all), gone(&late)], [Some(109.5); 2]);
    fs::remove_file(&all.path).unwrap();
  }

  #[test]
  fn an_agent_takes_rights_and_gives_none() {
    let mut all = people("agent");
    all.allow("@ada", ("bob", "speak"), "1".to_owned()).unwrap();
    assert!(all.allow("main", ("bob", "command"), "2".to_owned()).unwrap_err().contains("only a person gives a right"));
    assert_eq!(all.allow("main", ("bob", "read"), "3".to_owned()), Ok(("@bob".to_owned(), [May::Speak, May::Read])));
    fs::remove_file(&all.path).unwrap();
  }

  #[test]
  fn an_ask_that_runs_code_takes_the_right_of_a_command() {
    let asks = |answer_type: &str, first_programs: Value| needs(&json!(["ask", null, answer_type, "text", first_programs, "@bob"]).to_string());
    assert_eq!(asks("list[str]", json!([])), May::Speak);
    assert_eq!([asks("str", json!(["close(1)"])), asks("print(1)", json!([])), needs(r#"["ask""#)], [May::Command; 3]);
  }
}
