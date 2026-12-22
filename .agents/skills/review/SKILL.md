---
name: review
description: Use when you review a diff or a design, or your own change before it lands.
---

# Review

Fix the revision. Read the request, the whole diff, and the callers of what it changes.
1. **Asked.** Each point of the request is there, and nothing more.
2. **Right.** At each change of state, try: the process dies here, this fails, this runs twice, two run at once, the input is empty, huge or of an older version.
3. **By class.** For each defect, name its class and the first step of the ladder in the skill `rust` that leaves it no place. Fix the class, not the case.
4. **Small.** What can go? Look for a second way to do one thing and a second home of one fact.

- For each removal, a test too, name what it guaranteed and what holds that now.
- When one rule needs a second fix, stop the fixes: its design is wrong.
- A finding has its place, the input that fails, the result, and the smallest fix. Run it or trace it. Else call it a suspect and name the missing check.
- Skip what a lint holds. Say what you did not read.
