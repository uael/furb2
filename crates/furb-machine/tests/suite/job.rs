//! Jobs whose supervisor this program is itself, so each end is the one that a session would hear.

use crate::place;
use compio::runtime::Runtime;
use furb_machine::job::{self, How, Spec, Supervisor};
use rustix::process::{Pid, Signal, kill_process, test_kill_process, test_kill_process_group};
use std::{env, fs, io::Write as _, os::unix::{fs::PermissionsExt as _, process::CommandExt as _}, path::{Path, PathBuf}, process::{self, Command}, sync::mpsc, thread, time::Duration};

/// No test, but the supervisor of each: `<this program> keep <folder>` runs only what has `keep` in its name.
#[test]
fn keep() {
  if env::args().nth(1).as_deref() == Some("keep") {
    Runtime::new().unwrap().block_on(job::keep(Path::new(&env::args().nth(2).unwrap()))).unwrap();
  }
}

fn own() -> Supervisor { Supervisor(env::current_exe().unwrap()) }

/// The limit ends the wait for a command that a fault let go on: some last 600 s.
fn made(folder: &Path, command: &str, more: impl FnOnce(&mut Spec)) -> PathBuf {
  let program = ["bash", "-c", command].map(str::to_owned).to_vec();
  let mut spec = Spec { program, cwd: folder.into(), env: Vec::new(), timeout: Some(30.0), memory: None, apart: false };
  more(&mut spec);
  let job = folder.join("jobs/one");
  job::make(&job, &spec, &[]).unwrap();
  job
}

fn ran(job: &Path) -> job::End { Runtime::new().unwrap().block_on(job::run(job, &own())).unwrap() }

/// A busy machine never meets this bound.
fn until<T>(what: &str, look: impl Fn() -> Option<T>) -> T {
  (0..3000).find_map(|_| look().or_else(|| { thread::sleep(Duration::from_millis(20)); None })).unwrap_or_else(|| panic!("no {what}"))
}

fn number(path: &Path) -> Option<Pid> { Pid::from_raw(fs::read_to_string(path).ok()?.strip_suffix('\n')?.parse().ok()?) }
fn supervisor(job: &Path) -> Option<Pid> { Pid::from_raw(i32::from_le_bytes(*fs::read(job.join("claim")).ok()?.first_chunk()?)) }
fn gone(id: Pid) -> Option<()> { test_kill_process(id).is_err().then_some(()) }

/// A command that closed what it inherited was called dead as soon as its supervisor was killed, and no stop reached it.
#[test]
fn one_that_closed_all_lives_while_its_leader_does() {
  let folder = place("closed");
  let job = made(&folder, "for n in {3..255}; do eval \"exec $n>&-\"; done; echo $$ > new; mv new began; while :; do sleep 600; done", |_| {});
  let waits = thread::spawn({ let job = job.clone(); move || ran(&job) });
  let leader = until("command", || number(&folder.join("began")));
  let first = supervisor(&job).unwrap();
  kill_process(first, Signal::KILL).unwrap();
  until("second supervisor", || supervisor(&job).filter(|now| *now != first));
  job::stop(&job).unwrap();
  assert_eq!(waits.join().unwrap().how, How::Stopped, "a stop after its supervisor was killed");
  until("end of the command", || gone(leader));
  fs::remove_dir_all(folder).unwrap();
}

/// After a restart of the machine the number of a command can belong to a stranger, who was then waited for and ended. A kill can come before
/// the birth stands beside the number, and then the birth of the stranger was written there.
#[test]
fn a_stranger_with_its_number_is_left_alone() {
  let mut stranger = Command::new("sleep").arg("600").process_group(0).spawn().unwrap();
  for born in [&1_u64.to_le_bytes()[..], &[]] {
    let folder = place("stranger");
    let job = made(&folder, "true", |spec| spec.timeout = Some(0.1));
    fs::write(job.join("claim"), [&1_u32.to_le_bytes()[..], &stranger.id().to_le_bytes(), born].concat()).unwrap();
    let end = ran(&job);
    assert_eq!((end.how, end.left), (How::Lost, false), "with the birth {born:?}");
    assert!(stranger.try_wait().unwrap().is_none(), "the stranger was ended, with the birth {born:?}");
    fs::remove_dir_all(folder).unwrap();
  }
  stranger.kill().unwrap();
  stranger.wait().unwrap();
}

/// One command took all the memory of a machine, which then went down. Most of it was held by programs that had left its process group.
#[test]
fn what_it_started_elsewhere_counts_and_ends_with_it() {
  let folder = place("memory");
  let holds = "import os, time; all = bytearray(os.urandom(1 << 20) * 300); open('new', 'w').write(f'{os.getpid()}\\n'); os.rename('new', 'holds'); time.sleep(600)";
  fs::write(folder.join("holds.py"), holds).unwrap();
  // The holder is born in the other group, so no look ever finds it in that of the command. The first look finds it under another name.
  let leaves = "import os, subprocess; os.setsid(); subprocess.run(['bash', '-c', 'sleep 1.5; exec python3 holds.py'])";
  let job = made(&folder, &format!("python3 -c \"{leaves}\" & sleep 600"), |spec| spec.memory = Some(0.002));
  let end = ran(&job);
  let said = job::output(&job.join("out")).text;
  assert_eq!(end.how, How::Memory, "{said}");
  assert!(said.trim_end().lines().last().unwrap().contains("ython"), "it names the largest: {said}");
  if let Some(holder) = number(&folder.join("holds")) {
    until("end of the holder", || gone(holder));
  }
  fs::remove_dir_all(folder).unwrap();
}

/// A process that was born as KILL went to its group got none, and ran on after the end of its command.
#[test]
fn what_is_born_at_the_end_of_a_command_ends_too() {
  let folder = place("births");
  let births = "trap '' TERM; for n in 1 2 3; do while :; do sleep 2 & sleep 0.01; done & done; wait";
  let ends: Vec<_> = (0..8).map(|n| {
    let own = folder.join(n.to_string());
    fs::create_dir(&own).unwrap();
    let job = made(&own, births, |spec| spec.timeout = Some(0.1));
    thread::spawn(move || (ran(&job), fs::read(job.join("claim")).unwrap()))
  }).collect();
  for one in ends {
    let (end, claim) = one.join().unwrap();
    let group = Pid::from_raw(i32::from_le_bytes(claim[4..8].try_into().unwrap())).unwrap();
    assert_eq!((end.how, end.left), (How::Late, false));
    assert!(test_kill_process_group(group).is_err(), "a part of it runs on");
  }
  fs::remove_dir_all(folder).unwrap();
}

/// The same outside of the group: who was born as all of a command was ended for its memory held that memory on.
#[test]
fn what_is_born_elsewhere_while_memory_is_freed_ends_too() {
  let folder = place("elsewhere");
  let births = "import os, sys, time\nos.setsid()\nwhile True:\n  if not os.fork(): os.execvp('sleep', ['sleep', sys.argv[1]])\n  time.sleep(0.02)";
  fs::write(folder.join("births.py"), births).unwrap();
  let mark = format!("20.{}", process::id());
  let holds = "all=$(head -c 200000000 /dev/zero | tr '\\0' x)";
  let job = made(&folder, &format!("for n in 1 2 3 4 5 6 7 8; do python3 births.py {mark} & done; sleep 1.5; {holds}; sleep 600"), |spec| spec.memory = Some(0.004));
  let end = ran(&job);
  assert_eq!(end.how, How::Memory, "{}", job::output(&job.join("out")).text);
  let living = Command::new("pgrep").args(["-f", &mark]).output().unwrap();
  assert_eq!(String::from_utf8_lossy(&living.stdout), "", "these run on");
  fs::remove_dir_all(folder).unwrap();
}

/// Each stop made the loop of its session wait for the disk, and for whoever wrote in that folder.
#[test]
fn a_stop_waits_for_nobody() {
  let folder = place("quick");
  let job = made(&folder, "touch ran", |_| {});
  let turn = fs::File::open(&job).unwrap();
  turn.lock().unwrap();
  let (tells, told) = mpsc::channel();
  thread::spawn({ let job = job.clone(); move || tells.send(job::stop(&job)) });
  told.recv_timeout(Duration::from_secs(20)).expect("it waits for the turn in its folder").unwrap();
  drop(turn);
  assert_eq!(ran(&job).how, How::Stopped);
  job::stop(&folder.join("jobs/none")).unwrap();
  assert!(!folder.join("ran").exists() && !folder.join("jobs/none").exists());
  fs::remove_dir_all(folder).unwrap();
}

/// Two in a hundred commands were said to go on after their end, since the system had not yet let go of what the last process held.
#[test]
fn what_ends_right_after_a_command_is_not_left() {
  let folder = place("left");
  let job = made(&folder, "sleep 0.1 &", |_| {});
  let end = ran(&job);
  assert_eq!((end.how, end.left), (How::Ended, false), "a part that ends at once is told as one that goes on");
  fs::remove_dir_all(folder).unwrap();
}

/// A server that a command had begun behind an `&` had no bound any more once that command ended.
#[test]
fn what_a_command_leaves_running_stays_under_its_bounds() {
  let folder = place("leaves");
  let grows = "import os, time; time.sleep(2); all = bytearray(os.urandom(1 << 20) * 300); time.sleep(600)";
  fs::write(folder.join("grows.py"), grows).unwrap();
  let job = made(&folder, "python3 grows.py & echo $! > began", |spec| spec.memory = Some(0.002));
  let end = ran(&job);
  assert_eq!((end.how, end.left), (How::Ended, true));
  let server = number(&folder.join("began")).unwrap();
  assert!(gone(server).is_none(), "the server ended with its command");
  until("end of the server", || gone(server));
  let said = until("word of why", || Some(job::output(&job.join("out")).text).filter(|said| said.contains("of memory")));
  assert!(said.contains("ython"), "it names the largest: {said}");
  fs::remove_dir_all(folder).unwrap();
}

/// A command that a guard of the memory had stopped for a while ended at its timeout as soon as it went on, also by a second supervisor.
#[test]
fn the_time_of_a_command_stands_still_while_it_is_held() {
  let folder = place("held");
  let job = made(&folder, "echo $$ > new; mv new began; exec sleep 600", |spec| spec.timeout = Some(0.5));
  fs::write(job.join("held"), "").unwrap();
  let waits = thread::spawn({ let job = job.clone(); move || ran(&job) });
  let leader = until("command", || number(&folder.join("began")));
  let stood = |since: Duration| until("time that stood still", || {
    let of = |path: PathBuf| fs::metadata(path).unwrap().modified().unwrap();
    of(job.join("alive")).duration_since(of(folder.join("began"))).ok().filter(|now| *now > since + Duration::from_secs(1))
  });
  let before = stood(Duration::ZERO);
  let first = supervisor(&job).unwrap();
  kill_process(first, Signal::KILL).unwrap();
  until("second supervisor", || supervisor(&job).filter(|now| *now != first));
  stood(before);
  assert!(gone(leader).is_none(), "it ended while it was held");
  fs::remove_file(job.join("held")).unwrap();
  assert_eq!(waits.join().unwrap().how, How::Late, "its time never went on");
  fs::remove_dir_all(folder).unwrap();
}

/// A stop of all said that all had ended when each supervisor of a job had died, and it took what a kill left half made or half removed for a job.
#[test]
fn a_stop_of_all_is_told_only_when_each_ended() {
  let folder = place("all");
  let job = made(&folder, "touch ran", |_| {});
  let jobs = folder.join("jobs");
  for (name, file) in [("two.new", "job.json"), ("three", "claim")] {
    fs::create_dir(jobs.join(name)).unwrap();
    fs::File::create(jobs.join(name).join(file)).unwrap().write_all(b"half").unwrap();
  }
  let why = job::stop_all(&jobs, &Supervisor("false".into())).unwrap_err().to_string();
  assert!(why.contains("jobs/one") && why.contains("5 supervisors"), "{why}");
  job::stop_all(&jobs, &own()).unwrap();
  assert_eq!(ran(&job).how, How::Stopped);
  assert!(!folder.join("ran").exists(), "it ran after its stop");
  fs::remove_dir_all(folder).unwrap();
}

/// A command whose input could not be read ran with none, as if nothing had been given.
#[test]
fn an_input_that_cannot_be_read_is_told() {
  let folder = place("input");
  let job = made(&folder, "cat", |_| {});
  fs::write(job.join("stdin"), "words").unwrap();
  fs::set_permissions(job.join("stdin"), fs::Permissions::from_mode(0o000)).unwrap();
  let end = ran(&job);
  assert_eq!((end.how, end.code.get()), (How::Failed, 127));
  fs::remove_dir_all(folder).unwrap();
}

/// A second look cleared what the thread of the first one still deleted, made its lock anew in there, and wrote 29,000 lines of a folder that stays.
#[test]
fn folders_that_several_threads_clear_go_with_no_fault() {
  let folder = place("cleared");
  let jobs: Vec<PathBuf> = (0..200).map(|n| folder.join(format!("jobs/bash{n}"))).collect();
  let spec = Spec { program: Vec::new(), cwd: folder.clone(), env: Vec::new(), timeout: None, memory: None, apart: false };
  let files: Vec<String> = (0..20).map(|n| format!("file{n}")).collect();
  let files: Vec<(&str, &[u8])> = files.iter().map(|name| (name.as_str(), b"text".as_slice())).collect();
  for job in &jobs {
    job::make(job, &spec, &files).unwrap();
  }
  let faults: Vec<String> = thread::scope(|all| {
    let threads = [(); 4].map(|()| all.spawn(|| jobs.iter().filter_map(|job| job::clear(job).err().map(|why| why.to_string())).collect::<Vec<_>>()));
    threads.into_iter().flat_map(|one| one.join().unwrap()).collect()
  });
  assert!(faults.is_empty(), "{} faults, first {:?}", faults.len(), faults.first());
  assert_eq!(fs::read_dir(folder.join("jobs")).unwrap().count(), 0, "folders that stay");
  fs::remove_dir_all(folder).unwrap();
}
