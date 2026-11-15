import os
from types import SimpleNamespace as NS

os.environ.setdefault("DISCORD_TOKEN", "test")
from bot import ticket_owner  # noqa: E402

assert ticket_owner(NS(topic="ticket:123:commande")) == 123
assert ticket_owner(NS(topic="Support clients.")) is None
assert ticket_owner(NS(topic=None)) is None
assert ticket_owner(NS(topic="ticket:abc:x")) is None
print("ok")
