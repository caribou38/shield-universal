"""Signalement explicite ; aucun appel réseau n'est effectué à l'import."""
import json
import urllib.request


def report_honeytoken(listener_url: str, record: dict, timeout: float = 5.0) -> None:
    body = json.dumps(record).encode("utf-8")
    request = urllib.request.Request(listener_url, body, {"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 202:
            raise RuntimeError(f"Listener HTTP {response.status}")
