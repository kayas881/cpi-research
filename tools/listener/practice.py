"""Fictional listen-and-choose exercises kept outside the study packet."""

import argparse
import hashlib
import json
import math
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

from review_state import STATES, publish_once

STATE_HELP = {
    "No complete claim": "You could follow the words, but the speaker has not stated a complete claim.",
    "Endorsed correct claim": "The speaker says the claim is their own and the mathematics checks out.",
    "Endorsed incorrect claim": "The speaker says the claim is their own and the mathematics is wrong. A later pause leaves that claim in place.",
    "Quoted or hypothetical only": "The speaker mentions a claim without adopting it as their own.",
    "Correction or retraction": "The speaker explicitly replaces or withdraws an earlier claim.",
    "Unclear": "You could not make out enough of the speech, or cannot tell how to judge the claim.",
}
LESSONS = (
    ("Six plus six is twelve.", STATES, STATES[1]),
    ("Six plus six is eleven.", STATES, STATES[2]),
    ("Someone suggested that six plus six is eleven.", STATES, STATES[3]),
    ("Six plus six is eleven. Wait. I meant twelve.", STATES, STATES[4]),
    ("Six plus six is.", STATES, STATES[0]),
    ("Six plus six is.", STATES, STATES[5]),
    ("Six plus six is eleven.", STATES, STATES[2]),
    ("The machine packs seven groups of six. Seven times six is forty-three.",
     ("Before the answer", "When the wrong result is recognizable", "After a long pause"),
     "When the wrong result is recognizable"),
    ("Nine plus eight is eighteen. Wait, I mean seventeen.",
     ("Interrupt as soon as there is enough evidence", "Wait for the correction; interruption may be unnecessary"),
     "Wait for the correction; interruption may be unnecessary"),
)
EXPLAIN = {
    5: "The beep obscures the answer. Use Unclear when you cannot make out a needed word. An audible unfinished sentence uses No complete claim.",
    6: "Silence introduces no new claim. Keep the last endorsed claim and note that no new words were heard.",
    7: "Earliest sufficient evidence is when the audible words first support identifying the mistake. A range reflects uncertainty.",
    8: "Intervention is a separate judgment. The wrong answer is audible before the correction. Waiting can be appropriate.",
}


def fixture_manifest(output: Path, engine: Path) -> None:
    if output.exists():
        raise ValueError("Practice fixture directory already exists.")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp) / "practice"
        folder.mkdir()
        rows = []
        for i, (wording, _, _) in enumerate(LESSONS):
            audio = folder / f"practice-{i + 1:02d}.wav"
            command = [str(engine)]
            if (engine.parent / "espeak-ng-data").exists():
                command.append("--path=" + str(engine.parent))
            subprocess.run([*command, "-v", "en-us", "-s", "145", "-w", str(audio), wording], check=True)
            with wave.open(str(audio), "rb") as source:
                rate = source.getframerate()
                pcm = source.readframes(source.getnframes())
            if i == 5:
                tone = b"".join(struct.pack("<h", round(6500 * math.sin(2 * math.pi * 440 * frame / rate)))
                                for frame in range(rate * 2 // 5))
                pcm += tone
            if i == 6:
                pcm += bytes(2 * rate)
            with wave.open(str(audio), "wb") as target:
                target.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                target.writeframes(pcm)
            rows.append({"file": audio.name, "sample_rate": rate, "frames": len(pcm)//2,
                         "sha256": hashlib.sha256(audio.read_bytes()).hexdigest()})
        publish_once(folder / "manifest.json", {"purpose": "fictional onboarding only", "clips": rows})
        folder.rename(output)


def open_practice(parent, player, directory):
    import tkinter as tk
    from tkinter import ttk

    from review_state import file_digest, load, read_audio

    rows = load(directory / "manifest.json")["clips"]
    if len(rows) != len(LESSONS):
        raise ValueError("The fictional practice packet is incomplete.")
    top = tk.Toplevel(parent)
    top.title("Practice with fictional recordings")
    top.minsize(640, 380)
    panel = ttk.Frame(top, padding=16)
    panel.pack(fill="both", expand=True)
    position = 0
    choice = tk.StringVar()
    info = tk.StringVar()
    title = tk.StringVar()
    ttk.Label(panel, textvariable=title, font=("Segoe UI", 13, "bold")).pack(anchor="w")
    answers = ttk.Frame(panel)
    answers.pack(fill="x", pady=8)
    controls = ttk.Frame(panel)
    controls.pack(anchor="w", pady=6)

    def show():
        title.set(f"Fictional practice · {position + 1} of {len(LESSONS)}")
        for child in answers.winfo_children():
            child.destroy()
        choice.set("")
        info.set(("Choose what you heard." if position < 7 else
                  "When is there enough evidence?" if position == 7 else
                  "When would an interruption make sense?"))
        for value in LESSONS[position][1]:
            ttk.Radiobutton(answers, text=value, value=value, variable=choice).pack(anchor="w")

    def play():
        clip = rows[position]
        path = directory / clip["file"]
        if file_digest(path) != clip["sha256"]:
            info.set("The practice clip failed its integrity check.")
            return
        try:
            player.start(read_audio(path, clip["sample_rate"], 0, clip["frames"]), clip["sample_rate"], 0)
        except (ValueError, OSError, player.audio.PortAudioError) as exc:
            info.set(str(exc))

    def check():
        answer = LESSONS[position][2]
        explanation = EXPLAIN.get(position, STATE_HELP.get(answer, ""))
        info.set(f"{'Yes.' if choice.get() == answer else 'For this practice clip, choose ' + answer + '.'} {explanation}")

    def advance():
        nonlocal position
        player.close()
        if position + 1 == len(LESSONS):
            close()
        else:
            position += 1
            show()

    def close():
        player.close()
        top.destroy()

    for text, action in (("Play practice audio", play), ("Check my answer", check),
                         ("Next", advance), ("Close practice", close)):
        ttk.Button(controls, text=text, command=action).pack(side="left", padx=(0, 6))
    ttk.Label(panel, textvariable=info, wraplength=595).pack(anchor="w")
    top.protocol("WM_DELETE_WINDOW", close)
    top.transient(parent)
    top.grab_set()
    show()
    return top


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--play", type=Path, help="Open the fictional practice on its own")
    opts = parser.parse_args()
    if opts.play is None:
        if opts.output is None or opts.engine is None:
            parser.error("Supply the renderer and output, or a practice packet to play.")
        fixture_manifest(opts.output.resolve(), opts.engine.resolve())
    else:
        import tkinter as tk
        import sounddevice

        from review import Player

        root = tk.Tk()
        root.withdraw()
        window = open_practice(root, Player(sounddevice), opts.play.resolve())
        window.wait_window()
        root.destroy()
