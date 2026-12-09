import os

from peer.server import build_app, serve
from ultron.brain import respond

HOST = os.getenv("ULTRON_HOST", "127.0.0.1")
PORT = int(os.getenv("ULTRON_PORT", "8002"))
URL = os.getenv("ULTRON_URL", f"http://{HOST}:{PORT}/")

app = build_app(
    name="Ultron",
    description="Ultron: an independent agent that discusses topics with Jarvis.",
    url=URL,
    skill_id="ultron-discussion",
    skill_description="Offers a reasoned counterview in a multi-turn discussion.",
    brain=respond,
)


if __name__ == "__main__":
    serve(app, HOST, PORT)
