# Telegram Storage App

Personal single-user app that uses Telegram as file/media storage via a self-hosted local Bot API server.

## Stack decisions (already made, don't revisit without reason)

- **Local Bot API server** (self-hosted Docker), not cloud Bot API, not MTProto/Telethon/Pyrogram.
  - Cloud Bot API: 20MB download cap, unusable for real files.
  - MTProto: no meaningful benefit unless routinely hitting >2GB files. Automates a real user account — losing it is worse than losing a bot token. Not worth the risk for this use case.
  - Local Bot API server: 2GB upload/download limit, no cloud download cap, same simple bot semantics.
- **SQLite**, not Postgres. Single user, single writer, zero concurrency needs. One file, trivial backup.
- **No auth, no multi-tenancy.** No user_id column. If ever exposed outside localhost, put a reverse proxy with basic auth in front rather than building auth into the app.
- **No queue system.** Personal app won't burst concurrent uploads except deliberate bulk migration, which should rate-limit itself, not the whole app.
- **Chunking**: only implement when a file actually exceeds ~1.9GB. Don't build for it speculatively.
- **Encryption**: skip unless storing something sensitive. Add before storing anything you'd care about if the channel were compromised.
- Language: Python (path of least resistance for Telegram tooling + SQLite).

## Architecture

```
[CLI or minimal web UI] → [Upload/download scripts] → [Local Bot API server (Docker, --local)] → [Telegram private channel]
                                    ↓
                          [SQLite: files.db]
```

Telegram has no reliable query-by-metadata. SQLite is the actual index — losing it means losing the ability to find anything even though bytes still exist on Telegram.

## Setup status / next steps

Not yet done, do these first and verify manually before relying on the app against real Telegram infrastructure:

1. Get `api_id` + `api_hash` from my.telegram.org (needed by local Bot API server even under bot auth).
2. Create bot via @BotFather, get bot token.
3. Run local Bot API server:
   ```bash
   docker run -d \
     --name telegram-bot-api \
     -p 8081:8081 \
     -v telegram-bot-api-data:/var/lib/telegram-bot-api \
     aiogram/telegram-bot-api:latest \
     --api-id=YOUR_API_ID \
     --api-hash=YOUR_API_HASH \
     --local
   ```
4. Create a private channel, add bot as admin (post + delete permissions).
5. Post a test document to the channel manually via curl. Confirm it works before trusting the app code below with real files.
6. **Unverified assumption to confirm**: under `--local` mode, `getFile` should return a real filesystem path (`file_path`) readable directly on the container's volume, not a URL requiring another HTTP fetch. Confirm this against the actual running container build before relying on it in download code. `teledrive/telegram_client.get_file_path` assumes this holds.

## Schema

```sql
CREATE TABLE files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    size INTEGER NOT NULL,
    mime_type TEXT,
    checksum TEXT NOT NULL,
    chunks TEXT NOT NULL, -- JSON array of file_id strings, in order
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

Note: store `file_id` per chunk, not `message_id`. `sendDocument` response gives both, but `getFile` (used on download) takes `file_id`. Grab it from `resp.json()["result"]["document"]["file_id"]`.

## Code layout

Scaffolded under `teledrive/` (not yet run against a live Bot API server — see Setup status above):

- `teledrive/config.py` — env-based config (`TELEDRIVE_BOT_TOKEN`, `TELEDRIVE_CHANNEL_ID`, `TELEDRIVE_BOT_API_BASE`, `TELEDRIVE_DB_PATH`).
- `teledrive/db.py` — SQLite connection + schema creation.
- `teledrive/telegram_client.py` — thin wrapper over `sendDocument` / `getFile`.
- `teledrive/service.py` — `upload_file`, `download_file`, `list_files`; chunking, checksums.
- `teledrive/cli.py` — CLI entrypoint.

Copy `.env.example` to `.env` and fill in real values before running anything.

## Known gotchas to design around

- Flood limits: roughly ~20 messages/min sustained to one chat. Bulk uploads need throttling even without a formal queue.
- Deleting a Telegram message deletes the file. Delete-from-DB and delete-from-Telegram should be handled together or you get orphaned metadata or orphaned blobs. (Not yet implemented — schema only stores `file_id`, not `message_id`, so wiring this up needs a schema change first.)
- No range/partial downloads — you get the whole chunk back each time. Relevant if streaming/resumable download is ever wanted.
- No redundancy: this is not a backup system. If storing irreplaceable files, keep a second copy elsewhere. Telegram account/channel loss means total data loss.
- Telegram API limits and behavior can change without much notice — no storage SLA.

## Interface

Decided: CLI.

```bash
python -m teledrive.cli upload <path>
python -m teledrive.cli get <filename> [dest]
python -m teledrive.cli list
```
