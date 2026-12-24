def timed(s):
  """Nothing in furb began work at a time of day: an agent had to hold a program that slept. A job comes once at its time, also when the daemon was killed before it, and a def that finds nothing asks no model."""
  at = lambda seconds: time.strftime("%H:%M:%S", time.localtime(time.time() + seconds))
  heard = lambda word: [one for one in s.said("say") if word in one[-1]]
  got = s.answer(s.ask("a", f"answer(await schedule('look around', at='{at(3)}'))"))
  law(got.startswith("job1, once, next "), "the job is told as", got)
  s.until("the first run", 30, lambda: heard("job1 begins: look around"))
  s.until("a model reads it", 30, lambda: any("job1, once: look around" in t[1] for r in s.said("reply") for t in r[-1]))
  s.ask("b", f"""runs = []
def looks(): runs.append(1)
await schedule(looks, every='2s')
answer(await schedule('after the kill', at='{at(4)}'))""")
  s.until("two jobs", 30, lambda: heard("I set job3"))
  s.end(); time.sleep(5); s.begin_again()
  s.until("the run that was missed", 30, lambda: heard("job3 begins: after the kill"))
  law(s.answer(s.ask("c", "answer(len(runs) > 0 and [*me.schedule['jobs']])")) == ["job2"], "after the kill stand", s.said("answer"))
  asked = len(s.said("reply")); s.answer(s.ask("d", "was = len(runs); await asyncio.sleep(4.5); answer(len(runs) - was)"))
  law(s.said("answer")[-1][-1] in (2, 3), "a def of every 2 s ran in 5 s", s.said("answer")[-1])
  law(len(heard("job1 begins")) == 1 and len(heard("job3 begins")) == 1, "a job came more than once", s.said("say"))
  law(len(s.said("reply")) <= asked + 1, "a def that finds nothing asks a model", len(s.said("reply")) - asked)
