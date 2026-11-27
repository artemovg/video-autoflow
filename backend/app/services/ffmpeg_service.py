import json
import re
import subprocess
from pathlib import Path
from typing import List, Tuple
from app.core.models import ClipSegment


def probe_video(video_path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    v_stream = next((s for s in data["streams"] if s["codec_type"] == "video"), {})
    fps_str = v_stream.get("r_frame_rate", "30/1")
    num, den = fps_str.split("/")
    fps = float(num) / float(den) if float(den) else 30.0
    return {
        "duration": float(data["format"].get("duration", 0.0)),
        "width": int(v_stream.get("width", 1920)),
        "height": int(v_stream.get("height", 1080)),
        "fps": fps,
    }


def extract_audio(video_path: Path, audio_out: Path) -> Path:
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(audio_out),
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    return audio_out


def detect_non_silent_clips(
    video_path: Path,
    total_duration: float,
    noise_db: float = -35.0,
    min_silence_dur: float = 0.5,
) -> List[ClipSegment]:
    cmd = [
        "ffmpeg",
        "-i", str(video_path),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence_dur}",
        "-f", "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    stderr = res.stderr

    starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", stderr)]

    silences: List[Tuple[float, float]] = []
    for i, s_start in enumerate(starts):
        s_end = ends[i] if i < len(ends) else total_duration
        silences.append((s_start, s_end))

    clips: List[ClipSegment] = []
    cursor = 0.0
    for s_start, s_end in silences:
        if s_start - cursor > 0.15:
            clips.append(ClipSegment(source_start=cursor, source_end=s_start, label="Speech"))
        cursor = max(cursor, s_end)

    if total_duration - cursor > 0.15:
        clips.append(ClipSegment(source_start=cursor, source_end=total_duration, label="Speech"))

    if not clips:
        clips.append(ClipSegment(source_start=0.0, source_end=total_duration, label="Full"))
    return clips


def render_timeline_mp4(
    source_video: Path,
    clips: List[ClipSegment],
    output_path: Path,
    vertical_crop: bool = False,
) -> Path:
    filter_parts = []
    concat_inputs = []
    for i, clip in enumerate(clips):
        v_chain = f"[0:v]trim=start={clip.source_start}:end={clip.source_end},setpts=PTS-STARTPTS"
        if vertical_crop:
            v_chain += ",crop=ih*9/16:ih,scale=1080:1920"
        v_chain += f"[v{i}]"

        a_chain = f"[0:a]atrim=start={clip.source_start}:end={clip.source_end},asetpts=PTS-STARTPTS[a{i}]"
        filter_parts.append(v_chain)
        filter_parts.append(a_chain)
        concat_inputs.append(f"[v{i}][a{i}]")

    concat_str = "".join(concat_inputs) + f"concat=n={len(clips)}:v=1:a=1[outv][outa]"
    filter_parts.append(concat_str)
    filter_complex = ";".join(filter_parts)

    cmd = [
        "ffmpeg", "-y",
        "-i", str(source_video),
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_path),
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    return output_path
