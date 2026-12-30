import os
import re
import sys
import time
from pathlib import Path
import requests
from mutagen import File

AUDIO_EXTENSIONS = {".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav", ".aiff"}
API_GET = "https://lrclib.net/api/get"
API_SEARCH = "https://lrclib.net/api/search"
HEADERS = {"User-Agent": "LrcDropFetcher/1.1 (local library)"}


def clean_album(album: str) -> str:
    if not album:
        return ""
    s = album.strip()
    s = re.sub(r"^(?:\[[^\]]*\]\s*)+", "", s)
    s = re.sub(r"^\d{4}\s*[-–_.]\s*", "", s)
    s = re.sub(r"\s*[\(\[]\d{4}[\)\]]\s*$", "", s)
    return s.strip()


def get_tag(tags, keys):
    if not tags:
        return ""
    for key in keys:
        val = tags.get(key)
        if val:
            if isinstance(val, list):
                return str(val[0]).strip()
            return str(val).strip()
    return ""


def fetch_lyrics(artist: str, title: str, album: str, duration: float):
    params = {
        "artist_name": artist,
        "track_name": title,
        "duration": int(round(duration)),
    }
    if album:
        params["album_name"] = album

    try:
        r = requests.get(API_GET, params=params, headers=HEADERS, timeout=12)
        if r.status_code == 200:
            data = r.json()
            lyrics = data.get("syncedLyrics") or data.get("plainLyrics")
            if lyrics:
                return lyrics
    except requests.RequestException:
        pass

    try:
        r = requests.get(
            API_SEARCH,
            params={"artist_name": artist, "track_name": title},
            headers=HEADERS,
            timeout=12,
        )
        if r.status_code == 200:
            results = r.json()
            if isinstance(results, list) and results:
                best = min(
                    results,
                    key=lambda x: abs((x.get("duration") or 0) - duration),
                )
                if abs((best.get("duration") or 0) - duration) <= 6:
                    return best.get("syncedLyrics") or best.get("plainLyrics")
    except requests.RequestException:
        pass

    return None


def process_directory(root_dir: Path):
    found_audio = 0
    saved_lrc = 0
    skipped_existing = 0
    missing = 0

    for current_root, _, files in os.walk(root_dir):
        for fname in sorted(files):
            path = Path(current_root) / fname
            if path.suffix.lower() not in AUDIO_EXTENSIONS:
                continue
            found_audio += 1

            lrc_path = path.with_suffix(".lrc")
            if lrc_path.exists():
                skipped_existing += 1
                continue

            try:
                audio = File(path, easy=True)
                if not audio or not audio.info:
                    missing += 1
                    print(f"[SKIP/NOINFO] {path}")
                    continue

                artist = get_tag(audio.tags, ["artist", "albumartist"])
                title = get_tag(audio.tags, ["title"])
                raw_album = get_tag(audio.tags, ["album"])
                duration = float(audio.info.length)

                if not artist or not title:
                    missing += 1
                    print(f"[SKIP/TAGS] {path}")
                    continue

                album = clean_album(raw_album)
                lyrics = fetch_lyrics(artist, title, album, duration)

                if lyrics:
                    lrc_path.write_text(lyrics, encoding="utf-8")
                    saved_lrc += 1
                    print(f"[OK] {artist} - {title}  (album: '{album}')")
                else:
                    missing += 1
                    print(f"[MISS] {artist} - {title}  (raw: '{raw_album}')")

                time.sleep(0.2)
            except Exception as e:
                missing += 1
                print(f"[ERR] {path}: {e}")

    print("\n--- Hotovo ---")
    print(f"Audio souborů: {found_audio}")
    print(f"Uloženo .lrc:  {saved_lrc}")
    print(f"Už existovalo: {skipped_existing}")
    print(f"Nenalezeno:    {missing}")


def normalize_dropped_path(raw_path: str) -> Path:
    cleaned = raw_path.strip()
    if (cleaned.startswith("'") and cleaned.endswith("'")) or (
        cleaned.startswith('"') and cleaned.endswith('"')
    ):
        cleaned = cleaned[1:-1]
    cleaned = re.sub(r"\\(.)", r"\1", cleaned)
    return Path(os.path.expanduser(cleaned))


def main():
    if len(sys.argv) > 1:
        raw_path = " ".join(sys.argv[1:])
    else:
        raw_path = input("Přetáhni sem složku (nebo podsložku) a stiskni Enter: ")

    target = normalize_dropped_path(raw_path)

    if not target.exists() or not target.is_dir():
        print(f"Neplatná složka: {target}")
        sys.exit(1)

    process_directory(target)


if __name__ == "__main__":
    main()