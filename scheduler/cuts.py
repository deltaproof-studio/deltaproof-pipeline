import json
from pathlib import Path

from prepare_remotion_props import boundaries, write_srt


def main():
    ep = Path(Path("current.txt").read_text().strip())
    data = json.loads((ep / "audio/timing.json").read_text())
    duration = data["duration_sec"]
    scenes = json.loads((ep / "storyboard.json").read_text())["scenes"]
    if not 170 <= duration < 480:
        raise ValueError("Runtime")
    words = data["words"]
    edges = boundaries(scenes, words, duration)
    (ep / "renders").mkdir(exist_ok=True)
    write_srt(ep / "renders/captions.srt", words, delay=0)
    (ep / "cuts.json").write_text(json.dumps({"edges": edges, "words": words}))


if __name__ == "__main__":
    main()
