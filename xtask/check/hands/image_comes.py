"""What stands beside a path until its image is there: that it comes, why it does not, and the image itself once it can."""
from hands import Hand, K
import base64, json

def image_comes(change):
  """An image that did not come is asked for again with nothing else to draw, and says so. One with nothing in its file says that, and one that comes later takes its place."""
  h = Hand(change); own = h.own; own["me"].known = own["me"].whole = True; own["me"].cell = (8, 16); path = "/w/shot.png"
  asks = lambda: sum(c[0] == "send" and c[1].get("bytes") == path for c in h.out)
  own["put"]("talk", h.now[0], "1.5", "main", who="main", text=f"![shot]({path})", to="", about=""); h.step(["size", 100, 40])
  says = lambda: json.dumps(own["picture"](path), ensure_ascii=False)
  assert asks() == 1 and "loading the image" in says(), says()
  assert own["me"].due and own["me"].due <= h.now[0] + 11, "nothing asks for it again"
  h.step(far=11); assert "has not come yet" in says() and asks() == 2, (says(), asks())
  h.line(seen=f"picture {path}", bytes={"data": "", "sha": "0"}); assert "has nothing in it" in says(), says()
  head = b"\x89PNG\r\n\x1a\n" + bytes(8) + (40).to_bytes(4, "big") + (20).to_bytes(4, "big")
  h.line(seen=f"picture {path}", bytes={"data": base64.b64encode(head).decode(), "sha": "abcdef12"}); assert "nothing in it" not in says() and "\U0010eeee" in says(), says()

LAWS = [(image_comes, None, {K: [("if why or not data: shot.why", "if why: shot.why"), ("  else:\n    head", "  elif data:\n    head")]})]
