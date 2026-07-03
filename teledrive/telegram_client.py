import requests

from . import config


def send_document(chunk_bytes):
    resp = requests.post(
        f"{config.bot_api_url()}/sendDocument",
        data={"chat_id": config.channel_id()},
        files={"document": chunk_bytes},
    )
    resp.raise_for_status()
    return resp.json()["result"]["document"]["file_id"]


def get_file_path(file_id):
    """Returns a local filesystem path, per the --local Bot API server contract.

    See CLAUDE.md "Setup status" item 6 — confirm this against the running
    container before trusting it with real downloads.
    """
    resp = requests.get(f"{config.bot_api_url()}/getFile", params={"file_id": file_id})
    resp.raise_for_status()
    return resp.json()["result"]["file_path"]
