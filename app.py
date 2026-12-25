
import os
import re
import tempfile
import asyncio
from flask import Flask, request, jsonify, send_file
from telethon import TelegramClient
from telethon.sessions import StringSession

app = Flask(__name__)

API_ID = os.getenv("TG_API_ID")
API_HASH = os.getenv("TG_API_HASH")
SESSION = os.getenv("TG_SESSION_STRING")

@app.get("/")
def home():
    return """
    <html>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <body style="background:#071a3d;color:white;font-family:Arial;text-align:center;padding:35px">
    <h2>Telegram Downloader</h2>
    <form action="/download" method="post">
    <input name="url" placeholder="Paste Telegram link"
    style="padding:15px;width:90%;box-sizing:border-box">
    <br><br>
    <button style="padding:15px;background:#20cfff;border:0">
    Download File
    </button>
    </form>
    </body></html>
    """

@app.post("/download")
def download():
    url = request.form.get("url", "")
    match = re.match(
        r"https?://t\.me/([A-Za-z0-9_]+)/(\d+)",
        url
    )

    if not match:
        return "Invalid Telegram link", 400

    if not all([API_ID, API_HASH, SESSION]):
        return "Server configuration required", 500

    channel, message_id = match.groups()

    async def get_file():
        client = TelegramClient(
            StringSession(SESSION),
            int(API_ID),
            API_HASH
        )
        await client.connect()

        try:
            if not await client.is_user_authorized():
                raise Exception("Telegram session is not authorized")

            entity = await client.get_entity(channel)
            msg = await client.get_messages(
                entity, ids=int(message_id)
            )

            if not msg or not msg.media:
                raise Exception("No downloadable media found")

            path = tempfile.mktemp()
            result = await client.download_media(msg, file=path)

            if not result:
                raise Exception("Download failed")

            return result
        finally:
            await client.disconnect()

    try:
        path = asyncio.run(get_file())
        return send_file(path, as_attachment=True)
    except Exception as e:
        return str(e), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
    
