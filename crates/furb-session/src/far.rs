//! far: a line of an agent for one of another session. It goes there through `furb socket`, as that of a window on another machine does.
use compio::{net::UnixStream, process::Command, time::sleep};
use furb_machine::files::Outcome;
use furb_protocol::{BY, STANDS, lines, program, send};
use serde_json::{Value, json};
use std::{io, os::{fd::OwnedFd, unix::net}, process::Stdio, time::Duration};

/// A session that ends at each start is asked no more often.
const AGAIN: Duration = Duration::from_secs(1);

/// What a line does there, which says what its last word is.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Way {
  /// The receipt ends it.
  Says,
  /// The answer ends it.
  Asks,
  /// It is a question that its agent gave up. It is said again, since that names it there, and then stopped.
  TakesBack,
}

/// Say a line in that session, and give the last one that comes of it. A link that is cut, as by a newer furb there, is made again: the key of
/// the line lets that session know it, so it counts once.
pub(crate) async fn says(session: &str, line: &Value, way: Way) -> Value {
  loop {
    match link(session, line, way).await {
      Ok(Some(last)) => return last,
      Ok(None) => sleep(AGAIN).await,
      Err(why) => return json!({"why": format!("furb socket: {why}")}),
    }
  }
}

/// One link, with nothing when it was cut before the last line came.
async fn link(session: &str, line: &Value, way: Way) -> Outcome<Option<Value>> {
  let failed = |why: io::Error| why.to_string();
  let (own, theirs) = net::UnixStream::pair().map_err(failed)?;
  let own = UnixStream::from_std(own).map_err(failed)?;
  let mut command = Command::new(program().map_err(|why| why.to_string())?);
  let Ok(_) = command.arg("socket").env_remove(STANDS).env_remove(BY).stderr(Stdio::null());
  let Ok(_) = command.stdin(OwnedFd::from(theirs.try_clone().map_err(failed)?));
  let Ok(_) = command.stdout(OwnedFd::from(theirs));
  let child = command.spawn().map_err(failed)?;
  // It holds the other end too, and a link that ends is seen only once nobody else does.
  drop(command);
  let last = until(&own, session, line, way).await;
  drop(own);
  child.wait().await.map_err(failed)?;
  Ok(last)
}

async fn until(own: &UnixStream, session: &str, line: &Value, way: Way) -> Option<Value> {
  let word = |name: &str| line.get(name).and_then(Value::as_str).unwrap_or_default();
  send(own, format!("{}\n{line}\n", json!({"session": session})).into_bytes(), false).await;
  let mut rest = Vec::new();
  while let Some((end, mut text)) = lines(own, rest).await {
    rest = text.split_off(end);
    for told in text.split(|byte| *byte == b'\n').filter_map(|line| serde_json::from_slice::<Value>(line).ok()) {
      if told.get("kept").is_none() || way == Way::Says {
        // The first line only says that the link stands.
        if told.get("opened").is_none() {
          return Some(told);
        }
      } else if way == Way::TakesBack && told.get("kept").and_then(Value::as_str) == Some(word("key")) {
        let stop = json!({"key": format!("{} stop", word("key")), "to": told.get("agent"), "stop": format!("ask{}", told.get("row").unwrap_or(&Value::Null))});
        send(own, format!("{stop}\n").into_bytes(), false).await;
      }
    }
  }
  None
}
