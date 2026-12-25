//! The contract of `furb_log`, played from outside: what a provider, a disk or a going back makes of the log of an agent.
#![cfg(test)]

use furb_log::{Birth, Call, Event, Log, Memory, PAGE, Rest, Step};
use memmap2::MmapMut;
use std::{env, fs, os::unix::fs::{FileExt as _, PermissionsExt as _, symlink}, path::PathBuf, process};

/// The log of a new agent in an empty folder of this test.
fn born(name: &str) -> PathBuf {
  let place = env::temp_dir().join(format!("furb-log-{}-{name}", process::id()));
  if place.exists() {
    fs::remove_dir_all(&place).unwrap();
  }
  fs::create_dir_all(&place).unwrap();
  let path = place.join("log");
  // Texts so long that they fill whole pages of the file.
  Log::begin(&path, Birth { made: "made", first: r#"["created","a","m",{}]"#, source: "" }, "base", &"x".repeat(200_000)).unwrap();
  path
}

/// Keeps an event with its calls, and gives the names of those that are open.
fn hears(log: &mut Log, row: i64, (key, said): (Option<&str>, &str), calls: &[&str]) -> Vec<String> {
  let event = Event { key: key.map(str::to_owned), said: said.to_owned(), settles: key.and_then(|key| key.strip_prefix("done ")).map(str::to_owned).into_iter().collect(), ..Event::default() };
  let calls = calls.iter().map(|said| Call { said, line: None });
  log.record(&Step { event, row, at: 1.0 }, calls, Rest { waits: "{}", clock: None }).unwrap().into_iter().map(|open| open.name).collect()
}

/// A provider told its price as an object. The log took no such reply, so its session ended, and ended again at each start.
#[test]
fn a_reply_is_kept_whatever_its_provider_says_of_the_cost() {
  let mut log = Log::open(&born("spent")).unwrap();
  let odd = ["7.5", "\"7\"", "\"many\"", "null", "{}", "{\"total_cost\":0.2}", "[]", "[1]", "-1", "-7.5", "1e300", "1e308", "18446744073709551615", "9223372036854775807", "9223372036854775807"];
  let costs = odd.iter().flat_map(|odd| ["read", "written", "new", "out", "usd", "plan", "who"].map(|name| format!("{{\"{name}\":{odd}}}")));
  let mut row = 1;
  for cost in costs.chain(["7", "null", "[1]"].map(str::to_owned)).chain([r#"{"read":3,"out":2,"usd":0.5,"plan":true,"who":"ada"}"#.to_owned()]) {
    let [name] = &*hears(&mut log, row, (None, r#"["message","@ada","","","hi"]"#), &[r#"["reply","room","m",0,[]]"#]) else { panic!("no reply is open") };
    let said = format!(r#"["done","{name}",["pass",3,{cost}],null]"#);
    if row % 4 == 1 { log.stop(name, &said).unwrap(); } else { hears(&mut log, row + 2, (Some(&format!("done {name}")), &said), &[]); }
    assert!(log.open_calls().unwrap().is_empty(), "the reply that cost {cost} never ended");
    row += 3;
  }
  assert!(serde_json::from_str::<serde_json::Value>(&log.works().unwrap()).is_ok(), "{}", log.works().unwrap());
  let spent = log.about().unwrap()["spent"].take();
  assert_eq!(spent["m as ada"], serde_json::json!({"replies": 1, "read": 3, "written": 0, "new": 0, "out": 2, "usd": 0.5, "priced": 1, "plan": 1}));
  assert!(["read", "written", "new", "out"].iter().all(|what| spent["m"][what] == 7), "what is no number counts, or one is lost: {spent}");
}

/// The file under a part of the memory was gone, and the save said that all is well. No later one was whole either, so a start played all of the past.
#[test]
fn a_part_of_a_memory_with_nothing_under_it_is_no_save() {
  let log = born("memory");
  let memory = |places: Vec<usize>, bytes: usize| Memory { row: 1, at: 1.0, by: "one".to_owned(), size: 2 * PAGE, sum: [0, 0], places, bytes: MmapMut::map_anon(bytes).unwrap() };
  assert!(memory(vec![1], PAGE).save(&log).is_err(), "a part was saved over nothing");
  assert!(memory(vec![0, 1], PAGE).save(&log).is_err(), "a page with no bytes was saved");
  memory(vec![0, 1], 2 * PAGE).save(&log).unwrap();
  memory(vec![1], PAGE).save(&log).unwrap();
}

/// The first commit after the last ones had come into the log waited for the whole disk, a third of the time of a loop with 300 agents.
#[test]
fn no_commit_begins_the_file_of_the_last_ones_anew() {
  let path = born("folded");
  let mut log = Log::open(&path).unwrap();
  // Its head changes only as it begins anew, and that write alone waits for the disk.
  let head = || fs::read(path.with_file_name("log-wal")).unwrap()[..32].to_vec();
  let text = format!(r#"["message","@ada","","","{}"]"#, "x".repeat(300_000));
  hears(&mut log, 1, (None, &text), &[]);
  let first = head();
  Log::sync(&path).unwrap();
  Log::fold(&path).unwrap();
  let folded = head();
  assert_ne!(first, folded, "the next commit has to begin the file anew");
  hears(&mut log, 2, (None, r#"["message","@ada","","","hi"]"#), &[]);
  assert_eq!(folded, head());
  assert!(Log::prove(&log.spare(1000.0).unwrap().unwrap()).unwrap().is_none());
}

/// The folder of the spares could not be read, which counted as none, so a session began anew beside a good spare.
#[test]
fn spares_that_nobody_can_read_are_not_taken_for_none() {
  let path = born("unread");
  let mut log = Log::open(&path).unwrap();
  hears(&mut log, 1, (Some("@ada 1"), r#"["message","@ada","","","hi"]"#), &[]);
  assert!(Log::prove(&log.spare(1000.0).unwrap().unwrap()).unwrap().is_none());
  drop(log);
  fs::remove_file(&path).unwrap();
  let (spares, away) = (path.with_file_name("spares"), path.with_file_name("away"));
  fs::rename(&spares, &away).unwrap();
  symlink(&spares, &spares).unwrap(); // a link to itself, which the system refuses to read for everybody
  assert!(Log::stands(&path), "a log whose spares cannot be read counts as none, so a new one takes its place");
  let why = Log::open(&path).err().unwrap().to_string();
  assert!(why.contains(&*spares.to_string_lossy()) && !path.exists(), "{why}");
  fs::remove_file(&spares).unwrap();
  fs::rename(&away, &spares).unwrap();
  assert_eq!(Log::open(&path).unwrap().last().unwrap().0, 1, "it does not go on from its spare");
}

/// A log was damaged before its first spare. Each look at a copy found that, and nobody was told.
#[test]
fn a_damaged_log_is_told_also_when_no_spare_stands() {
  let path = born("alone");
  let mut log = Log::open(&path).unwrap();
  hears(&mut log, 1, (None, r#"["message","@ada","","","hi"]"#), &[]);
  let whole = fs::read(&path).unwrap();
  let page = whole.windows(PAGE).position(|part| part[96..] == [b'x'; PAGE - 96]).unwrap() / PAGE * PAGE;
  let harm = |text: &[u8]| fs::OpenOptions::new().write(true).open(&path).unwrap().write_all_at(text, page as u64).unwrap();
  harm(&[b'?'; PAGE]);
  let damage = Log::prove(&log.spare(1000.0).unwrap().unwrap()).unwrap().unwrap();
  assert!(!damage.spare && damage.why.contains(&*path.to_string_lossy()) && damage.why.contains("damaged"), "{damage:?}");
  harm(&whole[page..page + PAGE]);
  assert!(Log::prove(&log.spare(2000.0).unwrap().unwrap()).unwrap().is_none(), "a whole log is called damaged");
  harm(&[b'?'; PAGE]);
  assert!(Log::prove(&log.spare(3000.0).unwrap().unwrap()).unwrap().unwrap().spare, "it does not say that a whole spare stands");
}

/// A machine slept while a copy was read, and the next copy went into the same folder under it.
#[test]
fn no_copy_goes_where_one_is_still_read() {
  let mut log = Log::open(&born("slept")).unwrap();
  hears(&mut log, 1, (None, r#"["message","@ada","","","hi"]"#), &[]);
  let first = log.spare(1000.0).unwrap().unwrap();
  assert!(log.spare(9000.0).unwrap().is_none(), "the next copy took the place of one that is still read");
  assert!(Log::prove(&first).unwrap().is_none());
  drop(first);
  assert!(log.spare(9000.0).unwrap().is_some(), "no copy comes any more");
}

/// Each spare is read whole. At one pace for all, the 10 GB of logs of one machine kept its disk busy day and night.
#[test]
fn a_large_log_waits_longer_for_its_next_spare() {
  let path = born("large");
  let mut log = Log::open(&path).unwrap();
  hears(&mut log, 1, (None, r#"["message","@ada","","","hi"]"#), &[]);
  assert!(log.spare(10_000.0).unwrap().is_some());
  assert!(log.spare(10_700.0).unwrap().is_some(), "a small one waits longer than ten minutes");
  fs::File::options().append(true).open(&path).unwrap().set_len(100_000_000).unwrap();
  assert!(log.spare(11_600.0).unwrap().is_none(), "100 MB are read again after 15 minutes");
  assert!(log.spare(11_800.0).unwrap().is_some(), "100 MB are not read again after 18 minutes");
}

/// A kill came after a damaged log was set aside and before its spare was back. The agent then read of an empty file alone, and never of what was left.
#[test]
fn each_loss_that_nobody_heard_is_named() {
  let path = born("twice");
  let mut log = Log::open(&path).unwrap();
  hears(&mut log, 1, (None, r#"["message","@ada","","","hi"]"#), &[]);
  assert!(Log::prove(&log.spare(1000.0).unwrap().unwrap()).unwrap().is_none());
  drop(log);
  fs::rename(&path, path.with_file_name("log.damaged")).unwrap();
  Log::leave(&path).unwrap(); // as far as the first start came
  let mut log = Log::open(&path).unwrap();
  let event = log.lost().unwrap().unwrap();
  let left: Vec<PathBuf> = fs::read_dir(path.parent().unwrap()).unwrap().map(|one| one.unwrap().path()).filter(|one| one.to_string_lossy().contains("log.lost") && one.extension().is_some_and(|end| !end.to_string_lossy().contains('-'))).collect();
  assert!(left.len() == 2 && left.iter().all(|one| event.said.contains(&*one.to_string_lossy())), "{left:?} stand, and it reads {}", event.said);
  let row = 1 + log.gap().unwrap();
  hears(&mut log, row, (event.key.as_deref(), &event.said), &[]);
  assert!(log.lost().unwrap().is_none(), "it hears of a loss twice");
}

/// An agent went back, and somebody undid that. Who waited for its answer read that nobody works on it, and it had the folder of before.
#[test]
fn a_going_back_that_was_undone_left_nothing() {
  let mut log = Log::open(&born("undone")).unwrap();
  hears(&mut log, 1, (None, r#"["message","@ada","","","hi"]"#), &[r#"["bash","room","ls","",600,"/old"]"#]);
  hears(&mut log, 3, (None, r#"["ask","ask3","int","How many?",[],"@ada"]"#), &[r#"["bash","room","ls","",600,"/now"]"#]);
  let sees = |log: &Log| (log.left("ask3").unwrap(), log.works().unwrap().contains(r#""folder":"/now""#));
  assert_eq!(sees(&log), (false, true));
  hears(&mut log, 5, (None, r#"["back",3,"m",[],{}]"#), &[]);
  assert_eq!(sees(&log), (true, false));
  hears(&mut log, 6, (None, r#"["back",5,"m",[],{}]"#), &[]);
  assert_eq!(sees(&log), (false, true));
}

/// A copy took away each key of its source, so one fork of a log of 300 MB held its whole session for 4.3 s.
#[test]
fn a_copy_changes_as_little_after_a_long_past_as_after_a_short_one() {
  let changed = |rows: i64| {
    let path = born(&format!("past{rows}"));
    let mut log = Log::open(&path).unwrap();
    for row in 1..=rows {
      hears(&mut log, row, (Some(&format!("@ada {row}")), &format!(r#"["message","@ada","","","{}"]"#, "x".repeat(3000))), &[]);
    }
    let copy = path.with_file_name("copy");
    log.copy(&copy, Birth { made: "a.fork1", first: r#"["created","b","m",{}]"#, source: "a" }, None).unwrap();
    drop(log);
    let (from, to) = (fs::read(&path).unwrap(), fs::read(&copy).unwrap());
    (from.chunks(4096).count(), from.chunks(4096).zip(to.chunks(4096)).filter(|(one, other)| one != other).count())
  };
  let ((few, short), (many, long)) = (changed(8), changed(160));
  assert!(many > few + 100, "{many} pages against {few} prove nothing");
  assert!(long <= short + 2, "of {many} pages the copy changed {long}, and of {few} it changed {short}");
}

/// A copy took a question to it for one that its source had heard under the same key, and answered with the words of the source.
#[test]
fn a_copy_hears_each_key_of_its_source_as_a_new_one() {
  let path = born("keys");
  let birth = |made| Birth { made, first: r#"["created","b","m",{}]"#, source: "a" };
  let (at, said) = (|log: &Log, key: &str| log.place(key, |row, _| row).unwrap(), r#"["message","@ada","","","hi"]"#);
  let mut log = Log::open(&path).unwrap();
  hears(&mut log, 1, (Some("made"), r#"["created","a","m",{}]"#), &[r#"["bash","room","ls","",600,"/"]"#]);
  hears(&mut log, 3, (Some("done bash2"), r#"["done","bash2",[0,""],null]"#), &[]);
  hears(&mut log, 4, (Some("@ada one"), said), &[]);
  hears(&mut log, 5, (Some("@ada two"), said), &[]);
  let twin = path.with_file_name("twin");
  log.copy(&twin, birth("a.fork1"), Some(4)).unwrap();
  let mut copy = Log::open(&twin).unwrap();
  assert_eq!([at(&copy, "@ada one"), at(&copy, "@ada two"), at(&copy, "made"), at(&copy, "done bash2")], [None, None, None, Some(3)]);
  hears(&mut copy, 5, (Some("a.fork1"), r#"["created","b","m",{}]"#), &[]);
  hears(&mut copy, 6, (Some("@ada one"), said), &[]);
  hears(&mut log, 6, (Some("@ada three"), said), &[]);
  hears(&mut copy, 7, (Some("@ada three"), said), &[]);
  drop(copy);
  let copy = Log::open(&twin).unwrap();
  assert_eq!([at(&copy, "@ada one"), at(&copy, "@ada three"), at(&copy, "a.fork1")], [Some(6), Some(7), Some(5)], "the copy knows its own");
  assert_eq!([at(&log, "@ada one"), at(&log, "@ada three"), at(&log, "made")], [Some(4), Some(6), Some(1)], "its source keeps its own");
  let next = path.with_file_name("next");
  copy.copy(&next, birth("b.fork8"), None).unwrap();
  assert_eq!(at(&Log::open(&next).unwrap(), "@ada one"), None, "a copy of the copy holds a key of the copy");
}

/// A log was damaged where each start reads it, and no copy stood, so its session never opened again. A read that is refused is no damage.
#[test]
fn only_a_damaged_log_is_set_aside_and_what_is_left_of_it_is_named() {
  let path = born("aside");
  let whole = fs::read(&path).unwrap();
  let over = |text: &[u8]| fs::OpenOptions::new().write(true).truncate(true).open(&path).unwrap().write_all_at(text, 0).unwrap();
  assert!(!Log::set_aside(&path).unwrap() && Log::remains(&path).unwrap().is_empty(), "a whole log is set aside");
  over(b"the state of a window");
  assert!(!Log::set_aside(&path).unwrap() && path.exists(), "a file of another program is taken away with no spare to put there");
  let page = whole.windows(PAGE).position(|part| part[96..] == [b'x'; PAGE - 96]).unwrap() / PAGE * PAGE;
  let harmed: Vec<u8> = whole.iter().enumerate().map(|(at, byte)| if (page..page + PAGE).contains(&at) { b'?' } else { *byte }).collect();
  over(&harmed);
  fs::set_permissions(&path, fs::Permissions::from_mode(0o0)).unwrap();
  assert!(Log::set_aside(&path).is_err() && path.exists(), "a log that nobody may read is taken for a damaged one");
  fs::set_permissions(&path, fs::Permissions::from_mode(0o600)).unwrap();
  assert!(!Log::mend(&path).unwrap() && path.exists(), "an agent that can still go on lost its log with no spare");
  assert!(Log::set_aside(&path).unwrap() && !Log::stands(&path));
  let left = Log::remains(&path).unwrap();
  assert_eq!(left.iter().map(|one| fs::read(one).unwrap()).collect::<Vec<_>>(), [harmed], "{left:?}");
}
