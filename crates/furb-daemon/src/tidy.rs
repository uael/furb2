//! What agents leave on the disk has a bound, and goes by itself.

use crate::{site::{Info, Site}, stand::Stand};
use furb_log::row_of;
use furb_machine::{Fault, Result, files::{replace, there}, job};
use std::{collections::BTreeMap, fs, path::{Path, PathBuf}, sync::PoisonError, time::{Duration, SystemTime}};

/// So many ended calls of a session keep their whole output, the newest first.
const CALLS: usize = 64;
/// All but the last of them share so many bytes.
const LAST: usize = 4;
const BYTES: u64 = 256 << 20;
const DAY: Duration = Duration::from_hours(24);
/// What nobody used for so long goes, a day after its agent heard of it.
const UNUSED: Duration = Duration::from_hours(7 * 24);

/// All that lies in a folder, and nothing for one that is not there.
fn inside(folder: &Path) -> Vec<PathBuf> { fs::read_dir(folder).into_iter().flatten().filter_map(|one| Some(one.ok()?.path())).collect() }

/// The bytes of a path with all below it, and when somebody used any of it last.
fn weighs(path: &Path) -> (u64, SystemTime) {
  let own = fs::symlink_metadata(path).map_or((0, SystemTime::UNIX_EPOCH), |one| (one.len(), one.modified().into_iter().chain(one.accessed()).max().unwrap_or(SystemTime::UNIX_EPOCH)));
  if !path.is_dir() || path.is_symlink() {
    return own;
  }
  // To look into a folder counts as a use of it, so only what lies in it says when that was.
  inside(path).iter().map(|one| weighs(one)).fold((own.0, SystemTime::UNIX_EPOCH), |(bytes, last), one| (bytes + one.0, last.max(one.1)))
}

fn goes(path: &Path) -> Result<()> { there(if path.is_dir() && !path.is_symlink() { fs::remove_dir_all(path) } else { fs::remove_file(path) }).map(drop).map_err(Fault::at(path)) }

/// Takes away what a session has no use for, and names what goes tomorrow. Of one that is `over` its log alone stays, from which all else can come back.
pub(crate) fn session(site: &Site, info: &Info, stand: &Stand, over: bool) -> Result<Vec<String>> {
  let own = site.folder(&info.id);
  {
    let _alone = site.jobs.lock().unwrap_or_else(PoisonError::into_inner);
    let mut jobs: Vec<(i64, PathBuf)> = inside(&own.join("jobs")).into_iter().filter_map(|path| Some((row_of(path.file_name()?.to_str()?)?, path))).collect();
    jobs.retain(|(row, _)| *row <= stand.row && !stand.open.contains_key(row));
    jobs.sort_by(|one, other| other.cmp(one));
    let mut bytes = 0;
    for (n, (_, job)) in jobs.iter().enumerate() {
      bytes += weighs(job).0;
      if over || n >= CALLS || n >= LAST && bytes > BYTES {
        job::clear(job).map_err(Fault::at(job))?;
      }
    }
  }
  if over { ["tmp", "heap", "going"].iter().try_for_each(|name| goes(&own.join(name))).map(|()| Vec::new()) } else { unused(&own, SystemTime::now()) }
}

/// Takes away what nobody used in the folder for what is temporary, once its agent knew it for a day, and gives the names that he has to hear now.
fn unused(own: &Path, now: SystemTime) -> Result<Vec<String>> {
  let list = own.join("going");
  let told: BTreeMap<String, SystemTime> = fs::read(&list).ok().and_then(|text| serde_json::from_slice(&text).ok()).unwrap_or_default();
  let (mut going, mut new) = (BTreeMap::new(), Vec::new());
  let since = |at: SystemTime| now.duration_since(at).unwrap_or_default();
  for path in inside(&own.join("tmp")).into_iter().filter(|path| since(weighs(path).1) > UNUSED) {
    let name = path.file_name().map_or_default(|name| name.to_string_lossy().into_owned());
    match told.get(&name) {
      Some(at) if since(*at) >= DAY => goes(&path)?,
      Some(at) => drop(going.insert(name, *at)),
      None => {
        new.push(name.clone());
        going.insert(name, now);
      }
    }
  }
  if going != told {
    replace(&list, &serde_json::to_vec(&going)?).map_err(Fault::at(&list))?;
  }
  Ok(new)
}

/// Takes away what can be made again and nobody used for two weeks.
pub(crate) fn cache(folder: &Path) -> Result<()> { inside(folder).iter().filter(|path| path.is_file() && weighs(path).1.elapsed().is_ok_and(|since| since > 2 * UNUSED)).try_for_each(|path| goes(path)) }

#[cfg(test)]
#[expect(clippy::unwrap_used, reason = "a test ends at the first thing that is not so")]
mod tests {
  use super::{DAY, UNUSED, unused};
  use std::{env, fs, process, time::SystemTime};

  #[test]
  fn what_nobody_used_goes_a_day_after_its_agent_heard_so() {
    let own = env::temp_dir().join(format!("furb-tidy-{}", process::id()));
    fs::create_dir_all(own.join("tmp/old")).unwrap();
    fs::write(own.join("tmp/old/a"), "a").unwrap();
    let now = SystemTime::now();
    assert_eq!(unused(&own, now).unwrap(), [""; 0], "somebody used it");
    let later = now + UNUSED + DAY;
    fs::write(own.join("tmp/new"), "b").unwrap();
    fs::File::options().write(true).open(own.join("tmp/new")).unwrap().set_modified(later).unwrap();
    assert_eq!(unused(&own, later).unwrap(), ["old"]);
    assert_eq!(unused(&own, later + DAY / 2).unwrap(), [""; 0], "he heard it once");
    assert!(own.join("tmp/old/a").exists());
    assert_eq!(unused(&own, later + DAY).unwrap(), [""; 0]);
    assert!(!own.join("tmp/old").exists() && own.join("tmp/new").exists());
    fs::remove_dir_all(own).unwrap();
  }
}
