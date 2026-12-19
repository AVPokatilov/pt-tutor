import asyncio
import os
import re
import subprocess
import sys
import time
import unicodedata
import edge_tts
from gtts import gTTS

VOICE = "pt-PT-RaquelNeural"
AUDIO_DIR = "audio"

def make_filename(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", normalized).strip("_")
    return f"{clean[:40] or 'phrase'}.mp3"

async def try_edge_tts(text: str, filepath: str) -> bool:
    try:
        communicate = edge_tts.Communicate(text, VOICE, max_retries=0)
        await asyncio.wait_for(communicate.save(filepath), timeout=5.0)
        return os.path.exists(filepath) and os.path.getsize(filepath) > 0
    except Exception:
        if os.path.exists(filepath):
            os.remove(filepath)
        return False

def fallback_gtts(text: str, filepath: str) -> None:
    tts = gTTS(text=text, lang="pt", tld="pt")
    tts.save(filepath)

def play_mp3_windows(filepath: str) -> None:
    abs_path = os.path.abspath(filepath).replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName presentationCore; "
        "$player = New-Object System.Windows.Media.MediaPlayer; "
        f"$player.Open([Uri]'{abs_path}'); "
        "$player.Play(); "
        "Start-Sleep -Milliseconds 600; "
        "while ($player.NaturalDuration.HasTimeSpan -and $player.Position -lt $player.NaturalDuration.TimeSpan) { "
        "Start-Sleep -Milliseconds 200 }; "
        "$player.Close()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=False)

async def main():
    text = " ".join(sys.argv[1:]).strip()
    if not text:
        return
    os.makedirs(AUDIO_DIR, exist_ok=True)
    filepath = os.path.join(AUDIO_DIR, make_filename(text))
    if not os.path.exists(filepath) or os.path.getsize(filepath) == 0:
        ok = await try_edge_tts(text, filepath)
        if not ok:
            fallback_gtts(text, filepath)
    play_mp3_windows(filepath)

if __name__ == "__main__":
    asyncio.run(main())
