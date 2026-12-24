# /// script
# dependencies = ["aiohttp", "mlx-audio==0.6.13", "numpy"]
# ///
"""A stand-in for the service of OpenRouter that writes speech down, so a proof of the voice costs nothing. A model on this Mac
writes the words, so a part of the sound that is lost shows in them.

  uv run -q --script fake_hearing.py PORT

try.py page starts it. It refuses what the real service refuses. The model takes 2 GB."""
import asyncio, base64, io, os, sys, threading, wave
from concurrent.futures import ThreadPoolExecutor

import mlx.core as mx
import numpy as np
from aiohttp import web
from mlx_audio.stt import load

one = ThreadPoolExecutor(1)


def ready():
  global model
  model = load("CohereLabs/cohere-transcribe-2.0-nano")
  words(np.zeros(48000, np.float32))


def words(samples):
  return model.generate(mx.array(samples), language="en").text.strip()


async def hears(request):
  asked = await request.json()
  terms = asked.get("keyterms", [])
  if len(terms) > 300 or any(len(term) > 50 for term in terms) or not request.headers.get("Authorization", "").startswith("Bearer "):
    return web.json_response({"error": {"message": "a wrong request"}}, status=400)
  with wave.open(io.BytesIO(base64.b64decode(asked["input_audio"]["data"]))) as sound:
    assert (sound.getframerate(), sound.getnchannels(), sound.getsampwidth()) == (16000, 1, 2)
    samples = np.frombuffer(sound.readframes(sound.getnframes()), np.int16).astype(np.float32) / 32768
  return web.json_response({"text": await asyncio.get_running_loop().run_in_executor(one, words, samples)})




def leaves():
  """Its try is gone, also by a kill: such a model stood here for hours."""
  while os.read(0, 4096):
    pass
  os._exit(0)


threading.Thread(target=leaves, daemon=True).start()
one.submit(ready).result()
app = web.Application(client_max_size=1 << 26)
app.router.add_post("/", hears)
web.run_app(app, host="127.0.0.1", port=int(sys.argv[1]), print=lambda *_: print("ready", flush=True))
