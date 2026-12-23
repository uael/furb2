# Skills: a craft or a procedure that several folders need

Load the skill `model-text` before you write one, and `lessons` to find where a line belongs: what one folder alone needs goes into its `AGENTS.md`.

- One `SKILL.md` in each folder, with the programs that it names beside it. A second text is loaded by nobody.
- The description is all that an agent reads before it decides: "Use before …", in the words of a task. All of them together cost each agent at its start, so 60 tokens at most.
- `python3 -B check/skills.py` names each path, program, option and skill in these texts that is gone.
- This repository is written for strangers: no name, account, path of a machine or word of a person.
