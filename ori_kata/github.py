"""GitHub transport only. No Git credential lookup or HTTP redirect handling."""
from http.client import HTTPSConnection
import json
import os
import re

TOKEN_ENV = "ORI_KATA_GITHUB_TOKEN"


def canonical_url(repository):
    if not isinstance(repository, str) or not re.fullmatch(
        r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository
    ) or repository.split("/")[1] in {".", ".."}:
        raise ValueError
    return f"https://github.com/{repository}"


def lookup(repository, private):
    canonical_url(repository)
    headers = {"User-Agent": "ori-kata-preflight", "Accept": "application/vnd.github+json"}
    if private:
        headers["Authorization"] = "Bearer " + os.environ[TOKEN_ENV]
    client = HTTPSConnection("api.github.com", timeout=10)
    try:
        client.request("GET", "/repos/" + repository, headers=headers)
        response = client.getresponse()
        if response.status != 200:
            raise ValueError
        data = response.read(1048577)
        if len(data) > 1048576:
            raise ValueError
        return json.loads(data)
    finally:
        client.close()
