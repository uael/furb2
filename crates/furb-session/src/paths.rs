//! paths: the files and the folders that a person names by a few letters of any part of a path, as the finders of editors do it.
//!
//! All that stands in the folder of an agent is kept as a list, since git takes seconds for 100,000 files and a key waits for none. A folder that
//! he names is read from the disk as he asks.
use crate::work::apart;
use compio::{io::AsyncReadExt as _, process, time::timeout};
use furb_machine::files::Outcome;
use nucleo_matcher::{Config, Matcher, Utf32Str, pattern::{Atom, AtomKind, CaseMatching, Normalization}};
use std::{cmp::Reverse, collections::HashSet, fs, io, ops::Range, path::{Component, Path, PathBuf}, process::Stdio, time::{Duration, SystemTime}};

/// The most paths of an answer, and how many files that changed stand before all else while he typed no letter.
const MOST: usize = 100;
const LATELY: usize = 3;
/// The most names that are read of one folder, and the most that a walk outside a repository goes through.
const NAMES: usize = 200_000;
const WALK: usize = 20_000;
/// How long git may take, the first time and for all that it does not know yet, and how many bytes it may write.
const SOON: Duration = Duration::from_secs(10);
const TIME: Duration = Duration::from_secs(60);
const WRITES: u64 = 64 << 20;
/// What a path counts more when all letters stand in its last part. A letter alone counts 16.
const NAME: u32 = 24;
/// Fewer letters than these stand in nearly each path, so they are sought in the names alone when enough of those hold them.
const FEW: usize = 6;

/// The files and the folders of one folder. The text holds each path of a file once, and that of a folder is the beginning of one.
#[derive(Default)]
pub(crate) struct Listed {
  text: String,
  all: Vec<One>,
  /// The files that no commit holds as they are, the one that changed last first.
  lately: Vec<String>,
}

/// The place of a path in the text. That of a folder ends with `/`.
struct One {
  at: Range<usize>,
  /// Where its last part begins.
  name: usize,
  /// The letters that stand in it and in its last part, as [`letters`] gives them.
  letters: u64,
  own: u64,
  changed: bool,
}

/// A bit for each letter, digit and sign, whatever its case. A letter with an accent is found by the one without it, so such a text has each bit.
fn letters(text: &str) -> u64 {
  if text.is_ascii() { text.bytes().fold(0, |all, one| all | 1 << (one.to_ascii_uppercase() % 64)) } else { u64::MAX }
}

/// What a person can name, the best first, how many there are, and why there is nothing to see.
#[derive(Default)]
pub(crate) struct Found {
  pub(crate) paths: Vec<String>,
  pub(crate) many: usize,
  pub(crate) fault: String,
}

impl Listed {
  /// Reads what stands in a folder. With `whole` it holds also what git does not know yet and what changed since the last commit, which takes far
  /// longer.
  pub(crate) async fn read(folder: PathBuf, whole: bool) -> Outcome<Self> {
    let told = git(&folder, whole).await?;
    apart(move || {
      let mut listed = Self::default();
      match told {
        Some(told) => listed.told(&told),
        None => listed.walk(&folder),
      }
      listed.folders();
      let time = |one: &&One| fs::metadata(folder.join(listed.path(one))).and_then(|about| about.modified()).unwrap_or(SystemTime::UNIX_EPOCH);
      let mut lately: Vec<&One> = listed.all.iter().filter(|one| one.changed).collect();
      lately.sort_by_cached_key(|one| Reverse(time(one)));
      listed.lately = lately.into_iter().take(LATELY).map(|one| listed.path(one).to_owned()).collect();
      Ok(listed)
    }).await
  }

  fn path(&self, one: &One) -> &str { self.text.get(one.at.clone()).unwrap_or_default() }

  fn name(&self, one: &One) -> &str { self.text.get(one.name..one.at.end).unwrap_or_default() }

  fn folder(&self, one: &One) -> bool { self.path(one).ends_with('/') }

  fn add(&mut self, path: &str) {
    let start = self.text.len();
    self.text.push_str(path);
    self.place(start..start + path.len());
  }

  fn place(&mut self, at: Range<usize>) {
    let path = self.text.get(at.clone()).unwrap_or_default();
    let name = path.trim_end_matches('/').rfind('/').map_or(0, |end| end + 1);
    let (letters, own) = (letters(path), letters(path.get(name..).unwrap_or_default()));
    self.all.push(One { name: at.start + name, at, letters, own, changed: false });
  }

  /// The files that git tells, each after its mark: `?` for one that it does not know, `C` and `R` for one that it told right before and that
  /// changed or is gone.
  fn told(&mut self, told: &str) {
    let mut gone = "";
    for (mark, path) in told.split_terminator('\0').filter_map(|one| one.split_once(' ')) {
      let known = self.all.last().is_some_and(|last| self.path(last) == path);
      if mark == "R" {
        self.all.truncate(self.all.len() - usize::from(known));
        gone = path;
      }
      // Git tells a file that is gone as changed too.
      if path == gone {
        continue;
      }
      if !known {
        self.add(path);
      }
      if let ("C" | "?", Some(last)) = (mark, self.all.last_mut()) {
        last.changed = true;
      }
    }
  }

  /// Each folder that a path goes through.
  fn folders(&mut self) {
    let (mut seen, mut places) = (HashSet::new(), Vec::new());
    for one in &self.all {
      let mut path = self.path(one);
      while let Some(end) = path.trim_end_matches('/').rfind('/') {
        path = path.get(..=end).unwrap_or_default();
        if !seen.insert(path) {
          break;
        }
        places.push(one.at.start..one.at.start + path.len());
      }
    }
    for place in places {
      self.place(place);
    }
  }

  /// The files under a folder up to a bound. A hidden folder is told and not opened, since one such as a cache would fill all of it.
  fn walk(&mut self, folder: &Path) {
    let (mut next, mut seen) = (vec![String::new()], 0);
    while let Some(base) = next.pop() {
      for one in fs::read_dir(folder.join(&base)).into_iter().flatten().flatten() {
        let Ok(name) = one.file_name().into_string() else { continue };
        seen += 1;
        if seen > WALK {
          return;
        }
        if [".git", ".DS_Store"].contains(&name.as_str()) {
          continue;
        }
        match one.file_type().is_ok_and(|kind| kind.is_dir()) {
          true if name.starts_with('.') => self.add(&format!("{base}{name}/")),
          true => next.push(format!("{base}{name}/")),
          false => self.add(&format!("{base}{name}")),
        }
      }
    }
  }

  /// The paths that hold the letters of a word in their order, whatever their case.
  fn find(&self, word: &str, folders: bool) -> Found {
    let need = letters(word);
    let fits = |one: &&One| !folders || self.folder(one);
    let mut names: Vec<&One> = self.all.iter().filter(|one| one.own & need == need).filter(fits).collect();
    // Nothing counts more than a name that begins so. With enough of them no other is looked at, which are nearly all for one letter.
    let begins = |one: &&One| self.name(one).as_bytes().get(..word.len()).is_some_and(|name| name.eq_ignore_ascii_case(word.as_bytes()));
    let begin: Vec<&One> = names.iter().filter(|one| begins(one)).copied().collect();
    if begin.len() >= MOST {
      names = begin;
    }
    let atom = Atom::new(word, CaseMatching::Ignore, Normalization::Smart, AtomKind::Fuzzy, false);
    let (mut matcher, mut signs) = (Matcher::new(Config::DEFAULT.match_paths()), Vec::new());
    let mut score = |text| atom.score(Utf32Str::new(text, &mut signs), &mut matcher).map(u32::from);
    // Of two that count the same the one in the nearer folder comes first, then one that changed, then the shorter one.
    let deep = |path: &str| path.trim_end_matches('/').matches('/').count();
    let counts = |one: &One, score: u32| (Reverse(score), deep(self.path(one)), !one.changed, one.at.len(), self.path(one));
    let mut found: Vec<_> = names.into_iter().filter_map(|one| Some(counts(one, score(self.name(one))? + NAME))).collect();
    if found.len() < MOST || word.len() >= FEW {
      let all = self.all.iter().filter(|one| one.letters & need == need).filter(fits);
      found = all.filter_map(|one| Some(counts(one, score(self.name(one)).map(|own| own + NAME).or_else(|| score(self.path(one)))?))).collect();
    }
    let many = found.len();
    if many > MOST {
      found.select_nth_unstable(MOST);
      found.truncate(MOST);
    }
    found.sort_unstable();
    Found { paths: found.into_iter().map(|(.., path)| path.to_owned()).collect(), many, ..Found::default() }
  }
}

/// What git holds of a folder, or nothing where it holds none. It ends once its time or its bytes are over.
async fn git(folder: &Path, whole: bool) -> Outcome<Option<String>> {
  let time = if whole { TIME } else { SOON };
  let mut command = process::Command::new("git");
  command.arg("--no-optional-locks").arg("-C").arg(folder).args(["ls-files", "-z", "-t", "--cached"]);
  if whole {
    command.args(["--others", "--modified", "--deleted", "--exclude-standard"]);
  }
  let Ok(_) = command.stdin(Stdio::null()).and_then(|it| it.stdout(Stdio::piped())).and_then(|it| it.stderr(Stdio::null()));
  // A machine with no git has files all the same.
  let Ok(mut child) = command.spawn() else { return Ok(None) };
  let Some(stdout) = child.stdout.take() else { return Err("git has no pipe".to_owned()) };
  let mut stdout = stdout.take(WRITES);
  let read = timeout(time, stdout.read_to_end(Vec::new())).await;
  if read.is_err() || stdout.limit() == 0 {
    child.kill().map_err(|why| format!("git does not end: {why:?}"))?;
  }
  let status = child.wait().await.map_err(|why| format!("git: {why}"))?;
  let Ok(read) = read else { return Err(format!("git took more than {} seconds to name the files", time.as_secs())) };
  if stdout.limit() == 0 {
    return Err(format!("git names more than {} MB of files", WRITES >> 20));
  }
  read.0.map_err(|why| format!("git: {why}"))?;
  Ok(status.success().then(|| String::from_utf8_lossy(&read.1).into_owned()))
}

/// Where a word of a person looks.
#[derive(Clone)]
pub(crate) struct Seek {
  pub(crate) word: String,
  /// Only folders are meant, as for `/cd`.
  pub(crate) folders: bool,
  /// He sees nothing outside of this folder, since he may run no command that could read it.
  pub(crate) within: Option<PathBuf>,
}

impl Seek {
  /// Whether one folder holds the whole answer, so that no list is needed.
  pub(crate) fn opens(&self) -> bool {
    matches!(self.word.as_str(), "" | "." | ".." | "~") || self.word.starts_with(['.', '~', '/']) && self.word.ends_with('/')
  }
}

/// What a word names, counted from the folder `from`, of which `listed` is the list. As soon as the word can be a path, what its folder holds comes
/// first, as a shell reads it.
pub(crate) fn find(seek: &Seek, from: &Path, home: &Path, listed: &Listed) -> Found {
  let word = seek.word.as_str();
  // The folder of the agent can lie outside too.
  if seek.within.as_ref().is_some_and(|within| goes_out("", from, within)) {
    return Found::default();
  }
  if word.is_empty() {
    let mut found = opened(from, "", seek.folders).unwrap_or_else(|why| Found { fault: why.to_string(), ..Found::default() });
    if !seek.folders {
      let lately = listed.lately.iter().filter(|path| !found.paths.contains(path)).cloned().collect::<Vec<_>>();
      found.paths.splice(0..0, lately);
    }
    return found;
  }
  let (base, rest) = match word {
    "~" => ("~/".to_owned(), ""),
    ".." => ("../".to_owned(), ""),
    _ => word.rfind('/').map_or((String::new(), word), |end| (word.get(..=end).unwrap_or_default().to_owned(), word.get(end + 1..).unwrap_or_default())),
  };
  let mut found = Found::default();
  // A list of a folder that git does not hold has no hidden name, so these are read as he types the point.
  if !base.is_empty() || word.starts_with('.') {
    let folder = placed(&base, from, home);
    if seek.within.as_ref().is_some_and(|within| goes_out(&base, &folder, within)) {
      return found;
    }
    match opened(&folder, rest, seek.folders) {
      Ok(got) => found = got,
      Err(why) if why.kind() == io::ErrorKind::NotFound => {}
      Err(why) => found.fault = format!("{base} cannot be read: {why}"),
    }
    for path in &mut found.paths {
      path.insert_str(0, &base);
    }
    if word == "." {
      found.paths.splice(0..0, ["./", "../"].map(str::to_owned));
    } else if rest.is_empty() && !word.ends_with('/') {
      found.paths.insert(0, base);
    }
    // All that a folder holds is what he asked for by its name.
    if rest.is_empty() && !found.paths.is_empty() || word == "." {
      return found;
    }
  } else if !seek.folders && from.join(word).canonicalize().is_ok_and(|at| at.is_file() && at.ends_with(word)) {
    // Its whole name finds a file right here, also one that git ignores or that is newer than the list, as it does below a folder.
    found.paths.push(word.to_owned());
  }
  let more = listed.find(word, seek.folders);
  found.many += more.many;
  let more: Vec<String> = more.paths.into_iter().filter(|path| !found.paths.contains(path)).collect();
  found.paths.extend(more);
  found.paths.truncate(MOST);
  found
}

/// The folder that the beginning of a word names, as a shell reads it: `~` is his home, and `~name` the one of another beside it.
fn placed(base: &str, from: &Path, home: &Path) -> PathBuf {
  match base.strip_prefix('~').and_then(|rest| rest.split_once('/')) {
    Some(("", rest)) => home.join(rest),
    Some((name, rest)) => home.with_file_name(name).join(rest),
    None => from.join(base),
  }
}

/// Whether a folder lies outside of another one, also through a link. One that is not there lies outside too when its name says so.
fn goes_out(base: &str, folder: &Path, within: &Path) -> bool {
  let says = base.starts_with(['~', '/']) || Path::new(base).components().any(|part| part == Component::ParentDir);
  says || matches!((folder.canonicalize(), within.canonicalize()), (Ok(folder), Ok(within)) if !folder.starts_with(&within))
}

/// What stands in one folder and holds the letters of a word: with none all of it, the folders first. A hidden name comes once he typed its point.
fn opened(folder: &Path, word: &str, folders: bool) -> io::Result<Found> {
  let mut listed = Listed::default();
  for one in fs::read_dir(folder)?.take(NAMES) {
    let one = one?;
    let Ok(mut name) = one.file_name().into_string() else { continue };
    if name.starts_with('.') != word.starts_with('.') {
      continue;
    }
    let kind = one.file_type()?;
    // A link that leads to itself or nowhere is no folder.
    if kind.is_dir() || kind.is_symlink() && fs::metadata(one.path()).is_ok_and(|about| about.is_dir()) {
      name.push('/');
    }
    listed.add(&name);
  }
  if !matches!(word, "" | ".") {
    return Ok(listed.find(word, folders));
  }
  let mut all: Vec<&One> = listed.all.iter().filter(|one| !folders || listed.folder(one)).collect();
  let many = all.len();
  all.sort_by_cached_key(|one| (!listed.folder(one), listed.path(one).to_lowercase()));
  Ok(Found { many, paths: all.into_iter().take(MOST).map(|one| listed.path(one).to_owned()).collect(), ..Found::default() })
}

#[cfg(test)]
mod tests {
  use super::*;
  use compio::runtime::Runtime;
  use furb_machine::files::replace;
  use std::{env, os::unix::fs::symlink, process::{self, Command}};

  /// A folder with these files, and what a word names in it.
  fn made(name: &str, files: &[&str]) -> PathBuf {
    let root = env::temp_dir().join(format!("furb-{}-{name}", process::id()));
    for file in files {
      fs::create_dir_all(root.join(file).parent().unwrap()).unwrap();
      replace(&root.join(file), b"").unwrap();
    }
    root.canonicalize().unwrap()
  }

  fn read(folder: &Path, whole: bool) -> Listed { Runtime::new().unwrap().block_on(Listed::read(folder.to_owned(), whole)).unwrap() }

  fn seek(folder: &Path, word: &str, within: Option<&Path>) -> Vec<String> {
    find(&Seek { word: word.to_owned(), folders: false, within: within.map(Path::to_owned) }, folder, folder.parent().unwrap(), &read(folder, true)).paths
  }

  #[test]
  #[expect(clippy::disallowed_methods, reason = "a repository of its own, and git ends by itself")]
  fn a_few_letters_of_any_part_of_a_path_find_it_in_a_repository_or_out_of_one() {
    let root = made("paths", &["src/lib.rs", "src/look.rs", "src/session.rs", "src/.kept/other.rs", "window/widgets.py", "docs/window-guide.md", ".hidden.toml"]);
    let first = || {
      assert_eq!(seek(&root, "LOOK", None), ["src/look.rs"], "a word in capitals means the same file");
      assert_eq!(seek(&root, "winwid", None).first().map(String::as_str), Some("window/widgets.py"), "the letters stand in two parts of the path");
      assert_eq!(seek(&root, "win/wid", None), ["window/widgets.py"], "no folder has this name, so the letters are sought");
      assert!(seek(&root, "windo", None).iter().take(2).any(|path| path == "window/"), "a folder is named too, behind a file alone that changed");
    };
    first();
    assert_eq!((seek(&root, "other", None), seek(&root, "kept", None)), (Vec::new(), vec!["src/.kept/".to_owned()]), "a hidden folder is told and not opened");
    let git = |words: &[&str]| assert!(Command::new("git").arg("-C").arg(&root).args(words).status().unwrap().success());
    git(&["init", "-q"]);
    replace(&root.join(".gitignore"), b"/ignored\n").unwrap();
    replace(&root.join("ignored"), b"").unwrap();
    first();
    assert_eq!((seek(&root, "ignore", None), seek(&root, "ignored", None)), (vec![".gitignore".to_owned()], vec!["ignored".to_owned()]), "git does not hold it, so only its whole name finds it");
    assert_eq!(seek(&root, "hidd", None), [".hidden.toml"], "a hidden file is found as each other one");
    git(&["add", "."]);
    fs::remove_file(root.join("src/look.rs")).unwrap();
    replace(&root.join("docs/new.md"), b"").unwrap();
    assert_eq!((seek(&root, "look", None), seek(&root, "newmd", None)), (Vec::new(), vec!["docs/new.md".to_owned()]), "what is gone is named no more, and what git does not know yet is");
    assert_eq!(seek(&root, "", None), ["docs/new.md", "docs/", "src/", "window/", "ignored"], "with no letter what changed comes first, then the folders");
    replace(&root.join("new.md"), b"").unwrap();
    git(&["add", "new.md"]);
    assert_eq!(seek(&root, "new.md", None), ["new.md", "docs/new.md"], "the nearest of one name comes first, also when another one changed");
    fs::remove_dir_all(&root).unwrap();
  }

  #[test]
  fn what_can_be_a_path_names_what_stands_there_with_the_beginning_that_he_wrote() {
    let root = made("begins/room", &["src/a.rs", "src/.b", "docs/c.md", ".agents/d", "../far/e"]);
    for (word, first) in [
      ("src/", &["src/a.rs"][..]), ("src/.", &["src/.b"]), ("./", &["./docs/", "./src/"]), ("..", &["../", "../far/", "../room/"]), ("../fa", &["../far/"]),
      ("src/../docs/", &["src/../docs/c.md"]), (".agents/", &[".agents/d"]), ("~", &["~/", "~/far/", "~/room/"]), (".", &["./", "../", ".agents/"]), (".ag", &[".agents/"]), ("../../", &["../../"]),
    ] {
      let got = seek(&root, word, None);
      assert!(got.iter().zip(first).all(|(got, first)| got.starts_with(first)) && got.len() >= first.len(), "{word} names {got:?}");
    }
    let whole = format!("{}/", root.display());
    assert_eq!(seek(&root, &whole, None), [format!("{whole}docs/"), format!("{whole}src/")], "a whole path is read as it stands");
    fs::remove_dir_all(root.parent().unwrap()).unwrap();
  }

  #[test]
  fn who_may_run_nothing_sees_nothing_outside_of_the_folder_of_the_session() {
    let root = made("guest/room", &["src/a.rs", "../secret/key"]);
    symlink("../secret", root.join("out")).unwrap();
    symlink("loop", root.join("loop")).unwrap();
    let whole = format!("{}/", root.display());
    for word in ["..", "../", "../secret/", "~", "~/", "~/secret/", "/", "src/../", "out/", &whole] {
      assert!(!seek(&root, word, None).is_empty(), "{word} names nothing for who may command");
      assert_eq!(seek(&root, word, Some(&root)), [""; 0], "{word} shows a guest what stands outside");
    }
    let outside = root.parent().unwrap();
    assert_eq!((seek(outside, "", Some(&root)), seek(outside, "key", Some(&root))), (Vec::new(), Vec::new()), "an agent that stands outside shows a guest its folder");
    assert_eq!(seek(&root, "src/", Some(&root)), ["src/a.rs"], "a guest sees the folder of the session");
    assert_eq!(seek(&root, "", None), ["out/", "src/", "loop"], "a link to a folder is one, and a link to itself is none");
    assert_eq!(seek(&root, "none/", None), [""; 0], "a folder that is not there names nothing");
    fs::remove_dir_all(outside).unwrap();
  }
}
