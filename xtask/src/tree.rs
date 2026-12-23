//! tree: the files of this working copy as they stand now, committed or not, and one number for any part of them.
use crate::{Repo, Result, said};
use std::{fs, hash::{DefaultHasher, Hash as _, Hasher as _}, process::Command};

/// Each file that git does not ignore, with the digest of its content.
pub(crate) struct Tree(Vec<(String, String)>);

impl Tree {
  /// Reads the tree through an index of its own, named for who asks, so what a person staged stays as it is.
  pub(crate) fn read(repo: &Repo, who: &str) -> Result<Self> {
    let git = |words: &[&str]| {
      let mut command = Command::new("git");
      command.args(words).current_dir(&repo.root);
      command
    };
    let folder = repo.root.join("target/xtask");
    let own = folder.join(format!("{who}.index"));
    let index = said(&mut git(&["rev-parse", "--path-format=absolute", "--git-path", "index"]))?;
    fs::create_dir_all(&folder).and_then(|()| fs::copy(index.trim(), &own)).map_err(|why| format!("{}: {why}", own.display()))?;
    said(git(&["add", "-A"]).env("GIT_INDEX_FILE", &own))?;
    let rows = said(git(&["ls-files", "-s", "-z"]).env("GIT_INDEX_FILE", &own))?;
    fs::remove_file(&own).map_err(|why| format!("{}: {why}", own.display()))?;
    Ok(Self(rows.split_terminator('\0').filter_map(|row| row.split_once('\t')).map(|(digest, path)| (path.to_owned(), digest.to_owned())).collect()))
  }

  pub(crate) fn paths(&self) -> impl Iterator<Item = &str> {
    self.0.iter().map(|(path, _)| path.as_str())
  }

  /// Whether a file or a folder of this name stands there.
  pub(crate) fn has(&self, place: &str) -> bool {
    self.paths().any(|path| within(path, place))
  }

  /// One number for all that stands at these places. It changes with each byte, name and mode there.
  pub(crate) fn number(&self, places: &[String]) -> u64 {
    let mut hash = DefaultHasher::new();
    self.0.iter().filter(|(path, _)| places.iter().any(|place| within(path, place))).for_each(|row| row.hash(&mut hash));
    hash.finish()
  }
}

/// Whether a path is this place or stands under it. The empty place holds all.
fn within(path: &str, place: &str) -> bool {
  place.is_empty() || path.strip_prefix(place).is_some_and(|rest| rest.is_empty() || rest.starts_with('/'))
}
