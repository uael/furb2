//! Files that an agent and others write at the same moment.

use furb_machine::files::{Basis, Change, Got, Outcome, Places, Wanted, digest, find, plan, read, replace, stands};
use std::{collections::{BTreeMap, HashMap}, env, fs, os::unix::fs::{MetadataExt as _, PermissionsExt as _}, path::{Path, PathBuf}, process};

const MARK: &str = "one";
const NAMES: [&str; 2] = [".p.one.part", ".p.one.new"];

type Act = fn(&Path);
type Left = &'static [(&'static str, &'static str)];

/// An empty folder for one test.
fn place(name: &str) -> PathBuf {
  let place = env::temp_dir().join(format!("furb-machine-{}-{name}", process::id()));
  if place.exists() {
    fs::remove_dir_all(&place).unwrap();
  }
  fs::create_dir_all(&place).unwrap();
  place
}

/// Each file of a folder with its text, also those that nobody may read.
fn all(folder: &Path) -> BTreeMap<String, String> {
  fs::read_dir(folder).unwrap().map(|one| {
    let path = one.unwrap().path();
    fs::set_permissions(&path, fs::Permissions::from_mode(0o700)).unwrap();
    let text = if path.is_dir() { "a folder".to_owned() } else { fs::read_to_string(&path).unwrap() };
    (path.file_name().unwrap().to_str().unwrap().to_owned(), text)
  }).collect()
}

fn texts(files: &[(&str, &str)]) -> BTreeMap<String, String> {
  files.iter().map(|(name, text)| ((*name).to_owned(), (*text).to_owned())).collect()
}

fn planned(folder: &Path, old: Option<&str>) -> Change {
  let path = folder.join("p");
  if let Some(old) = old {
    fs::write(&path, old).unwrap();
  }
  plan(path, "p", "mine".to_owned(), &Basis::Seen(old.map(|old| digest(old.as_bytes())))).unwrap()
}

/// What someone does right before the text takes its place.
fn meanwhile(folder: &Path, old: Option<&str>, act: impl FnOnce(&Path)) -> Outcome<Got> {
  planned(folder, old).make(MARK, || { act(&folder.join("p")); false })
}

/// The same, before the write had its turn.
fn waited(folder: &Path, old: Option<&str>, act: impl FnOnce(&Path)) -> Outcome<Got> {
  let change = planned(folder, old);
  act(&folder.join("p"));
  change.make(MARK, || false)
}

/// A half written text was taken for the displaced work of someone else and put over a whole file, and what someone else wrote was removed.
#[test]
fn a_kill_at_any_moment_of_a_write_loses_no_text() {
  let folder = place("kill");
  let mut played = 0;
  for target in [None, Some("old"), Some("mine"), Some("theirs")] {
    for part in [None, Some("mi")] {
      for new in [None, Some("mine"), Some("old"), Some("other")] {
        for name in all(&folder).keys() {
          fs::remove_file(folder.join(name)).unwrap();
        }
        for (name, text) in ["p", NAMES[0], NAMES[1]].into_iter().zip([target, part, new]) {
          if let Some(text) = text {
            fs::write(folder.join(name), text).unwrap();
          }
        }
        let said = stands(&folder.join("p"), Some(&digest(b"old")), &digest(b"mine"), MARK);
        let (back, lost) = (new == Some("other") && target == Some("mine"), new == Some("other") && target != Some("mine"));
        let mut left = BTreeMap::new();
        left.extend(if back { new } else { target }.map(|text| ("p".to_owned(), text.to_owned())));
        left.extend(lost.then(|| ("p.aside1".to_owned(), "other".to_owned())));
        assert_eq!(all(&folder), left, "from {target:?}, {part:?} and {new:?}");
        let wanted = match target { Some("mine") if !back => Some(true), Some("old") if !lost => Some(false), _ => None };
        assert_eq!(said.clone().ok(), wanted, "from {target:?}, {part:?} and {new:?}: {said:?}");
        assert_eq!(said.is_err_and(|why| why.contains("p.aside1")), lost, "who reads it learns where the text is");
        played += 1;
      }
    }
  }
  assert_eq!(played, 32);
}

/// A text that came under the write and could not be read lost its place, and the next write removed it.
#[test]
fn what_someone_else_puts_there_during_a_write_stays() {
  let folder = place("meanwhile");
  let acts: [(&str, Act, Left); 5] = [
    ("another text", |path| fs::write(path, "theirs").unwrap(), &[("p", "theirs")]),
    ("one that nobody may read", |path| { fs::write(path, "theirs").unwrap(); fs::set_permissions(path, fs::Permissions::from_mode(0o200)).unwrap(); }, &[("p", "theirs")]),
    ("a new file", |path| { fs::write(path.with_file_name("q"), "theirs").unwrap(); fs::rename(path.with_file_name("q"), path).unwrap(); }, &[("p", "theirs")]),
    ("a folder", |path| { fs::remove_file(path).unwrap(); fs::create_dir(path).unwrap(); }, &[("p", "a folder")]),
    ("nothing", |path| fs::remove_file(path).unwrap(), &[]),
  ];
  for (n, (what, act, left)) in acts.into_iter().chain(acts).enumerate() {
    let why = if n < acts.len() { waited(&folder, Some("old"), act) } else { meanwhile(&folder, Some("old"), act) }.unwrap_err();
    assert!(why.contains("changed while it was written"), "{what}: {why}");
    assert_eq!(all(&folder), texts(left), "{what}");
    if folder.join("p").is_dir() { fs::remove_dir(folder.join("p")).unwrap() }
  }
  fs::write(folder.join("p"), "old").unwrap();
  meanwhile(&folder, Some("old"), |_| {}).unwrap();
  assert_eq!(all(&folder), texts(&[("p", "mine")]), "nobody came between");
  fs::remove_file(folder.join("p")).unwrap();
  meanwhile(&folder, None, |path| fs::write(path, "theirs").unwrap()).unwrap_err();
  assert_eq!(all(&folder), texts(&[("p", "theirs")]), "a file that was made meanwhile");
}

/// A write that was stopped while it waited for its turn still changed the file.
#[test]
fn a_write_that_was_stopped_changes_nothing() {
  let folder = place("stopped");
  for (old, left) in [(None, &[][..]), (Some("old"), &[("p", "old")][..]), (Some("mine"), &[("p", "mine")][..])] {
    let why = planned(&folder, old).make(MARK, || true).unwrap_err();
    assert!(why.contains("it was stopped"), "{why}");
    assert_eq!(all(&folder), texts(left));
  }
}

/// A write emptied and removed a file of someone else that had the name of its own neighbor.
#[test]
fn a_file_with_the_name_of_a_neighbor_stays() {
  for name in NAMES {
    let folder = place("neighbor");
    fs::write(folder.join(name), "theirs").unwrap();
    meanwhile(&folder, Some("old"), |_| {}).unwrap_err();
    assert_eq!(all(&folder), texts(&[("p", "old"), (name, "theirs")]));
  }
  let folder = place("replace");
  let name = format!(".p.{}-0.new", process::id());
  fs::write(folder.join(&name), "theirs").unwrap();
  replace(&folder.join("p"), b"mine").unwrap();
  assert_eq!(all(&folder), texts(&[("p", "mine"), (&name, "theirs")]));
}

/// A text that stands there already was written once more, so a kill in it had something to break.
#[test]
fn the_same_text_leaves_the_file_as_it_is() {
  let folder = place("same");
  let change = planned(&folder, Some("mine"));
  let was = fs::metadata(folder.join("p")).unwrap();
  change.make(MARK, || false).unwrap();
  let now = fs::metadata(folder.join("p")).unwrap();
  assert_eq!((now.ino(), now.mtime_nsec()), (was.ino(), was.mtime_nsec()));
}

/// A text of more than 4 MiB stood on the disk, and after a kill the agent read that its write had failed.
#[test]
fn a_large_write_that_stands_is_told_so() {
  let folder = place("large");
  let text = "x".repeat(5 << 20);
  plan(folder.join("p"), "p", text.clone(), &Basis::Seen(None)).unwrap().make(MARK, || false).unwrap();
  assert_eq!(stands(&folder.join("p"), None, &digest(text.as_bytes()), MARK), Ok(true));
}

fn places(folder: &Path) -> Places {
  Places { folder: folder.join("work"), home: folder.join("home"), furb: folder.join("furb"), kept: folder.join("kept") }
}

/// `furb://*` found nothing, and a pattern with many stars never came to an end.
#[test]
fn a_star_finds_the_names_under_each_beginning() {
  let folder = place("stars");
  let long = "a".repeat(200);
  for name in ["work/one.rs", "work/.hidden", "work/two.rs", "home/one", "furb/one", "furb/kits/look.py", "kept/one", &format!("work/{long}")] {
    let path = folder.join(name);
    fs::create_dir_all(path.parent().unwrap()).unwrap();
    fs::write(path, "x").unwrap();
  }
  let many = format!("{}b", "*a".repeat(40));
  for (pattern, wanted) in [
    ("*.rs", &["one.rs", "two.rs"][..]), ("o*e*", &["one.rs"]), ("*n*e*s", &["one.rs"]), ("*ne.rs*rs", &[]), (".h*", &[".hidden"]), ("furb://*", &["furb://one"]), ("furb://o*", &["furb://one"]),
    ("furb://kits/*.py", &["furb://kits/look.py"]), ("furb://*/look.py", &["furb://kits/look.py"]), ("~/*", &["~/one"]), ("$FURB_HOME/*", &["$FURB_HOME/one"]), (&many, &[]),
  ] {
    let got = find(&places(&folder), &Wanted { patterns: vec![pattern.to_owned()], known: HashMap::new(), most: 0, cwd: ".".to_owned() });
    let names: Vec<&str> = got.value.as_array().unwrap().iter().map(|one| one[0].as_str().unwrap()).collect();
    assert_eq!(names, wanted, "{pattern}");
  }
}

/// The form of a path before `furb://` ends with the one of now, and a write makes no file of that name.
#[test]
fn a_path_of_before_names_the_one_of_now() {
  let folder = place("before");
  for path in ["furb:one", "agent:main/3"] {
    let now = path.replacen(':', "://", 1);
    assert!(read(&places(&folder), path, ".").err().unwrap().contains(&now));
    assert!(plan(folder.join("p"), path, String::new(), &Basis::Seen(None)).err().unwrap().contains(&now));
  }
}

/// A folder that nobody may read looked like an empty one.
#[test]
fn a_folder_that_cannot_be_read_says_so() {
  let folder = place("shut");
  let shut = folder.join("work/shut");
  fs::create_dir_all(&shut).unwrap();
  assert_eq!(read(&places(&folder), "shut", ".").unwrap().value, "");
  fs::set_permissions(&shut, fs::Permissions::from_mode(0o0)).unwrap();
  read(&places(&folder), "shut", ".").unwrap_err();
  fs::set_permissions(&shut, fs::Permissions::from_mode(0o700)).unwrap();
}
