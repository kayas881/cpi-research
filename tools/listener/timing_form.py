"""Local retrospective timing questions, separate from sealed prefix labels."""
import tkinter as tk
from tkinter import ttk
import wave

from review_state import (HELP_OPTIONS, check_assistance, read_audio, seconds_to_frame,
                          validate_event, file_digest)

QUESTIONS = {
    "sufficient_evidence": "When could you first tell there was a mistake using only words heard by then?",
    "appropriate_intervention": "When would speaking up have been helpful? Allow time for self-correction.",
}
RANGE = "Time range"
UNKNOWN = "Can't tell"
NONE = "No appropriate moment"


def answer(kind: str, choice: str, left: str, right: str, case: dict) -> dict:
    if choice not in (RANGE, UNKNOWN) and not (kind == "appropriate_intervention" and choice == NONE):
        raise ValueError("Choose an answer for each question.")
    bounded = choice == RANGE
    if not bounded and (left.strip() or right.strip()):
        raise ValueError("Clear unused times or select Time range.")
    start, end = (seconds_to_frame(x, case["sample_rate"]) if bounded else None for x in (left, right))
    event = dict(kind=kind, bounded=bounded, start_frame=start, end_frame=end,
                 details=choice, timing_choice=choice)
    validate_event(event, case["cutoffs"][-1])
    if bounded and start == end:
        raise ValueError("Give a range, including any uncertainty.")
    return event


def ask(window, path, case, kinds, *, followup=False, on_play=None):
    import sounddevice as sd
    from review import Player
    player = Player(sd)
    if file_digest(path) != case["audio_sha256"]:
        raise ValueError("Recording hash mismatch.")
    box = tk.Toplevel(window)
    box.title("Full recording review • " + case["case"])
    box.transient(window)
    panel = ttk.Frame(box, padding=16)
    panel.pack()
    label = lambda text: ttk.Label(panel, text=text, wraplength=610).pack(anchor="w", pady=4)
    label("Looking back at the full recording. Use a wider range if unsure. These answers cannot change earlier listening steps.")
    rate, end = case["sample_rate"], case["cutoffs"][-1]
    label(f"Recording length {end/rate:.3f} seconds. Replay from the selected position.")
    pos = tk.DoubleVar()
    tk.Scale(panel, from_=0, to=(end-1)/rate, resolution=0.01, variable=pos,
             orient="horizontal", length=550).pack()
    status = tk.StringVar()
    attempts = []

    def play():
        try:
            start = min(end-1, round(pos.get()*rate))
            pcm = read_audio(path, rate, start, end)
            if on_play:
                on_play(start, end)
            player.start(pcm, rate, start)
            attempts.append([start, end])
            status.set(f"Playback requested from {start/rate:.2f} s.")
        except (OSError, ValueError, sd.PortAudioError, wave.Error) as exc:
            status.set(str(exc))

    row = ttk.Frame(panel)
    row.pack(anchor="w")
    ttk.Button(row, text="Play from slider", command=play).pack(side="left")
    ttk.Button(row, text="Stop", command=player.close).pack(side="left")
    def tick():
        if player.stream is not None:
            start, stop = attempts[-1]
            status.set(f"Playhead {player.position(rate, start, stop)/rate:.2f} s")
            if player.finished.is_set():
                player.close()
                if player.failed:
                    status.set("Audio interrupted. Please replay.")
        box.after(65, tick)
    tick()
    fields = {}
    for kind in kinds:
        label(QUESTIONS[kind])
        row = ttk.Frame(panel)
        row.pack(anchor="w")
        options = [RANGE, UNKNOWN] + ([NONE] if kind == "appropriate_intervention" else [])
        choice = ttk.Combobox(row, values=options, state="readonly", width=25)
        choice.pack(side="left")
        fields[kind] = [choice]
        for title in ("From (s)", "To (s)"):
            ttk.Label(row, text=title, padding=5).pack(side="left")
            field = ttk.Entry(row, width=8)
            field.pack(side="left")
            fields[kind].append(field)
    if followup:
        label("Did anyone or any AI help decide these new timing answers?")
        help_box = ttk.Combobox(panel, values=list(HELP_OPTIONS.values()), state="readonly", width=42)
        help_box.pack(anchor="w")
        label("Notes • include what help you received, or any disagreement with the earlier review.")
        notes = ttk.Entry(panel, width=75)
        notes.pack()
    result = {}
    def accept():
        try:
            events = [answer(k, *(v.get() for v in values), case) for k, values in fields.items()]
            if followup:
                help_key = next((k for k,v in HELP_OPTIONS.items() if v == help_box.get()), "")
                check_assistance(help_key, notes.get())
                result.update(outside_assistance=help_key, notes=notes.get().strip())
            result.update(events=events, playback_requests=attempts)
            box.destroy()
        except ValueError as exc:
            player.close()
            status.set(str(exc))
    ttk.Label(panel, textvariable=status, wraplength=580).pack(pady=6)
    ttk.Button(panel, text="Save timing addendum" if followup else "Add to review", command=accept).pack()
    box.grab_set()
    window.wait_window(box)
    player.close()
    return result
