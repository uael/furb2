---
name: model-text
description: Use before you write or change a text that a model reads, such as the engine, an instruction, a docstring of a verb, a refusal, a note in a turn, a skill, a brief or a question to an agent.
---

# A text that a model reads

A model acts on what stands in front of it and on nothing that you meant. When it acts wrongly, the text is wrong: find what it read, and change that. Each word of the engine and of a kit is paid again at each reply of everybody.

## Does it have to be a text?

1. Can the code make the mistake impossible, or take the step by itself? Then no line says it.
2. Can the code see the moment? Then the refusal or the turn says it there. A rule that comes at its moment is followed more than one at the start.
3. Does the code that runs say it already? A model reads `engine.py`, and that is what runs.
4. Do only some tasks need it? Then it is a skill, or a word in the one refusal that they meet.

## How it is said

- **A name** is the word that an engineer knows for the same thing from elsewhere, and says the whole effect. One thing has one name in the code, the text and the window. Ask a fresh model what a line such as `forget(keep, text)` does, with nothing around it, and take the name that it reads rightly.
- **A docstring** is all the teaching that a verb gets: what comes of it, the moment to call it, and what the caller then need not do. A power whose text names no moment is not used. Show a form that is hard to guess as one call with real words, right to the letter, since it is copied to the letter.
- **A refusal** names the next step with the real names, since that is what the model does next:

```python
raise Refused("invalid id")                                   # what now?
raise Refused(f"{id} is not open. Open: {', '.join(asks)}")   # the next call is in it
```

- What failed, is empty or was cut says so in its own text, and where the rest is. A text that only ends is taken for whole.
- **A note in a turn** says what happened, to what and since when, once. One that wakes costs a whole reply, so decide that apart. What changes comes at the end of a past: a clock or a count near its start makes the provider read all of it again at the full price.
- Say what to do and the reason, and `never` only where the wrong form is what a model does by itself. Shouting, and a rule for one incident, make it do too much elsewhere.
- Ask no model to write down what it thinks. Ask for the result and for what showed it.
- **A description of a skill** is a trigger: "Use before you ..", in the words that a task has. **A brief** holds what the best person of that craft would want in hand: what is wanted and why, what stands and is liked, what may not be touched, what proves the end. Its reader knows nothing of your past.

## See it read

You cannot read your own text as new. Write down what a right reader does with it. Give a small real task to a fresh model with the text and to one without, some runs each, since one run differs from the next by chance. Judge by the log and the files what they did, never by what they say. When each of them passes over a sentence, make it no louder: let the code do what it asks for. A sentence that brings an act is also tried where nobody wants that act.

To make a text shorter, take away in this order: what stands twice, what the code says, what changes no act, what only some tasks need. A useful power is never cut to meet a count.
