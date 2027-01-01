"""Post-processes rendered MP4s:
1. Mixes procedural ambient SFX bed (sfx_bed.wav) at -30 dB under narration.
2. Normalizes final audio to -14 LUFS.
3. Prepends Frame 0 thumbnail (exact 1 frame = 1/30s, silent) on master-16x9.mp4
   and short-01.mp4 using renders/thumbnail.png and renders/thumbnail-short.png.
4. Validates final streams via ffprobe.
"""
import argparse
import json
import subprocess
from pathlib import Path


def probe(path: Path) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        text=True,
    )
    return json.loads(out)


def has_audio_stream(meta: dict) -> bool:
    return any(s.get("codec_type") == "audio" for s in meta.get("streams", []))


def make_frame0_clip(img_path: Path, clip_path: Path, width: int, height: int, with_silent_audio: bool):
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", "0.033333", "-i", str(img_path),
    ]
    if with_silent_audio:
        cmd += ["-f", "lavfi", "-t", "0.033333", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
    cmd += [
        "-vf", f"scale={width}:{height},format=yuv420p",
        "-r", "30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p",
    ]
    if with_silent_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest"]
    cmd += [str(clip_path)]
    subprocess.run(cmd, check=True)


def concat_with_frame0(frame0: Path, body: Path, dst: Path, has_audio: bool):
    if has_audio:
        fc = "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]"
        maps = ["-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    else:
        fc = "[0:v][1:v]concat=n=2:v=1:a=0[v]"
        maps = ["-map", "[v]"]
    cmd = [
        "ffmpeg", "-y",
        "-i", str(frame0),
        "-i", str(body),
        "-filter_complex", fc,
        *maps,
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(dst),
    ]
    subprocess.run(cmd, check=True)


def process_long(src: Path, dst: Path, sfx_path: Path, thumb_path: Path, tmp_dir: Path):
    meta = probe(src)
    audio_present = has_audio_stream(meta)
    mixed = tmp_dir / "long-mixed.mp4"

    if audio_present and sfx_path.exists():
        # Mix procedural SFX bed at -30 dB under narration, then normalize to -14 LUFS
        fc = "[1:a]volume=-30dB[sfx];[0:a][sfx]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        cmd = [
            "ffmpeg", "-y",
            "-i", str(src), "-i", str(sfx_path),
            "-filter_complex", fc,
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(mixed),
        ]
    elif audio_present:
        cmd = [
            "ffmpeg", "-y", "-i", str(src),
            "-c:v", "copy",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(mixed),
        ]
    else:
        cmd = ["ffmpeg", "-y", "-i", str(src), "-c", "copy", str(mixed)]
    subprocess.run(cmd, check=True)

    if thumb_path.exists():
        f0 = tmp_dir / "frame0-long.mp4"
        make_frame0_clip(thumb_path, f0, 1920, 1080, with_silent_audio=audio_present)
        concat_with_frame0(f0, mixed, dst, has_audio=audio_present)
    else:
        subprocess.run(["ffmpeg", "-y", "-i", str(mixed), "-c", "copy", "-movflags", "+faststart", str(dst)], check=True)


def process_short(src: Path, dst: Path, thumb_short_path: Path, tmp_dir: Path):
    meta = probe(src)
    audio_present = has_audio_stream(meta)
    norm = tmp_dir / "short-norm.mp4"

    if audio_present:
        cmd = [
            "ffmpeg", "-y", "-i", str(src),
            "-c:v", "copy",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(norm),
        ]
        subprocess.run(cmd, check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-i", str(src), "-c", "copy", str(norm)], check=True)

    if thumb_short_path.exists():
        f0 = tmp_dir / "frame0-short.mp4"
        make_frame0_clip(thumb_short_path, f0, 1080, 1920, with_silent_audio=audio_present)
        concat_with_frame0(f0, norm, dst, has_audio=audio_present)
    else:
        subprocess.run(["ffmpeg", "-y", "-i", str(norm), "-c", "copy", "-movflags", "+faststart", str(dst)], check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", required=True, help="Path to episodes/<slug>")
    args = parser.parse_args()

    ep_dir = Path(args.episode)
    render_dir = ep_dir / "renders"
    tmp_dir = ep_dir / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    sfx_path = ep_dir / "audio" / "sfx_bed.wav"
    thumb_long = render_dir / "thumbnail.png"
    thumb_short = render_dir / "thumbnail-short.png"

    for mp4 in sorted(render_dir.glob("raw-*.mp4")):
        final_path = render_dir / mp4.name.replace("raw-", "")
        if "short" in final_path.name:
            process_short(mp4, final_path, thumb_short, tmp_dir)
        else:
            process_long(mp4, final_path, sfx_path, thumb_long, tmp_dir)
        meta = probe(final_path)
        dur = float(meta["format"]["duration"])
        if not has_audio_stream(meta) or ("short" in final_path.name and not 30 <= dur <= 56):
            raise RuntimeError("Missing audio or invalid Short duration")
        print(f"[QC PASS] {final_path.name}: {dur:.2f}s, streams={len(meta['streams'])}")


if __name__ == "__main__":
    main()
