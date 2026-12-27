from pathlib import Path
import subprocess


def cut_clip(
    input_path: str,
    output_path: str,
    start_sec: float,
    end_sec: float,
) -> Path:
    duration = end_sec - start_sec
    if duration <= 0:
        raise ValueError("end_sec must be greater than start_sec")

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        str(start_sec),
        "-i",
        input_path,
        "-t",
        str(duration),
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        str(out),
    ]
    subprocess.run(cmd, check=True)
    return out