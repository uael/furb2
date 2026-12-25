---
name: where-it-stands
description: Use before you tell a person where the work on furb stands, whether something is in use, done or broken, or which landing turned a check red.
---

# Say where the work on furb stands

## Find what is true

- `python3 xtask/check/stories.py` shows what a person can do and what is left. Only a run through what a person uses makes a line hold. An exit 0 proves nothing until you have read the output, and a check that fails can be wrong itself.
- What holds on one commit is told by GitHub: `git fetch -q origin '+refs/verdicts/*:refs/verdicts/*'`, then `git show <ref>:verdicts` for each group, with the commit in `sha`. `gh workflow run suite.yml -f checks='<names>'` plays some checks on main at once.
- The verdicts of the last runs stand here too. This names each run that said some words, also one that a second try made green: `git --git-dir .git/cloud/verdicts.git grep -l -F 'WORDS OF THE FAULT' $(git --git-dir .git/cloud/verdicts.git for-each-ref --sort=-committerdate --format='%(refname)') -- out`.
- **What your landing turned red**: GitHub cancels the run of most pushes. Compare the first finished run whose commit has yours with the last one whose commit lacks it, by the names in `found`. Between the two stand the landings of others too.
- One that is red now and then plays on main, and again with your files undone by `--over`, four times each on machines of GitHub, before you call it yours.
- Something is in use only once the session that he looks at runs it. `cmp` of `<session>/.build/furb` and `diff -rq` of its `kits` and `crates` with those of `target/builds/*` name its build, and `git merge-base --is-ancestor <commit> <build>` ends with 0. A new setting goes into his `furb.toml` only after that.
- When all agents fall silent at once, ask the machine before you name a cause. `sysctl -n kern.boottime` says whether it restarted. `log show --style compact --start '<day hour>' --end '<day hour>' --predicate 'process == "configd" AND eventMessage CONTAINS "network changed"'` says when its network was gone: a line that ends with `DNS-` is the loss, and one with an address the return.

## Tell it

- Answer first what he asked, then what is in work, then what is left, each in his own words for it, with who works on it, what it waits for or where its result is. What he wants now goes before all queued work.
- A condition comes with what it means for him, who brings it about, and what he can do meanwhile. When much is broken at once, say first what you repair and in which order.
- A cost or a bound that he knows is told again only when something can be made better. A bound that he set is told in the hour in which a check sees it passed, with the count and who brings it back.
- A count of crashes or faults stands beside the usual count for the same time, so that he sees whether it is much.
- What an expert lists for him to undo is held, row by row, against what he was told and his own settings, before you call the work told.
- Before you stop, say unasked in two sentences whether the goal is reached and what is left.

## When he doubts it

- Take a doubt of his for a fault, also as a question, and play the thing in a copy of his session before you answer. To read the code is not enough.
- When he says that a look is wrong, hold the result against each of his sentences, in a picture of his own terminal, and measure what can be measured. An older picture that he called right can hold the same fault.
