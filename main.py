
import os
import re
import requests
import tempfile
import yt_dlp

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from urllib.parse import urlparse

app = FastAPI(title="INFINIX Downloader Engine")

BOT_TOKEN = os.getenv("BOT_TOKEN")
ENGINE_SECRET = os.getenv("ENGINE_SECRET")

class DownloadRequest(BaseModel):
    url: str
    chat_id: int

@app.get("/")
def home():
    return {
        "status": "online",
        "engine": "INFINIX DOWNLOADER"
    }

@app.post("/download")
def download(
    data: DownloadRequest,
    x_engine_key: str = Header(None)
):
    if not ENGINE_SECRET or x_engine_key != ENGINE_SECRET:
        raise HTTPException(401, "Unauthorized")

    if not BOT_TOKEN:
        raise HTTPException(500, "Bot token missing")

    parsed = urlparse(data.url)

    if parsed.scheme not in ("http", "https"):
        raise HTTPException(400, "Invalid URL")

    if not parsed.hostname:
        raise HTTPException(400, "Invalid URL")

    with tempfile.TemporaryDirectory() as folder:
        options = {
            "format": "best[ext=mp4][height<=1080]/best[height<=1080]/best",
            "outtmpl": folder + "/video.%(ext)s",
            "merge_output_format": "mp4",
            "max_filesize": 45 * 1024 * 1024,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 30
        }

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(data.url, download=True)
                filename = ydl.prepare_filename(info)

                if not os.path.exists(filename):
                    filename = os.path.splitext(filename)[0] + ".mp4"

                if not os.path.exists(filename):
                    raise Exception("Video file not found")

                title = info.get("title", "Downloaded Video")

            api = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVideo"

            with open(filename, "rb") as video:
                response = requests.post(
                    api,
                    data={
                        "chat_id": data.chat_id,
                        "caption": title[:900]
                    },
                    files={
                        "video": ("video.mp4", video, "video/mp4")
                    },
                    timeout=180
                )

            result = response.json()

            if not result.get("ok"):
                raise Exception(result.get("description", "Telegram upload failed"))

            return {"ok": True, "title": title}

        except Exception as error:
            raise HTTPException(500, str(error))
