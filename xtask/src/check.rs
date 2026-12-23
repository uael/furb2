//! check: what proves a change. It runs only what the change touches, all at once, and tells only faults.
//!
//! A check is a file that says in its own head what it needs, in the form that `uv run` reads too (PEP 723). So a new check is one new file, no list
//! names it, and a person runs it alone by `uv run check/size.py`. Each table under `tool.furb` is a check:
//!
//! ```toml
//! # /// script
//! # requires-python = "==3.14.*"
//! # dependencies = ["pyte"]
//! # [tool.furb.window]
//! # when = "after"           # change: before each landing. after: on main, after it. bench: by `cargo xtask bench`. asked: only by its name
//! # reads = ["text", "kits"] # the places whose change calls for it, beside its own file and what that imports. With none it is all that stands here
//! # builds = true            # it runs furb, which is built first, and it reads all that furb is made of
//! # args = ["80"]            # its words
//! # ///
//! ```
//!
//! A check that held is a proof for the files that it reads. The proof stands in the git folder, so no working copy runs it again on the same files.
use crate::{Repo, Result, tree::Tree};
use serde::Deserialize;
use std::{collections::{BTreeMap, BTreeSet}, fs::{self, File}, path::{Path, PathBuf}, process::{Command, Stdio}, sync::{OnceLock, atomic::{AtomicUsize, Ordering}}, thread, time::Instant};

/// All that a build of the workspace reads.
const RUST: [&str; 7] = ["crates", "xtask", "Cargo.toml", "Cargo.lock", "clippy.toml", "rust-toolchain.toml", ".cargo"];
/// What the program reads as it runs.
const TEXTS: [&str; 4] = ["text", "interpreter", "kits", "window"];
/// The words of a line that names a fault, which can stand far above the end of what a check said.
const NAMED: [&str; 4] = ["FAULT", "NOT SEEN", "Error", "Broken"];
/// How many of the long checks run at once: each starts daemons and windows of its own, and waits for them by the clock.
const LONG: usize = 3;

#[derive(Clone, Copy, PartialEq, Eq, Debug, Deserialize)]
#[serde(rename_all = "lowercase")]
enum When {
  Change,
  After,
  Bench,
  Asked,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Needs {
  when: When,
  reads: Option<Vec<String>>,
  #[serde(default)]
  builds: bool,
  #[serde(default)]
  args: Vec<String>,
}

#[derive(Deserialize)]
struct Head {
  tool: Tool,
}

#[derive(Deserialize)]
struct Tool {
  furb: BTreeMap<String, Needs>,
}

/// What a check runs.
enum Play {
  Lint,
  Docs,
  File(String),
}

struct Check {
  name: String,
  when: When,
  builds: bool,
  args: Vec<String>,
  /// The places that it reads, in full.
  places: Vec<String>,
  play: Play,
}

/// A check that runs now.
struct Due<'a> {
  check: &'a Check,
  /// Some of its cases, which prove nothing of the rest.
  cases: Option<&'a str>,
  /// The number of all that it reads.
  number: u64,
}

struct Run<'a> {
  repo: &'a Repo,
  built: OnceLock<Vec<String>>,
}

pub(crate) fn run(repo: &Repo, words: &[String], bench: bool) -> Result<bool> {
  let tree = Tree::read(repo, "all")?;
  let checks = found(repo, &tree)?;
  if words == ["--list"] {
    for check in &checks {
      println!("{:<12}{:<8}{}", check.name, format!("{:?}", check.when).to_lowercase(), check.places.join(" "));
    }
    return Ok(true);
  }
  let (flags, names): (Vec<_>, Vec<_>) = words.iter().map(String::as_str).partition(|word| word.starts_with("--"));
  let asked: BTreeMap<&str, Option<&str>> = names.into_iter().map(|word| word.split_once(':').map_or((word, None), |(name, cases)| (name, Some(cases)))).collect();
  let unknown: Vec<_> = flags.iter().filter(|flag| **flag != "--all").chain(asked.keys().filter(|name| checks.iter().all(|check| check.name != **name))).collect();
  if !unknown.is_empty() {
    return Err(format!("nothing here has the name {unknown:?}. The checks are {}", checks.iter().map(|check| check.name.as_str()).collect::<Vec<_>>().join(" ")));
  }
  let wanted = |when| if bench { when == When::Bench } else { when == When::Change || when == When::After && !flags.is_empty() };
  let (mut now, mut then, mut held) = (Vec::new(), Vec::new(), Vec::new());
  for check in &checks {
    let wish = asked.get(check.name.as_str());
    if wish.is_none() && !(asked.is_empty() && wanted(check.when)) {
      continue;
    }
    let due = Due { check, cases: wish.copied().flatten(), number: tree.number(&check.places) };
    if wish.is_none() && !bench && repo.proof(&due).exists() {
      held.push(check.name.as_str());
    } else if check.when == When::Change {
      now.push(due);
    } else {
      then.push(due);
    }
  }
  if !held.is_empty() {
    println!("held before on the same files: {}", held.join(" "));
  }
  if now.is_empty() && then.is_empty() && held.is_empty() {
    return Err("no check here says when = \"bench\", so nothing is measured".to_owned());
  }
  let run = Run { repo, built: OnceLock::new() };
  let good = run.all(&now, now.len());
  if !good && !then.is_empty() {
    println!("the long checks wait until these hold");
  }
  Ok(good && run.all(&then, if bench { 1 } else { LONG }))
}

/// Each check of this tree, by what its head says.
fn found(repo: &Repo, tree: &Tree) -> Result<Vec<Check>> {
  let rust: Vec<String> = RUST.map(str::to_owned).into();
  let own = |name: &str, play| Check { name: name.to_owned(), when: When::Change, builds: false, args: Vec::new(), places: rust.clone(), play };
  let mut checks = vec![own("lint", Play::Lint), own("docs", Play::Docs)];
  for path in tree.paths().filter(|path| is_check(path)) {
    let text = fs::read_to_string(repo.root.join(path)).map_err(|why| format!("{path}: {why}"))?;
    let head = head(&text).ok_or_else(|| format!("{path} does not say what it is. Begin it with a head as check/size.py has, or with an empty [tool.furb] when it is no check"))?;
    let head: Head = toml::from_str(&head).map_err(|why| format!("the head of {path}: {why}"))?;
    for (name, needs) in head.tool.furb {
      let mut places: BTreeSet<String> = needs.reads.iter().flatten().cloned().collect();
      if let Some(gone) = places.iter().find(|place| !tree.has(place)) {
        return Err(format!("{path} reads {gone}, and nothing here has that name"));
      }
      if needs.reads.is_none() && !needs.builds {
        places.insert(String::new());
      }
      if needs.builds {
        places.extend(rust.iter().filter(|place| *place != "xtask").cloned().chain(TEXTS.map(str::to_owned)));
      }
      if path.starts_with("kits/") {
        places.extend(Path::new(path).parent().map(|kit| kit.display().to_string()));
      }
      imports(repo, tree, path, &mut places)?;
      if checks.iter().any(|check| check.name == name) {
        return Err(format!("{path} takes the name {name}, which another check has"));
      }
      checks.push(Check { name, when: needs.when, builds: needs.builds, args: needs.args, places: places.into_iter().collect(), play: Play::File(path.to_owned()) });
    }
  }
  Ok(checks)
}

/// A program of `check/`, or the try of a kit.
fn is_check(path: &str) -> bool {
  let python = Path::new(path).extension().is_some_and(|end| end == "py");
  python && match path.split('/').collect::<Vec<_>>().as_slice() {
    ["check", _] => true,
    ["kits", _, name] => name.starts_with("try"),
    _ => false,
  }
}

/// The TOML in the head of a program.
fn head(text: &str) -> Option<String> {
  let mut lines = text.lines().skip_while(|line| *line != "# /// script").skip(1);
  let inside: Vec<&str> = lines.by_ref().take_while(|line| *line != "# ///").map(|line| line.trim_start_matches('#')).collect();
  (!inside.is_empty()).then(|| inside.join("\n"))
}

/// Adds a program and each one of `check/` that it imports.
fn imports(repo: &Repo, tree: &Tree, path: &str, places: &mut BTreeSet<String>) -> Result<()> {
  if !places.insert(path.to_owned()) {
    return Ok(());
  }
  let text = fs::read_to_string(repo.root.join(path)).map_err(|why| format!("{path}: {why}"))?;
  let lines = text.lines().map(str::trim_start).filter(|line| line.starts_with("import ") || line.starts_with("from "));
  for word in lines.flat_map(|line| line.split(|letter: char| !letter.is_alphanumeric() && letter != '_')) {
    let other = format!("check/{word}.py");
    if tree.has(&other) {
      imports(repo, tree, &other, places)?;
    }
  }
  Ok(())
}

impl Repo {
  /// The file that stands once a check held on what it reads.
  fn proof(&self, due: &Due<'_>) -> PathBuf {
    self.shared.join(format!("xtask/{}-{:016x}", due.check.name, due.number))
  }
}

impl Run<'_> {
  /// Runs these checks, so many at once, and says whether each one held.
  fn all(&self, due: &[Due<'_>], many: usize) -> bool {
    let next = AtomicUsize::new(0);
    let work = || {
      let mut good = true;
      while let Some(one) = due.get(next.fetch_add(1, Ordering::Relaxed)) {
        good &= self.one(one);
      }
      good
    };
    thread::scope(|scope| {
      #[expect(clippy::needless_collect, reason = "each thread must begin before the first is awaited")]
      let hands: Vec<_> = (0..many.min(due.len())).map(|_| scope.spawn(work)).collect();
      hands.into_iter().map(|hand| hand.join().unwrap_or(false)).filter(|good| !good).count() == 0
    })
  }

  fn one(&self, due: &Due<'_>) -> bool {
    let (began, name) = (Instant::now(), &due.check.name);
    let mut faults = self.faults(due).unwrap_or_else(|why| vec![why]);
    let took = began.elapsed().as_secs_f32();
    let mut verdict = if faults.is_empty() { "holds" } else { "fails" };
    // An edit while it ran leaves it unknown which text this verdict is of.
    if due.cases.is_none() && Tree::read(self.repo, name).is_ok_and(|tree| tree.number(&due.check.places) == due.number) {
      let proof = self.repo.proof(due);
      let fault = proof.with_extension("fault");
      let (now, other) = if faults.is_empty() { (&proof, &fault) } else { (&fault, &proof) };
      if other.exists() {
        verdict = if faults.is_empty() { "holds, and failed before on the same files: chance or a busy machine breaks it" } else { "fails, and held before on the same files: chance or a busy machine breaks it" };
      }
      let kept = now.parent().map_or(Ok(()), fs::create_dir_all).and_then(|()| fs::write(now, format!("{took:.1} s in {}\n", self.repo.root.display())));
      // A proof that a later run broke is none. A fault stays known, so the next verdict on these files says that they gave both.
      let gone = if !faults.is_empty() && proof.exists() { fs::remove_file(&proof) } else { Ok(()) };
      faults.extend(kept.and(gone).err().map(|why| format!("{}: {why}", proof.display())));
    }
    println!("{}", [format!("{name}: {verdict} ({took:.1} s)")].into_iter().chain(faults.iter().take(40).map(|fault| format!("  {fault}"))).collect::<Vec<_>>().join("\n"));
    faults.is_empty()
  }

  /// What is wrong, by the check itself.
  fn faults(&self, due: &Due<'_>) -> Result<Vec<String>> {
    let name = due.check.name.as_str();
    match &due.check.play {
      Play::Lint => {
        let _place = self.repo.alone()?;
        let (good, said) = self.said(name, &mut self.repo.cargo(&["clippy", "-j", "4", "--workspace", "--all-targets", "--message-format", "short"]))?;
        let found = self.findings(&said);
        Ok(if good { Vec::new() } else if found.is_empty() { told(&said) } else { found })
      }
      Play::Docs => {
        let _place = self.repo.alone()?;
        let (docs, mut said) = self.said(name, &mut self.repo.cargo(&["doc", "-q", "-j", "4", "--no-deps", "--workspace"]))?;
        let (tests, more) = self.said("tests", &mut self.repo.cargo(&["test", "-q", "-j", "4", "--workspace"]))?;
        said.push_str(&more);
        Ok(if docs && tests { Vec::new() } else { told(&said) })
      }
      Play::File(file) => {
        let built = if due.check.builds { self.built() } else { &[] };
        if !built.is_empty() {
          return Ok(built.to_vec());
        }
        let mut command = Command::new("nice");
        command.args(["-n", "19", "uv", "run", "-q", "--no-project", file]).env("PYTHONDONTWRITEBYTECODE", "1").current_dir(&self.repo.root);
        match due.cases {
          Some(cases) => command.args(cases.split(',')),
          None => command.args(&due.check.args),
        };
        let (good, said) = self.said(name, &mut command)?;
        let bench = due.check.when == When::Bench;
        if good && bench { print!("{said}") }
        Ok(if good { Vec::new() } else { told(&said) })
      }
    }
  }

  /// Runs a command and gives whether it held and all that it said, which also stays in a file that a person can follow.
  fn said(&self, name: &str, command: &mut Command) -> Result<(bool, String)> {
    let path = self.repo.root.join(format!("target/xtask/{name}.log"));
    let at = |why| format!("{}: {why}", path.display());
    let log = File::create(&path).map_err(at)?;
    let end = command.stdin(Stdio::null()).stdout(log.try_clone().map_err(at)?).stderr(log).status().map_err(|why| format!("{name} did not start: {why}"))?;
    Ok((end.success(), String::from_utf8_lossy(&fs::read(&path).map_err(at)?).into_owned()))
  }

  /// Builds furb once for all that run it, and runs it once: macOS reads a new program whole before its first run, which can take 15 s.
  fn built(&self) -> &[String] {
    self.built.get_or_init(|| {
      let build = || -> Result<bool> {
        let _place = self.repo.alone()?;
        Ok(self.said("build", &mut self.repo.cargo(&["build", "-q", "-j", "4", "-p", "furb"]))?.0 && self.said("first", Command::new(self.repo.root.join("target/debug/furb")).arg("--help"))?.0)
      };
      match build() {
        Ok(true) => Vec::new(),
        Ok(false) => vec!["furb does not build: lint says why, and target/xtask/build.log".to_owned()],
        Err(why) => vec![why],
      }
    })
  }

  /// Each finding of clippy with its line of code, so nobody reads the file again to repair it.
  fn findings(&self, said: &str) -> Vec<String> {
    let mut found: Vec<String> = Vec::new();
    for line in said.lines() {
      let mut parts = line.splitn(4, ':');
      let (Some(path), Some(Ok(row)), Some(_), Some(why)) = (parts.next(), parts.next().map(str::parse::<usize>), parts.next(), parts.next()) else { continue };
      let code = fs::read_to_string(self.repo.root.join(path)).ok().and_then(|text| text.lines().nth(row.saturating_sub(1)).map(|code| cut(code.trim())));
      let one = format!("{path}:{row}:{why}\n    {}", code.unwrap_or_default());
      if !found.contains(&one) {
        found.push(one);
      }
    }
    found
  }
}

/// The start of a line: one that holds a whole screen or request leaves room for the others.
fn cut(line: &str) -> String {
  line.chars().take(500).collect()
}

/// What a check that failed said: each line that names a fault, then its end.
fn told(said: &str) -> Vec<String> {
  let lines: Vec<&str> = said.lines().collect();
  let (above, end) = lines.split_at(lines.len().saturating_sub(40));
  let named = above.iter().filter(|line| NAMED.iter().any(|word| line.contains(word))).take(12);
  let told: Vec<String> = named.chain(end).map(|line| cut(line)).collect();
  if told.is_empty() { vec!["it failed and said nothing".to_owned()] } else { told }
}
