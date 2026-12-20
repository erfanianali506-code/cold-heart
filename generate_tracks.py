import json
import re
from pathlib import Path

from mutagen import File

ROOT = Path(__file__).resolve().parent
MUSIC_DIR = ROOT / "music"
COVERS_DIR = ROOT / "covers"
OUTPUT_FILE = ROOT / "tracks.json"

# Keep the mood of the first six known tracks stable.
MOOD_OVERRIDES = {
    "track01": "hiphop",
    "track02": "hiphop",
    "track03": "chill",
    "track04": "sad",
    "track05": "sad",
    "track06": "sad",
}

# Clean known metadata where downloaded files contain promotional tags
# or missing artist information.
TRACK_OVERRIDES = {
    "track01": {"title": "Sefareshi", "artist": "Yas"},
    "track02": {"title": "Separ", "artist": "Yas x Reza Pishro"},
    "track03": {"title": "Nemibinamet", "artist": "Tiem & Sepehr Khalse"},
    "track04": {"title": "Boht", "artist": "Amir Tataloo"},
    "track05": {
        "title": "Faze Asheghi 3",
        "artist": "Damat Alo, Amir Tataloo & Mahdyar",
    },
    "track06": {"title": "Akhare Paeiiz", "artist": "Sorena"},
}

COVERS_DIR.mkdir(parents=True, exist_ok=True)


def get_text(tags, key):
    """Read an ID3 text frame or an easy-tags value safely."""
    if not tags:
        return ""

    value = tags.get(key)
    if value is None:
        return ""

    # Mutagen ID3 frames (TIT2, TPE1, TCON, etc.) expose .text.
    if hasattr(value, "text"):
        value = value.text

    if isinstance(value, (list, tuple)):
        value = value[0] if value else ""

    return clean_text(str(value))


def clean_text(value):
    """Remove common download-site labels and surrounding whitespace."""
    value = re.sub(r"\s*\[\s*GisoMusic\.com?\s*\]\s*", "", value, flags=re.I)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def get_mood(genre):
    genre = (genre or "").lower()

    if any(word in genre for word in ("sad", "غمگین")):
        return "sad"
    if any(word in genre for word in ("chill", "lofi")):
        return "chill"
    if "angry" in genre:
        return "angry"
    if "hype" in genre:
        return "hype"
    if any(word in genre for word in ("rap", "hip hop", "hip-hop")):
        return "hiphop"

    return "hiphop"


def natural_sort_key(path):
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", path.name)
    ]


def main():
    if not MUSIC_DIR.exists():
        raise SystemExit(
            "The music folder was not found. Create a folder named 'music' "
            "next to generate_tracks.py and put MP3 files inside it."
        )

    tracks = []

    for mp3_path in sorted(MUSIC_DIR.glob("*.mp3"), key=natural_sort_key):
        print("Reading:", mp3_path.name)

        try:
            audio = File(mp3_path, easy=False)
            if audio is None:
                print("Skipped (unsupported audio file):", mp3_path.name)
                continue

            tags = audio.tags
            title = get_text(tags, "TIT2") or mp3_path.stem
            artist = get_text(tags, "TPE1") or "Unknown Artist"
            genre = get_text(tags, "TCON")

            track_id = mp3_path.stem
            override = TRACK_OVERRIDES.get(track_id, {})
            title = override.get("title", title)
            artist = override.get("artist", artist)

            cover_path = "featured.png"

            if tags and hasattr(tags, "getall"):
                pictures = tags.getall("APIC")
                if pictures:
                    picture = pictures[0]
                    extension = ".png" if picture.mime == "image/png" else ".jpg"
                    cover_name = track_id + extension
                    cover_file = COVERS_DIR / cover_name
                    cover_file.write_bytes(picture.data)
                    cover_path = "covers/" + cover_name
                else:
                    # Use a separately supplied cover when one already exists.
                    for extension in (".jpg", ".jpeg", ".png", ".webp"):
                        existing_cover = COVERS_DIR / (track_id + extension)
                        if existing_cover.exists():
                            cover_path = "covers/" + existing_cover.name
                            break

            duration = round(audio.info.length) if audio.info else 0

            tracks.append({
                "id": track_id,
                "title": clean_text(title),
                "artist": clean_text(artist),
                "src": "music/" + mp3_path.name,
                "cover": cover_path,
                "mood": MOOD_OVERRIDES.get(track_id, get_mood(genre)),
                "duration": duration,
            })

        except Exception as error:
            print("Skipped due to a read error:", mp3_path.name, "-", error)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(tracks, file, ensure_ascii=False, indent=4)

    print()
    print("Done!")
    print("Tracks found:", len(tracks))
    print("tracks.json created successfully.")


if __name__ == "__main__":
    main()
