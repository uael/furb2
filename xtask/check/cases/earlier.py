def earlier(s):
  """What an agent let go of could be read by nobody, while three texts said that it could."""
  def works(key, words):
    (s.folder / "h/kits/scripted/words").write_text(words)
    [got] = s.send({"key": key, "to": "main", "ask": "work", "answer_type": "typing.Any"})
    return s.answer(f"ask{got['row']}")
  law(works("a", "me.word = 'the word is ' + 'heron'; print(me.word)\n---\nme.at = loop().row; forget([], 'in short'); answer('gone')") == "gone", "it did not let go")
  got = works("b", """now, was, first = await asyncio.gather(read('agent://main'), read(f'agent://main@{me.at}'), read('agent://main@1'))
try: none = await read('agent://nobody@5')
except Refused as why: none = str(why)
word = 'word ' + 'is heron'
answer([word in now, word in was, was[:1], str(first), none])""")
  law(got[0] is False, "the past of now still holds it, so this proves nothing")
  law(got[1:3] == [True, "#"], "the past from before it let go gives", got)
  law(got[3] == "" and "nobody" in got[4], "a row before the first reply and an agent that is not there give", got)
