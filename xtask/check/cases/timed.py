NEEDS = ["schedule"]

def timed(s):
  """Nothing in furb began work at a time of day: an agent had to hold a program that slept. A job comes once at its time, also when the daemon was killed before it, and a def that finds nothing asks no model."""
  at = lambda seconds: time.strftime("%H:%M:%S", time.localtime(time.time() + seconds))
  reads = lambda *words: any(t[0] == "schedule" and all(word in t[1] for word in words) for r in s.said("reply") for t in r[-1])
  got = s.answer(s.ask("a", f"answer(await schedule('look around', at='{at(3)}'))"))
  law(got.startswith("job1, once, next "), "the job is told as", got)
  s.until("the first run", 30, lambda: reads("job1, once: look around"))
  got = s.answer(s.ask("b", f"""runs = []
def looks(): runs.append(1)
await schedule(looks, every='2s')
answer(await schedule('after the kill', at='{at(4)}'))"""))
  law(got.startswith("job3, once, next "), "the job is told as", got)
  s.end(); time.sleep(5); s.begin_again()
  s.until("the run that was missed", 30, lambda: reads("job3, once", "after the kill"))
  law(s.answer(s.ask("c", "answer(len(runs) > 0 and [*me.schedule['jobs']])")) == ["job2"], "after the kill stand", s.said("answer"))
  asked = len(s.said("reply")); s.answer(s.ask("d", "was = len(runs); await asyncio.sleep(4.5); answer(len(runs) - was)"))
  law(s.said("answer")[-1][-1] in (2, 3), "a def of every 2 s ran in 5 s", s.said("answer")[-1])
  law(s.answer(s.ask("e", "answer([sum(f'job{n}, once' in t[1] for t in history if t[0] == 'schedule') for n in (1, 3)])")) == [1, 1], "a job came more than once", s.said("answer")[-1])
  law(not any("begins" in one[-1] for one in s.said("say")), "people read what an agent set for its own work", s.said("say"))
  law(len(s.said("reply")) <= asked + 1, "a def that finds nothing asks a model", len(s.said("reply")) - asked)
