//! client: what a session keeps of one who speaks to it. What is told once is told again only when it changed.
use crate::{host::Searches, people::People};
use compio::{net::UnixStream, time::sleep};
use furb_protocol::{Caller, KEPT, May, Stage, person};
use futures_util::{FutureExt as _, select_biased};
use rustix::net::{Shutdown, shutdown};
use serde::{Serialize, Serializer};
use std::{collections::BTreeMap, mem, pin::pin, rc::Rc, time::Duration};

/// With more than so many bytes that a client has not read, or so many looks that run, nothing more is looked up for it.
const UNREAD: usize = 1 << 20;
/// A client that has not read so much is gone, whatever it still says.
const LOST: usize = 1 << 27;
const LOOKS: usize = 8;
const SILENT: Duration = Duration::from_secs(35);

/// The client as which each call of an agent speaks. A line for it finds the call by the key that it names.
pub(crate) const CALL: u64 = 0;

pub(crate) type Stands = (Vec<(String, String)>, Vec<(String, usize)>);

/// One end of a connection.
pub(crate) struct Client {
  pub(crate) stream: Rc<UnixStream>,
  pub(crate) sending: bool,
  pub(crate) said: Vec<u8>,
  /// The last line of each question that it asked, with the agent that answers and the row of its log that must go out before it.
  pub(crate) ends: Vec<(Rc<str>, i64, String)>,
  pub(crate) caller: Caller,
  /// Who cannot go on and why, and how far each one is that plays its past, as it was told last.
  pub(crate) stands: Stands,
  /// Which agent hears what names none, as it was told last.
  pub(crate) first: String,
  /// The agent that a window looks at, by its id: it hears the commands of that one alone.
  pub(crate) sees: String,
  /// How much it was told of each agent that no row holds: each `News` of that agent with a higher number is new to it.
  pub(crate) heard: BTreeMap<String, u64>,
  /// At which change of the settings it was last told of them.
  pub(crate) config: u64,
  /// How far it read along with each call that runs.
  pub(crate) flows: BTreeMap<(String, String), u64>,
  /// The number of the last change of what the owner keeps that it was told, or nothing before the first time.
  pub(crate) keeps: Option<u64>,
  /// How far it was told who takes part.
  people: u64,
  /// How many looks of it run.
  pub(crate) looks: usize,
  pub(crate) searches: Searches,
  /// Each line that asks to see something and waits until it has read what it was told.
  pub(crate) held: String,
}

/// What was last said of something, with a number that grows at each change of anything of that agent.
pub(crate) struct News<T> {
  pub(crate) n: u64,
  pub(crate) now: T,
}

impl<T: PartialEq> News<T> {
  pub(crate) const fn new(now: T) -> Self {
    Self { n: 1, now }
  }

  /// Keep what is said now, with a new number when it is new.
  pub(crate) fn note(&mut self, now: T, news: &mut u64) {
    if self.now != now {
      *news += 1;
      *self = Self { n: *news, now };
    }
  }
}

/// A table of one name.
pub(crate) struct One<'a, T>(pub(crate) &'a str, pub(crate) T);

impl<T: Serialize> Serialize for One<'_, T> {
  fn serialize<S: Serializer>(&self, to: S) -> Result<S::Ok, S::Error> {
    to.collect_map([(self.0, &self.1)])
  }
}

/// The JSON of something, in one text of its own. Nothing that is given here can fail, since each has texts as keys.
pub(crate) fn text(value: &impl Serialize) -> String {
  serde_json::to_string(value).unwrap_or_default()
}

/// The line that says why something changed nothing.
pub(crate) fn refused(key: &str, why: &str) -> String {
  text(&BTreeMap::from([("refused", key), ("why", why)]))
}

/// What a client writes, or nothing once he left or was silent for so long. Then what still goes to him ends too.
pub(crate) async fn receive(stream: &UnixStream, rest: Vec<u8>, most: Option<Duration>) -> Option<(usize, Vec<u8>)> {
  let lines = furb_protocol::lines(stream, rest);
  let Some(most) = most else { return lines.await };
  select_biased! {
    lines = pin!(lines.fuse()) => return lines,
    () = pin!(sleep(most).fuse()) => {}
  }
  // Both ways, since Linux wakes who waits to write only then. It fails only when he left just now, and that ends it all the same.
  let _left = shutdown(stream, Shutdown::Both);
  None
}

impl Client {
  pub(crate) fn new(stream: Rc<UnixStream>, caller: Caller) -> Self {
    Self { stream, sending: false, said: Vec::new(), ends: Vec::new(), caller, stands: (Vec::new(), Vec::new()), first: String::new(), sees: String::new(), heard: BTreeMap::new(), config: 0, flows: BTreeMap::new(), keeps: None, people: 0, looks: 0, searches: Searches::default(), held: String::new() }
  }

  /// How long it may say nothing. The machine of a window that is silent for longer is gone, and so is who does not read that it ends.
  pub(crate) fn patience(&self) -> Option<Duration> {
    matches!(self.caller.stage, Stage::Window | Stage::Ends).then_some(SILENT)
  }

  /// Whether it must read what it was told before it is shown more. What it says is heard all the same: a person who writes waits for no picture.
  pub(crate) fn full(&self) -> bool {
    self.said.len() > UNREAD || self.looks >= LOOKS
  }

  pub(crate) fn lost(&self) -> bool {
    self.said.len() + self.held.len() > LOST
  }

  /// Write a value as a line.
  pub(crate) fn put(&mut self, value: &impl Serialize) {
    // Memory takes each write, and each value has texts as keys.
    let _whole = serde_json::to_writer(&mut self.said, value);
    self.said.push(b'\n');
  }

  /// Tell who takes part, when that changed since it was last told.
  pub(crate) fn news(&mut self, people: &People) {
    if self.caller.from.is_some() && mem::replace(&mut self.people, people.changed) != people.changed {
      self.put(&people.told(&self.caller.who));
    }
  }

  /// Tell it why it is heard no more, and end the connection.
  pub(crate) fn end(&mut self, why: &str) {
    self.said.extend_from_slice(refused("", why).as_bytes());
    self.said.push(b'\n');
    (self.caller.from, self.caller.stage) = (None, Stage::Ends);
  }

  /// Take the name that a login gives, or end the connection.
  pub(crate) fn login(&mut self, name: &str, people: &People) {
    match person(name) {
      Ok(who) if who != people.owner() && people.may(&who) > May::Nothing => {
        self.put(&people.told(&who));
        self.caller.who = who;
      }
      got => self.end(&got.err().unwrap_or_else(|| format!("nobody invited {name} to this session"))),
    }
  }

  /// What was sent leaves its room to what is said next.
  pub(crate) fn sent(&mut self, mut bytes: Vec<u8>) {
    self.sending = false;
    if self.said.is_empty() {
      bytes.clear();
      bytes.shrink_to(KEPT);
      self.said = bytes;
    }
  }
}

#[cfg(test)]
mod tests {
  use super::*;
  use compio::{io::AsyncWriteExt as _, runtime::Runtime};
  use futures_util::join;
  use std::os::unix::net;

  /// A window that read nothing more and said nothing more kept its connection, and all that waited for it there, for as long as the daemon lived.
  #[test]
  fn what_waits_for_a_window_ends_once_it_says_nothing_for_too_long() {
    Runtime::new().unwrap().block_on(async {
      let [own, mut window] = <[_; 2]>::from(net::UnixStream::pair().unwrap()).map(|one| UnixStream::from_std(one).unwrap());
      window.write_all("{}\n").await.0.unwrap();
      assert_eq!(receive(&own, Vec::new(), Some(Duration::from_secs(60))).await, Some((3, b"{}\n".to_vec())));
      let (heard, (well, _)) = join!(receive(&own, Vec::new(), Some(Duration::from_millis(1))), furb_protocol::send(&own, vec![b'x'; 1 << 24], false));
      assert_eq!((heard, well), (None, false));
    });
  }
}
