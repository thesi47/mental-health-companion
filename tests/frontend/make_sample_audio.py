"""Create sample clips for manual testing (FE-009 / FE-011). Dummy sound only.

Usage:  python tests/frontend/make_sample_audio.py [output_folder]
Default folder: <system temp>/mhc_audio  (outside the repo, nothing to commit)
"""
import math
import struct
import sys
import tempfile
import wave
from pathlib import Path


def write_tone(path: Path, seconds: float, rate: int = 16000) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = (int(9000 * math.sin(2 * math.pi * 220 * i / rate)) for i in range(int(seconds * rate)))
        w.writeframes(b"".join(struct.pack("<h", s) for s in frames))


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "mhc_audio"
    out.mkdir(parents=True, exist_ok=True)
    write_tone(out / "valid_3s.wav", 3)
    write_tone(out / "too_long_35s.wav", 35)
    (out / "empty.wav").write_bytes(b"")
    (out / "text_renamed.wav").write_text("this is text, not audio")
    (out / "notes.txt").write_text("wrong file type")
    print(f"Sample files written to: {out}")


if __name__ == "__main__":
    main()
