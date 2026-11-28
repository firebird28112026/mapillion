# Mapillion V5 — Maple Party

## Start on your own computer
Install Python 3.10+ if needed. Extract this ZIP, open a terminal in the extracted folder and run `python server.py` (or `py server.py` on Windows). Open http://localhost:8000. The other player can join on your local network using your computer's LAN IP and port 8000. Allow the Python server on your private network if prompted.

## Play over the internet
Deploy the folder to a Python web hosting service (e.g. Render), using `python server.py` as start command and no third-party dependencies. Or use a trusted HTTPS tunnel pointing to localhost:8000. Share the resulting public HTTPS URL with your friend. This package does not create a public URL by itself. Keep the server running during the match. Do not expose an unrestricted router port unnecessarily.

Create a room, share the invite, start when both players have joined. The host may advance reveals using Enter, otherwise they advance after 8 seconds. Rematch in the same room. Rooms are in memory and expire after two hours of inactivity or on server restart. Single server process only; no account system, no global rarity stats, no host migration, no late joins. The offline answer bank is inherited from V4; multiplayer uses exact normalized spelling and listed aliases, not fuzzy matching. Solo is available at /solo.html.
