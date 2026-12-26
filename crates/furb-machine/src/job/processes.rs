//! What the system tells of processes and of its memory.

use crate::base::opened;
use rustix::process::{Pid, Signal, getpgid, getpid, kill_process};
use std::{fs::File, io, os::unix::fs::FileExt as _, path::Path, sync::{OnceLock, mpsc}, thread, time::{Duration, Instant}};
use system::{all, held, machine, process};

/// A process as the system shows it while it lives. Its number goes to another one later, but never with the same birth.
struct Process {
  id: Pid,
  parent: i32,
  group: i32,
  born: u64,
  name: String,
}

/// The process that leads the group of a command, as the claim names it. A birth of 0 is one that nobody could tell.
#[derive(Clone, Copy)]
pub(crate) struct Leader {
  pub(crate) id: Pid,
  pub(crate) born: u64,
}

impl Leader {
  pub(crate) fn of(id: Pid) -> Self { Self { id, born: process(id).map_or(0, |one| one.born) } }

  /// The one whose id stands in a file at `place`, with its birth behind it, or nothing as long as nobody wrote it.
  pub(crate) fn read(file: &File, place: u64) -> Option<Self> {
    let (mut id, mut born) = ([0; 4], [0; 8]);
    file.read_exact_at(&mut id, place).ok()?;
    // After a kill a claim can end before the birth.
    let born = file.read_exact_at(&mut born, place + 4).map_or(0, |()| u64::from_le_bytes(born));
    Some(Self { id: Pid::from_raw(i32::from_le_bytes(id))?, born })
  }

  /// Whether the one that a file names at `place` lives, by its birth.
  pub(crate) fn stands(path: &Path, place: u64) -> bool { File::open(path).ok().and_then(|file| Self::read(&file, place)).is_some_and(|one| one.born != 0 && one.lives()) }

  /// Whether the process that has this number now is another one.
  pub(crate) fn replaced(self) -> bool { self.born != 0 && process(self.id).is_some_and(|now| now.born != self.born) }

  pub(crate) fn lives(self) -> bool {
    // macOS tells the birth of no process of another user, such as one by `sudo`, but its group.
    let there = process(self.id).is_some() || cfg!(target_os = "macos") && getpgid(Some(self.id)) == Ok(self.id);
    there && !self.replaced()
  }
}

pub(crate) fn children() -> impl Iterator<Item = Pid> { all().into_iter().filter(|one| one.parent == getpid().as_raw_pid()).map(|one| one.id) }

pub(crate) fn sign(lock: &File) -> io::Result<()> {
  let own = Leader::of(getpid());
  let mut words = [0; 12];
  words[..4].copy_from_slice(&own.id.as_raw_pid().to_le_bytes());
  words[4..].copy_from_slice(&own.born.to_le_bytes());
  // In its place, since the lock is on this open file.
  lock.write_all_at(&words, 0)
}

/// The process that signed this file last, when it lives and is another one than this.
pub(crate) fn signer(file: &File) -> Option<Leader> {
  // The number can be that of a stranger since, so its birth tells.
  Leader::read(file, 0).filter(|one| one.born != 0 && one.id != getpid() && process(one.id).is_some_and(|now| now.born == one.born))
}

pub(crate) fn takes(path: &Path, within: Duration) -> io::Result<Option<(File, bool)>> {
  let (file, until) = (opened(path)?, Instant::now() + within);
  let (row, (says, hears)) = (file.try_clone()?, mpsc::channel());
  thread::Builder::new().name("lock".to_owned()).spawn(move || says.send(row.lock()))?;
  let (mut has, mut ended) = (false, false);
  loop {
    let holder = signer(&file);
    if has && holder.is_none() {
      return Ok(Some((file, ended)));
    }
    if Instant::now() > until {
      return Ok(None);
    }
    ended |= holder.is_some_and(|one| kill_process(one.id, Signal::KILL).is_ok());
    if has {
      thread::sleep(Duration::from_millis(20));
    } else if let Ok(got) = hears.recv_timeout(Duration::from_millis(20)) {
      got?;
      has = true;
    }
  }
}

/// So many looks at most find all of a command that starts processes while it is halted, and so many in a row that found nothing new end them.
const HALTS: u8 = 200;
const QUIET: u8 = 20;

/// What a command holds at one look, each of its processes in the order of [`Kin`], and the memory of the machine.
pub(crate) struct Weight {
  holds: Vec<u64>,
  pub(crate) sum: u64,
  pub(crate) all: u64,
  short: bool,
}

/// All that a command started, by what each look found. One that left the group and lost its parent stays known.
#[derive(Default)]
pub(crate) struct Kin(Vec<Process>);

impl Kin {
  /// Looks for all of it anew, and says whether it found one more.
  fn look(&mut self, leader: Leader) -> bool {
    // Each look takes the name anew, since a process that begins another program keeps its number and its birth.
    let (known, mut others): (Vec<_>, Vec<_>) = all().into_iter().partition(|now| self.0.iter().any(|one| (now.id, now.born) == (one.id, one.born)));
    self.0 = known;
    let had = self.0.len();
    loop {
      let ours = |one: &mut Process| one.group == leader.id.as_raw_pid() || self.0.iter().any(|known| known.id.as_raw_pid() == one.parent);
      let more: Vec<Process> = others.extract_if(.., ours).collect();
      if more.is_empty() {
        return self.0.len() > had;
      }
      self.0.extend(more);
    }
  }

  /// How many got the signal. One that is gone, or that belongs to another user, is no reason to spare the others.
  fn signal(&self, signal: Signal) -> usize { self.0.iter().filter(|one| kill_process(one.id, signal).is_ok()).count() }

  /// Halts all of it. One that copies itself halts only behind that call, and on a busy machine its child came after a look that had found nobody new: so many
  /// looks in a row must find none. It ends at once when it is `over`.
  fn halt(&mut self, leader: Leader, over: impl Fn() -> bool) {
    let mut quiet = 0;
    for _ in 0..HALTS {
      self.signal(Signal::STOP);
      if over() {
        break;
      }
      quiet = if self.look(leader) { 0 } else { quiet + 1 };
      if quiet == QUIET {
        break;
      }
      thread::sleep(Duration::from_millis(20));
    }
  }

  /// Halts all that a command started while it is `held`, or lets it go on. Several can do this at once for one command, as when somebody pauses and resumes it
  /// within a moment: each asks again behind its last signal, so the last signal of all is the right one.
  pub(crate) fn settle(leader: Leader, held: impl Fn() -> bool) {
    let mut kin = Self::default();
    kin.look(leader);
    loop {
      let on = held();
      if on { kin.halt(leader, || !held()); } else { kin.signal(Signal::CONT); }
      if held() == on {
        return;
      }
    }
  }

  /// Looks for all of it anew, and at what it holds.
  pub(crate) fn weigh(&mut self, leader: Leader) -> Option<Weight> {
    self.look(leader);
    let holds: Vec<u64> = self.0.iter().map(|one| held(one.id)).collect();
    let (all, short) = machine()?;
    Some(Weight { sum: holds.iter().sum(), holds, all, short })
  }

  /// Ends all of it when it holds more than `share` of the memory of the machine, or than a third of that while the machine is short of it.
  /// It gives what was too much, in words.
  pub(crate) fn bound(&mut self, leader: Leader, Weight { holds, sum, all, short }: &Weight, share: f64) -> Option<String> {
    let (sum, all, short) = (gb(*sum), *all, *short);
    let (part, why) = if short { (3.0, " while the machine is critically short of it") } else { (1.0, "") };
    let most = gb(all) * share / part;
    if sum <= most {
      return None;
    }
    let largest = holds.iter().zip(&self.0).max_by_key(|(holds, _)| **holds).map(|(holds, one)| format!("{} with {:.1} GB", one.name, gb(*holds)))?;
    // Each is halted first, so none is gone that would tell whose child one is.
    self.halt(leader, || false);
    let ended = self.signal(Signal::KILL);
    Some(format!(
      "furb ended this command, {ended} of its {} processes: with all that it started it held {sum:.1} GB of memory, and it may hold {most:.1} GB of the \
       {:.1} GB of this machine{why}. The largest was {largest}.", self.0.len(), gb(all),
    ))
  }
}

#[expect(clippy::cast_precision_loss, clippy::cast_possible_truncation, clippy::cast_sign_loss, reason = "no bound is so sharp, and one that is too large or below zero ends at the last number that there is")]
pub(crate) fn share(of: f64) -> u64 {
  static ALL: OnceLock<u64> = OnceLock::new();
  (*ALL.get_or_init(|| machine().map_or(u64::MAX, |(all, _)| all)) as f64 * of) as u64
}

#[expect(clippy::cast_precision_loss, reason = "a person reads one digit of it, and no bound is so sharp")]
pub(crate) fn gb(bytes: u64) -> f64 { bytes as f64 / 1e9 }

#[cfg(target_os = "macos")]
mod system {
  use super::Process;
  use rustix::process::Pid;
  use std::{ffi::CStr, mem::{size_of, zeroed}, ptr::null_mut};

  /// The level of `kern.memorystatus_vm_pressure_level` at which macOS begins to end programs.
  const CRITICAL: u64 = 4;

  #[expect(unsafe_code, reason = "no safe call tells the birth, the parent and the group of another process, and `ps` takes 20 ms")]
  pub(super) fn process(id: Pid) -> Option<Process> {
    let size = i32::try_from(size_of::<libc::proc_bsdinfo>()).ok()?;
    // SAFETY: it holds numbers alone, and each of them may be zero.
    let mut one: libc::proc_bsdinfo = unsafe { zeroed() };
    // SAFETY: the system writes at most `size` bytes into it, which is its size, and keeps no pointer.
    let got = unsafe { libc::proc_pidinfo(id.as_raw_pid(), libc::PROC_PIDTBSDINFO, 0, (&raw mut one).cast(), size) };
    let name = one.pbi_comm.iter().take_while(|sign| **sign != 0).map(|sign| char::from(sign.cast_unsigned())).collect();
    let born = one.pbi_start_tvsec * 1_000_000 + one.pbi_start_tvusec;
    (got == size).then_some(Process { id, parent: one.pbi_ppid.cast_signed(), group: one.pbi_pgid.cast_signed(), born, name })
  }

  pub(super) fn all() -> Vec<Process> {
    // Room for each process that macOS permits by itself. One more would only be missed until the next look.
    let mut ids = vec![0_i32; 16 << 10];
    let size = i32::try_from(size_of_val(&*ids)).unwrap_or(0);
    #[expect(unsafe_code, reason = "no safe call lists the processes")]
    // SAFETY: the system writes at most `size` bytes into the list, which is its size, and keeps no pointer.
    let count = unsafe { libc::proc_listallpids(ids.as_mut_ptr().cast(), size) };
    ids.iter().take(usize::try_from(count).unwrap_or(0)).filter_map(|id| process(Pid::from_raw(*id)?)).collect()
  }

  /// The memory that would come back with its end, also what the system pressed together or wrote to the disk.
  #[expect(unsafe_code, reason = "no safe call tells the memory of another process")]
  pub(super) fn held(id: Pid) -> u64 {
    // SAFETY: it holds numbers alone, and each of them may be zero.
    let mut one: libc::rusage_info_v0 = unsafe { zeroed() };
    // SAFETY: with `RUSAGE_INFO_V0` the system writes this struct and nothing behind it, and keeps no pointer.
    let got = unsafe { libc::proc_pid_rusage(id.as_raw_pid(), libc::RUSAGE_INFO_V0, (&raw mut one).cast()) };
    if got == 0 { one.ri_phys_footprint } else { 0 }
  }

  fn number(name: &CStr) -> Option<u64> {
    let (mut value, mut size) = (0_u64, size_of::<u64>());
    #[expect(unsafe_code, reason = "no safe call reads a value of the system")]
    // SAFETY: the name ends with a zero. The system writes at most `size` bytes into the number, and refuses a value that is larger.
    let got = unsafe { libc::sysctlbyname(name.as_ptr(), (&raw mut value).cast(), &raw mut size, null_mut(), 0) };
    (got == 0).then_some(value)
  }

  /// The memory of the machine, and whether it is critically short of it.
  pub(super) fn machine() -> Option<(u64, bool)> {
    Some((number(c"hw.memsize")?, number(c"kern.memorystatus_vm_pressure_level") == Some(CRITICAL)))
  }
}

#[cfg(target_os = "linux")]
mod system {
  use super::Process;
  use rustix::process::Pid;
  use std::{fs, sync::OnceLock};

  /// What tells this start of the machine from each other one. Linux counts a birth from there, so after a restart a stranger can have the number and the birth of a command of before.
  fn start() -> u64 {
    static START: OnceLock<u64> = OnceLock::new();
    *START.get_or_init(|| fs::read_to_string("/proc/sys/kernel/random/boot_id").ok().and_then(|id| u64::from_str_radix(id.get(..8)?, 16).ok()).unwrap_or(0) << 32)
  }

  pub(super) fn process(id: Pid) -> Option<Process> {
    let bytes = fs::read(format!("/proc/{}/stat", id.as_raw_pid())).ok()?;
    let text = String::from_utf8_lossy(&bytes);
    // The name stands in brackets and can hold any sign, also a bracket.
    let (head, rest) = text.rsplit_once(") ")?;
    let mut rest = rest.split(' ');
    // One that ended and that nobody asked for its end still stands there.
    let lives = !matches!(rest.next()?, "Z" | "X");
    let (parent, group) = (rest.next()?.parse().ok()?, rest.next()?.parse().ok()?);
    let born = start() ^ rest.nth(16)?.parse::<u64>().ok()?;
    lives.then(|| Process { id, parent, group, born, name: head.split_once('(').map_or("", |(_, name)| name).to_owned() })
  }

  pub(super) fn all() -> Vec<Process> {
    let names = fs::read_dir("/proc").into_iter().flatten().filter_map(|one| one.ok()?.file_name().to_str()?.parse().ok());
    names.filter_map(|id| process(Pid::from_raw(id)?)).collect()
  }

  /// The sum of the lines of a file that begin with one of these names, in bytes. The system counts them in kB.
  fn sum(path: &str, names: &[&str]) -> Option<u64> {
    let text = fs::read_to_string(path).ok()?;
    Some(text.lines().filter_map(|line| line.split_once(':')).filter(|(name, _)| names.contains(name)).filter_map(|(_, rest)| rest.trim().strip_suffix(" kB")?.parse::<u64>().ok()).sum::<u64>() << 10)
  }

  /// What it holds alone, with its part of what it shares: the copies of one server share most of theirs.
  pub(super) fn held(id: Pid) -> u64 { sum(&format!("/proc/{}/smaps_rollup", id.as_raw_pid()), &["Pss", "SwapPss"]).unwrap_or(0) }

  /// The memory of the machine, or of the container that has less, and whether it is critically short of it.
  pub(super) fn machine() -> Option<(u64, bool)> {
    let [all, free] = ["MemTotal", "MemAvailable"].map(|name| sum("/proc/meminfo", &[name]));
    let most = fs::read_to_string("/sys/fs/cgroup/memory.max").ok().and_then(|most| most.trim().parse().ok());
    Some((all?.min(most.unwrap_or(u64::MAX)), free? < all? / 20))
  }
}

#[cfg(all(test, target_os = "linux"))]
#[expect(clippy::unwrap_used, reason = "a test ends at the first thing that is not so")]
mod tests {
  use super::Leader;
  use rustix::process::getpid;
  use std::fs;

  #[test]
  fn a_process_with_the_birth_of_another_start_of_the_machine_is_a_stranger() {
    let own = Leader::of(getpid());
    let since_start: u64 = fs::read_to_string("/proc/self/stat").unwrap().rsplit_once(") ").unwrap().1.split(' ').nth(19).unwrap().parse().unwrap();
    assert!(own.lives());
    assert!(!Leader { born: since_start, ..own }.lives());
  }
}
