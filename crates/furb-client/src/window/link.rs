//! link: how a window stands in touch with the daemon. One thread joins it, reads each line, and joins again once it is gone. Another one writes. So neither a
//! daemon that hangs nor a full socket ever holds a key.
use super::Events;
use crate::Result;
use furb_protocol::{Mouth, Place, join};
use serde_json::value::RawValue;
use std::{io::{Read as _, Write as _}, os::unix::net::UnixStream, sync::mpsc::{Receiver, SyncSender, channel, sync_channel}, thread, time::{Duration, Instant}};

/// The milliseconds before it joins again, by how many links ended since one stood for [`LONG`]. The first come soon, since a kill is over at once.
const AGAIN: [u64; 6] = [0, 50, 100, 250, 1000, 5000];
const LONG: Duration = Duration::from_secs(10);
/// So many lines wait at most, for the widgets as for the daemon.
const MOST: usize = 1000;
/// So many bytes of the daemon go into one step, so that a key never waits for all that it has to say.
const STEP: usize = 1 << 20;

/// Lines go in at the first. The second one ends once all of them are written.
type Way = (SyncSender<String>, Receiver<()>);

enum Heard {
  Linked(Way),
  Told(String),
  Lost(String),
}

pub(super) struct Link {
  hears: Receiver<Heard>,
  way: Option<Way>,
  /// Has something to read once there is something to hear.
  pub(super) wakes: UnixStream,
  /// The last step did not take all that came.
  pub(super) more: bool,
}

impl Link {
  pub(super) fn start(place: &Place) -> Result<Self> {
    let ((wakes, wake), (says, hears)) = (UnixStream::pair()?, sync_channel(MOST));
    wakes.set_nonblocking(true)?;
    wake.set_nonblocking(true)?;
    let place = place.clone();
    thread::Builder::new().name("link".to_owned()).spawn(move || holds(&place, |heard| {
      let goes_on = says.send(heard).is_ok();
      // One that is full wakes the window already.
      let _full = (&wake).write(&[1]);
      goes_on
    }))?;
    Ok(Self { hears, way: None, wakes, more: false })
  }

  /// Gives the widgets what the daemon said. Between two links that is nothing: what is left of the one before is of no use to a sandbox that begins anew.
  pub(super) fn hears(&mut self, events: &mut Events) -> Result<()> {
    while (&self.wakes).read(&mut [0; 1024]).is_ok_and(|size| size == 1024) {}
    let mut size = 0;
    while size < STEP && let Ok(heard) = self.hears.try_recv() {
      match heard {
        Heard::Linked(way) => {
          self.way = Some(way);
          events.add(&["linked"])?;
        }
        Heard::Told(line) => if self.way.is_some() && let Ok(line) = serde_json::from_str::<&RawValue>(&line) {
          size += line.get().len();
          events.add(&("told", line))?;
        }
        Heard::Lost(why) => {
          self.way = None;
          events.add(&("lost", why))?;
        }
      }
    }
    self.more = size >= STEP;
    Ok(())
  }

  /// Says a line. With no link it is gone, and so is the link of a daemon that takes none for so long: the widgets say all again that has no answer.
  pub(super) fn give(&mut self, line: &str) {
    if self.way.as_ref().is_some_and(|(gives, _)| gives.try_send(line.to_owned()).is_err()) {
      self.way = None;
    }
  }

  /// Begins another link, which tells everything from the start.
  pub(super) fn anew(&mut self) { self.way = None; }

  /// Waits a moment until all that was said is out.
  pub(super) fn end(&mut self) {
    if let Some((gives, ended)) = self.way.take() {
      drop(gives);
      let _stuck = ended.recv_timeout(Duration::from_secs(1));
    }
  }
}

/// Joins the daemon again and again, until nobody hears it any more.
fn holds(place: &Place, say: impl Fn(Heard) -> bool) {
  let mut missed = 0;
  loop {
    let begun = Instant::now();
    let why = match join(&place.home, &place.program) {
      Err(why) => why.to_string(),
      Ok((mouth, mut ears)) => {
        let ((gives, takes), (ends, ended)) = (sync_channel(MOST), channel::<()>());
        thread::spawn(move || {
          writes(mouth, &takes);
          drop(ends);
        });
        if !say(Heard::Linked((gives, ended))) {
          return;
        }
        loop {
          match ears.line() {
            Ok(Some(line)) => if !say(Heard::Told(line)) { return },
            Ok(None) => break String::new(),
            Err(why) => break why.to_string(),
          }
        }
      }
    };
    if !say(Heard::Lost(why)) {
      return;
    }
    missed = if begun.elapsed() > LONG { 0 } else { missed + 1 };
    thread::sleep(Duration::from_millis(AGAIN.get(missed).copied().unwrap_or(5000)));
  }
}

/// Writes until the window lets go of the link or the daemon is gone. The end of the mouth is the end of the link.
fn writes(mut mouth: Mouth, takes: &Receiver<String>) {
  while let Ok(line) = takes.recv() {
    if mouth.text(&line).is_err() {
      return;
    }
  }
}
