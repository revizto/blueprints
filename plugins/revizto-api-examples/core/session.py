"""State that lives only while the program runs (never written to disk)."""
import secrets

# token: a random value the page must send with every /api call (protects the local server from other web pages)
# port: the port the local server is listening on (the OAuth redirect uses it)
# writes_allowed: Revizto data is only read until the user switches writes on; it is off again at every start
SESSION = {"token": secrets.token_urlsafe(24), "port": 8765, "writes_allowed": False}
