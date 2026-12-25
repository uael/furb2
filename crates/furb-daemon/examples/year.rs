//! `year <folder>` plays one session: each line of stdin is `[now, event]`, and each line of stdout says what came of it.
#![expect(clippy::print_stdout, reason = "it answers who plays")]

use furb_daemon::Solo;
use furb_machine::{Fault, Result};
use furb_protocol::Place;
use std::{env, io::stdin, path::PathBuf};

fn main() -> Result<()> {
  let folder = PathBuf::from(env::args().nth(1).ok_or_else(|| Fault("name the folder that is its home".to_owned()))?);
  let mut place = Place::found()?;
  place.home.0.clone_from(&folder);
  let mut solo = Solo::new(place, "0123456789abcdef", "scripted/echo", folder)?;
  for line in stdin().lines() {
    let (now, event) = serde_json::from_str(&line?)?;
    println!("{}", solo.hears(now, event));
  }
  Ok(())
}
