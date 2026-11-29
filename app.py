from __future__ import annotations

import html
import os
import re
import subprocess
import threading
from functools import lru_cache

import requests
from flask import Flask, Response, jsonify, render_template, request, stream_with_context

from ytmusicapi import YTMusic

app = Flask(__name__, template_folder="web/templates", static_folder="web/static")
yt = YTMusic()
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def artist_names(result: dict) -> str:
    artists = result.get("artists") or []
    return ", ".join(a.get("name", "") for a in artists if a.get("name"))


def thumbnail(result: dict) -> str:
    thumbnails = result.get("thumbnails") or []
    if thumbnails:
        return thumbnails[-1].get("url", "")
    details = result.get("videoDetails") or {}
    thumbs = (details.get("thumbnail") or {}).get("thumbnails") or []
    return thumbs[-1].get("url", "") if thumbs else ""


def search_index(q: str, limit: int = 50):
    results = []
    for item in yt.search(q, filter="songs", limit=limit):
        if item.get("videoId") and item.get("isAvailable", True):
            results.append({
                "id": item["videoId"],
                "title": item.get("title", "Untitled"),
                "artist": artist_names(item) or item.get("type", "YouTube Music"),
                "album": (item.get("album") or {}).get("name", ""),
                "duration": item.get("duration_seconds") or 0,
                "durationText": item.get("duration", ""),
                "thumbnail": thumbnail(item),
            })

    if len(results) < limit:
        for item in yt.search(q, filter="videos", limit=max(limit - len(results), 10)):
            if item.get("videoId") and not any(r["id"] == item["videoId"] for r in results):
                results.append({
                    "id": item["videoId"],
                    "title": item.get("title", "Untitled"),
                    "artist": artist_names(item) or "YouTube Music",
                    "album": "",
                    "duration": item.get("duration_seconds") or 0,
                    "durationText": item.get("duration", ""),
                    "thumbnail": thumbnail(item),
                })
            if len(results) >= limit:
                break
    return results


@lru_cache(maxsize=128)
def cached_search(q: str, limit: int):
    return search_index(q, limit)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    try:
        page = min(max(int(request.args.get("page", "1")), 1), 10000)
        per_page = min(max(int(request.args.get("per_page", "20")), 1), 100)
        limit = min(max(int(request.args.get("limit", "300")), 1), 10000)
    except ValueError:
        page, per_page, limit = 1, 20, 300
    if not q:
        return jsonify({"items": [], "query": ""})
    try:
        source = request.args.get("source", "all").strip()
        if source == "songs":
            raw = yt.search(q, filter="songs", limit=limit)
            items = [{
                "id": item["videoId"],
                "title": item.get("title", "Untitled"),
                "artist": artist_names(item) or "YouTube Music",
                "album": (item.get("album") or {}).get("name", ""),
                "duration": item.get("duration_seconds") or 0,
                "durationText": item.get("duration", ""),
                "thumbnail": thumbnail(item),
            } for item in raw if item.get("videoId") and item.get("isAvailable", True)]
        elif source == "videos":
            raw = yt.search(q, filter="videos", limit=limit)
            items = [{
                "id": item["videoId"],
                "title": item.get("title", "Untitled"),
                "artist": artist_names(item) or "YouTube Music",
                "album": "",
                "duration": item.get("duration_seconds") or 0,
                "durationText": item.get("duration", ""),
                "thumbnail": thumbnail(item),
            } for item in raw if item.get("videoId") and item.get("isAvailable", True)]
        else:
            items = cached_search(q, limit)

        total = len(items)
        total_pages = max(1, (total + per_page - 1) // per_page)
        page = min(page, total_pages)
        start = (page - 1) * per_page
        paged_items = items[start:start + per_page]
        return jsonify({"items": paged_items, "query": q, "page": page, "perPage": per_page, "total": total, "totalPages": total_pages})
    except Exception as exc:
        return jsonify({"items": [], "query": q, "error": str(exc)}), 502


@app.route("/api/watch")
def api_watch():
    video_id = request.args.get("v", "").strip()
    if not VIDEO_ID_RE.match(video_id):
        return jsonify({"items": [], "error": "Invalid video id"}), 400
    try:
        playlist = yt.get_watch_playlist(videoId=video_id, limit=50)
        items = []
        for item in playlist.get("tracks", []):
            if item.get("videoId"):
                items.append({
                    "id": item["videoId"],
                    "title": item.get("title", "Untitled"),
                    "artist": artist_names(item) or "YouTube Music",
                    "album": (item.get("album") or {}).get("name", ""),
                    "duration": item.get("duration_seconds") or 0,
                    "durationText": item.get("length", ""),
                    "thumbnail": thumbnail(item),
                })
        return jsonify({"items": items, "playlistId": playlist.get("playlistId")})
    except Exception as exc:
        return jsonify({"items": [], "error": str(exc)}), 502


@lru_cache(maxsize=256)
def resolve_audio_url(video_id: str):
    from yt_dlp import YoutubeDL

    if not VIDEO_ID_RE.match(video_id):
        return None

    for client in ("tv_embedded", "mweb", "web", "android", "ios"):
        try:
            options = {
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
                "socket_timeout": 20,
                "retries": 3,
                "fragment_retries": 3,
                "extractor_retries": 3,
                "format": "bestaudio/best",
                "extractor_args": {"youtube": {"player_client": [client]}},
            }
            if os.path.exists("/etc/secrets/cookies.txt"):
                options["cookiefile"] = "/etc/secrets/cookies.txt"
            with YoutubeDL(options) as ydl:
                info = ydl.extract_info(f"https://music.youtube.com/watch?v={video_id}", download=False)
                if not info:
                    continue
                if info.get("url"):
                    return info["url"]
                audio_formats = [
                    f for f in (info.get("formats") or [])
                    if f.get("acodec") != "none" and f.get("url")
                ]
                if audio_formats:
                    audio_formats.sort(
                        key=lambda f: (f.get("abr") or f.get("tbr") or 0, f.get("audio_channels") or 0),
                        reverse=True,
                    )
                    return audio_formats[0]["url"]
        except Exception:
            continue
    return None


@app.route("/api/stream/<video_id>")
def stream(video_id: str):
    try:
        url = resolve_audio_url(video_id)
        if not url:
            return jsonify({"error": "No playable audio format found"}), 404

        # Transcoding to MP3 is a linear stream, so forwarding browser Range
        # requests can truncate playback when upstream returns partial content.
        upstream = requests.get(url, stream=True, timeout=(10, 120))
        if upstream.status_code in (403, 410, 404):
            resolve_audio_url.cache_clear()
            url = resolve_audio_url(video_id)
            if url:
                upstream.close()
                upstream = requests.get(url, stream=True, timeout=(10, 120))

        if upstream.status_code not in (200, 206):
            return jsonify({"error": f"Upstream audio returned {upstream.status_code}"}), 502

        headers = {"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"}
        upstream_type = upstream.headers.get("Content-Type", "")
        if "audio/webm" in upstream_type or "webm" in upstream_type:
            headers["Content-Type"] = "audio/webm"
        elif "audio/mp4" in upstream_type or "mp4" in upstream_type:
            headers["Content-Type"] = "audio/mp4"
        else:
            headers["Content-Type"] = upstream_type or "audio/mp4"

        for header in ("Content-Length", "Content-Range", "Content-Disposition"):
            if upstream.headers.get(header):
                headers[header] = upstream.headers[header]

        def generate():
            ffmpeg = None
            try:
                from imageio_ffmpeg import get_ffmpeg_exe
                ffmpeg = subprocess.Popen(
                    [get_ffmpeg_exe(), "-v", "error", "-i", "pipe:0", "-vn", "-codec:a", "libmp3lame", "-b:a", "192k", "-f", "mp3", "pipe:1"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    bufsize=1024 * 1024,
                )

                def write_upstream():
                    try:
                        for chunk in upstream.iter_content(chunk_size=256 * 1024):
                            if chunk:
                                ffmpeg.stdin.write(chunk)
                                ffmpeg.stdin.flush()
                    except Exception:
                        pass
                    finally:
                        upstream.close()
                        if ffmpeg.stdin:
                            ffmpeg.stdin.close()

                writer = threading.Thread(target=write_upstream, daemon=True)
                writer.start()

                while True:
                    chunk = ffmpeg.stdout.read(64 * 1024)
                    if not chunk:
                        break
                    yield chunk
            finally:
                if ffmpeg:
                    ffmpeg.kill()
                    try:
                        ffmpeg.wait(timeout=5)
                    except Exception:
                        pass

        headers["Content-Type"] = "audio/mpeg"
        headers["Accept-Ranges"] = "none"
        headers.pop("Content-Length", None)
        headers.pop("Content-Range", None)
        return Response(stream_with_context(generate()), status=200, headers=headers, direct_passthrough=True)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@app.route("/api/song/<video_id>")
def song(video_id: str):
    if not VIDEO_ID_RE.match(video_id):
        return jsonify({"error": "Invalid video id"}), 400
    try:
        song = yt.get_song(video_id)
        details = song.get("videoDetails") or {}
        thumbnails = (details.get("thumbnail") or {}).get("thumbnails") or []
        return jsonify({
            "id": video_id,
            "title": details.get("title", "Untitled"),
            "artist": details.get("author", "YouTube Music"),
            "duration": int(details.get("lengthSeconds", 0)),
            "thumbnail": thumbnails[-1].get("url", "") if thumbnails else "",
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@app.route("/api/preflight/<video_id>")
def preflight(video_id: str):
    if not VIDEO_ID_RE.match(video_id):
        return jsonify({"playable": False, "error": "Invalid video id"}), 400

    url = resolve_audio_url(video_id)
    if not url:
        return jsonify({"playable": False, "error": "Track is unavailable or blocked"}), 404
    return jsonify({"playable": True, "url": f"/api/stream/{video_id}", "cached": False})


if __name__ == "__main__":
    raw_port = os.getenv("PORT")
    host = os.getenv("HOST") or ("0.0.0.0" if raw_port else "127.0.0.1")
    try:
        port = int(raw_port) if raw_port else 5000
    except ValueError:
        port = 5000
    debug = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes", "on")
    app.run(host=host, port=port, debug=debug)
