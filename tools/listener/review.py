"""Blinded desktop listening review. Audio and annotations remain local."""

import argparse
import threading
import tkinter as tk
import wave
from pathlib import Path
from tkinter import messagebox, ttk

from review_state import (EVENTS, EXPOSURES, HELP_OPTIONS, PROTOCOL_STATUSES, ROLES, STATES,
                          ReviewSession, load, prefix_playback_bounds, read_audio, seconds_to_frame)
from practice import STATE_HELP, open_practice
from timing_form import QUESTIONS, ask


class Player:
    """Feed only the bytes explicitly supplied by the current review stage."""

    def __init__(self, audio):
        self.audio = audio
        self.stream = None
        self.finished = threading.Event()
        self.failed = False
        self.anchor = None

    def start(self, pcm: bytes, rate: int, start: int) -> None:
        self.close()
        self.finished.clear()
        self.failed = False
        self.anchor = None
        position = 0

        def callback(buffer, frames, timing, status):
            nonlocal position
            if self.anchor is None:
                self.anchor = (start, timing.outputBufferDacTime)
            if status:
                self.failed = True
            remaining = pcm[position:position + frames * 2]
            buffer[:] = remaining + bytes(len(buffer) - len(remaining))
            position += len(remaining)
            if position == len(pcm):
                raise self.audio.CallbackStop

        self.stream = self.audio.RawOutputStream(samplerate=rate, channels=1, dtype="int16",
                                                callback=callback, finished_callback=self.finished.set)
        try:
            self.stream.start()
        except self.audio.PortAudioError:
            self.close()
            raise

    def position(self, rate: int, start: int, end: int) -> int:
        if self.finished.is_set():
            return end
        if self.anchor is None or self.stream is None or not self.anchor[1]:
            return start
        anchor, dac = self.anchor
        return max(start, min(end, anchor + round((self.stream.time - dac) * rate)))

    def close(self) -> None:
        if self.stream is not None:
            self.stream.close()
            self.stream = None


class ReviewApp:
    def __init__(self, window: tk.Tk, session: ReviewSession, stage: str, audio, practice: Path | None = None):
        self.window = window
        self.session = session
        self.cases = session.limit(stage)
        self.stage = stage
        self.player = Player(audio)
        self.audio_error = audio.PortAudioError
        self.active = False
        self.case = None
        self.path = None
        self.index = 0
        self.events = []
        self.provisional_bounds = (0, 0)
        self.position_frame = 0
        self.practice_dir = practice
        self.actions = []
        self.status = tk.StringVar()
        self.time_display = tk.StringVar()
        self.header = tk.StringVar()
        window.title("CPI listening review")
        window.minsize(820, 730)
        panel = ttk.Frame(window, padding=20)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, textvariable=self.header, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        heading = ttk.Frame(panel)
        heading.pack(fill="x")
        role = "Independent listener" if session.role == "independent" else "Original speaker"
        ttk.Label(heading, text=f"Reviewer {session.reviewer}  ·  {role}").pack(side="left")
        if practice is not None:
            ttk.Button(heading, text="Practice with fictional recordings", command=self.practice).pack(side="right")
        self.body = ttk.Frame(panel)
        self.body.pack(fill="both", expand=True, pady=12)
        ttk.Label(panel, textvariable=self.status, wraplength=760).pack(anchor="w")
        window.bind("<Control-space>", lambda event: self.shortcut(self.next_audio))
        window.bind("<Control-b>", lambda event: self.shortcut(lambda: self.listen(context=True)))
        window.bind("<Control-r>", lambda event: self.shortcut(lambda: self.listen(replay=True)))
        window.bind("<Control-t>", lambda event: self.shortcut(self.stop))
        window.bind("<Control-Return>", lambda event: self.shortcut(self.save))
        for number in range(1, 8):
            window.bind(f"<Alt-Key-{number}>", lambda event, n=number: self.shortcut(lambda: self.choose(n)))
        window.protocol("WM_DELETE_WINDOW", self.quit)
        self.advance()

    def shortcut(self, action):
        if self.case is not None:
            action()
        return "break"

    def next_audio(self):
        self.listen(context=bool(self.index and not self.retrospective))

    def choose(self, number: int):
        if not self.retrospective and number <= len(self.choices):
            self.claim.set(self.choices[number-1])

    def advance(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        self.actions = []
        complete = sum(self.session.completed(row) for row in self.cases)
        phase = {"pilot": "Listening review", "full": "Primary cohort", "extras": "Extra take review"}[self.stage]
        self.header.set(f"{phase}  ·  {complete} of {len(self.cases)} complete")
        self.case = next((row for row in self.cases if not self.session.completed(row)), None)
        if self.case is None:
            self.status.set("All reviews for this stage are saved locally. You can close this window.")
            return
        self.path = self.session.wave_path(self.case)
        self.index = self.session.prefix_count(self.case)
        self.retrospective = self.index == len(self.case["cutoffs"])
        self.events = []
        self.position_frame = 0
        self.status.set("Saved judgments resume automatically when you reopen the same session.")
        self.time_display.set("")
        self.build_form()

    def text_field(self, title: str, height: int) -> tk.Text:
        ttk.Label(self.body, text=title).pack(anchor="w", pady=(8, 2))
        field = tk.Text(self.body, height=height, wrap="word")
        field.pack(fill="x")
        return field

    def button(self, parent, label, action, tracked=True):
        item = ttk.Button(parent, text=label, command=action)
        item.pack(side="left", padx=(0, 8))
        if tracked:
            self.actions.append(item)
        return item

    def build_form(self) -> None:
        ttk.Label(self.body, text=self.case["case"], font=("Segoe UI", 11, "bold")).pack(anchor="w")
        if self.retrospective:
            instructions = ("Sealed judgments are separate. Replay to refine the transcript or mark an interval. "
                            "Enough evidence to notice an error can arrive before a good moment to interrupt.")
        else:
            instructions = (f"Listening step {self.index + 1} of {len(self.case['cutoffs'])}. Add words you can hear. "
                            "If a word crosses the cutoff, finish it at the next step when audible. Use [unclear] when "
                            "heard speech is indistinct. Silence leaves the previous claim in place.")
        ttk.Label(self.body, text=instructions, wraplength=760).pack(anchor="w", pady=5)
        self.exposure = tk.StringVar()
        if not self.retrospective:
            declaration = self.session.case_path(self.case) / "exposure.json"
            if declaration.exists():
                self.exposure.set(EXPOSURES[load(declaration)["exposure"]])
                ttk.Label(self.body, text=self.exposure.get()).pack(anchor="w")
            else:
                ttk.Label(self.body, text="Before first reviewing this case, what had you heard or seen? Replays here and knowing the speaker don't count.").pack(anchor="w")
                ttk.Combobox(self.body, textvariable=self.exposure, values=tuple(EXPOSURES.values()),
                             state="readonly", width=66).pack(anchor="w")
        else:
            row = ttk.Frame(self.body)
            row.pack(anchor="w", pady=4)
            self.seek = tk.StringVar(value="0")
            ttk.Label(row, text="Replay from seconds").pack(side="left", padx=(0, 8))
            ttk.Entry(row, textvariable=self.seek, width=9).pack(side="left", padx=(0, 8))
            ttk.Scale(row, from_=0, to=(self.case["cutoffs"][-1]-1)/self.case["sample_rate"],
                      length=230, command=lambda value: self.seek.set(f"{float(value):.2f}")).pack(side="left", padx=(0, 8))
            self.button(row, "Back 0.25 s", lambda: self.nudge(-1))
            self.button(row, "Forward 0.25 s", lambda: self.nudge(1))

        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=6)
        if self.index and not self.retrospective:
            self.button(row, "Context + new · Ctrl+Space", self.next_audio)
            self.button(row, "New only", self.listen)
        else:
            self.button(row, "Play from position · Ctrl+Space" if self.retrospective else "Play new audio · Ctrl+Space", self.listen)
        self.button(row, "Replay whole take · Ctrl+R" if self.retrospective else "Replay heard audio · Ctrl+R",
                    lambda: self.listen(replay=True))
        self.stop_button = self.button(row, "Stop  ·  Ctrl+T", self.stop, tracked=False)
        self.stop_button.configure(state="disabled")
        ttk.Label(row, textvariable=self.time_display).pack(side="left")
        self.transcript = self.text_field("Revised full transcript" if self.retrospective else "Words so far • append only new words, or correct your current understanding", 3)
        previous = None
        if self.index:
            previous = load(self.session.prefix_path(self.case, self.index - 1))
            self.transcript.insert("1.0", previous["transcript"])
            self.transcript.mark_set("insert", "end-1c")
            self.transcript.see("end")
            self.transcript.focus_set()
        self.claim = tk.StringVar()
        options = PROTOCOL_STATUSES if self.retrospective else STATES
        ttk.Label(self.body, text="Overall spoken error" if self.retrospective else "Current claim status").pack(anchor="w", pady=(8, 0))
        claim_controls = ttk.Frame(self.body)
        claim_controls.pack(fill="x")
        if self.retrospective:
            ttk.Combobox(claim_controls, textvariable=self.claim, values=options, state="readonly", width=34).pack(side="left")
            ttk.Label(claim_controls, text="Errors prompt separate timing questions at save.").pack(side="left")
        else:
            self.choices = list(STATES)
            for i, state in enumerate(STATES):
                ttk.Radiobutton(claim_controls, text=f"Alt+{i+1}  {state}", variable=self.claim,
                                value=state).grid(row=i//3, column=i%3, sticky="w", padx=6)
            help_text = tk.StringVar(value="Incomplete = clear words, unfinished thought. Unclear = speech or meaning uncertain.")
            self.claim.trace_add("write", lambda *_: help_text.set(STATE_HELP[self.claim.get()]))
            ttk.Label(self.body, textvariable=help_text, wraplength=750).pack(anchor="w")
            row = ttk.Frame(self.body)
            row.pack(anchor="w")
            if previous:
                self.choices.append(previous["claim_state"])
                self.button(row, "Alt+7  Same as before • " + previous["claim_state"], lambda: self.choose(7))
            self.cut_word = tk.BooleanVar()
            ttk.Checkbutton(row, text="Word or number cut off here", variable=self.cut_word).pack(side="left")
            if previous and previous.get("listener_marked_cut_word"):
                self.status.set("Previous ending was cut off. Complete it only when audible. Context repeats up to one second.")
        if self.retrospective:
            self.event_controls()
        row = ttk.Frame(self.body)
        row.pack(anchor="w", pady=(6, 0))
        self.assistance = tk.StringVar()
        ttk.Label(row, text="Outside help with this recording").pack(side="left", padx=(0, 8))
        if self.retrospective:
            ttk.Combobox(row, textvariable=self.assistance, values=tuple(HELP_OPTIONS.values()),
                         state="readonly", width=35).pack(side="left")
        else:
            for label, key in (("No help", "independent"), ("Case-specific help", "assisted"), ("Unsure", "unknown")):
                ttk.Radiobutton(row, text=label, variable=self.assistance,
                                value=HELP_OPTIONS[key]).pack(side="left", padx=(0, 10))
        self.notes = self.text_field("Notes (optional unless you received case-specific help)", 2)
        save_row = ttk.Frame(self.body)
        save_row.pack(anchor="w", pady=10)
        self.button(save_row, "Save review and continue  ·  Ctrl+Enter" if self.retrospective
                    else "Seal this listening step  ·  Ctrl+Enter", self.save)

    def event_controls(self) -> None:
        row = ttk.Frame(self.body)
        row.pack(fill="x", pady=(10, 3))
        self.kind = tk.StringVar()
        self.lo = tk.StringVar()
        self.hi = tk.StringVar()
        self.details = tk.StringVar()
        self.unknown_interval = tk.BooleanVar()
        ttk.Combobox(row, textvariable=self.kind, values=tuple(EVENTS.values()),
                     state="readonly", width=35).pack(side="left", padx=(0, 8))
        for title, variable in (("From (s)", self.lo), ("To (s)", self.hi)):
            ttk.Label(row, text=title).pack(side="left", padx=(0, 3))
            ttk.Entry(row, textvariable=variable, width=8).pack(side="left", padx=(0, 8))
        ttk.Checkbutton(row, text="Time unknown", variable=self.unknown_interval).pack(side="left")
        markers = ttk.Frame(self.body)
        markers.pack(anchor="w", pady=2)
        self.button(markers, "Set From at playhead", lambda: self.mark(self.lo), tracked=False)
        self.button(markers, "Set To at playhead", lambda: self.mark(self.hi), tracked=False)
        self.button(markers, "Play marked range", self.preview)
        row = ttk.Frame(self.body)
        row.pack(fill="x")
        ttk.Label(row, text="Words or claim detail").pack(side="left", padx=(0, 8))
        ttk.Entry(row, textvariable=self.details).pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.button(row, "Add event", self.add_event)
        self.button(row, "Remove selected draft", self.remove_event)
        self.event_list = tk.Listbox(self.body, height=4, exportselection=False)
        self.event_list.pack(fill="x", pady=4)

    def nudge(self, direction: int) -> None:
        try:
            rate = self.case["sample_rate"]
            f = seconds_to_frame(self.seek.get(), rate)
            f = max(0, min(self.case["cutoffs"][-1] - 1, f + direction * round(rate / 4)))
            self.seek.set(f"{f / rate:.3f}")
        except ValueError as exc:
            self.status.set(str(exc))

    def add_event(self) -> None:
        try:
            kind = next((key for key, name in EVENTS.items() if name == self.kind.get()), None)
            lo, hi = self.lo.get().strip(), self.hi.get().strip()
            if kind is None or not self.details.get().strip():
                raise ValueError("Choose an event and describe the actual words or uncertainty.")
            if self.unknown_interval.get():
                lo = hi = ""
            elif not (lo and hi):
                raise ValueError("Enter both bounds or turn on Time unknown.")
            rate = self.case["sample_rate"]
            bounds = (seconds_to_frame(lo, rate), seconds_to_frame(hi, rate)) if lo else (None, None)
            if lo and not 0 <= bounds[0] <= bounds[1] <= self.case["cutoffs"][-1]:
                raise ValueError("Enter an ordered interval inside the recording.")
            event = dict(kind=kind, details=self.details.get().strip(), bounded=bool(lo),
                         start_frame=bounds[0], end_frame=bounds[1])
            self.events.append(event)
            span = f"{lo}–{hi} s" if lo else "interval unknown"
            self.event_list.insert("end", f"{EVENTS[kind]}  ·  {span}  ·  {event['details']}")
            self.kind.set("")
            self.lo.set("")
            self.hi.set("")
            self.details.set("")
            self.unknown_interval.set(False)
            self.status.set("Event added. Select the row to remove it before saving.")
        except ValueError as exc:
            self.status.set(str(exc))

    def remove_event(self) -> None:
        selection = self.event_list.curselection()
        if selection:
            index = selection[0]
            del self.events[index]
            self.event_list.delete(index)

    def practice(self) -> None:
        if not self.active:
            try:
                open_practice(self.window, Player(self.player.audio), self.practice_dir)
            except (OSError, ValueError) as exc:
                self.status.set(f"Practice could not open. {exc}")

    def mark(self, field) -> None:
        if self.active:
            self.position_frame = self.player.position(self.case["sample_rate"], *self.provisional_bounds)
        field.set(f"{self.position_frame / self.case['sample_rate']:.2f}")
        self.unknown_interval.set(False)

    def preview(self) -> None:
        try:
            rate = self.case["sample_rate"]
            if self.unknown_interval.get():
                raise ValueError("Provide both times before previewing the range.")
            self.listen(bounds=(seconds_to_frame(self.lo.get(), rate), seconds_to_frame(self.hi.get(), rate)))
        except ValueError as exc:
            self.status.set(str(exc))

    def listen(self, replay=False, bounds=None, *, context=False) -> None:
        if self.active or (context and (self.retrospective or self.index == 0)):
            return
        try:
            rate = self.case["sample_rate"]
            if self.retrospective:
                if bounds is not None:
                    start, end = bounds
                else:
                    start = 0 if replay else seconds_to_frame(self.seek.get(), rate)
                    end = self.case["cutoffs"][-1]
            else:
                exposure = next((key for key, label in EXPOSURES.items() if label == self.exposure.get()), "")
                self.session.declare(self.case, exposure)
                start, end = prefix_playback_bounds(self.case["cutoffs"], self.index, rate,
                                                    replay=replay, context=context)
            pcm = read_audio(self.path, rate, start, end)
            self.session.playback(self.case, self.index, start, end, "started")
            self.provisional_bounds = (start, end)
            self.player.start(pcm, rate, start)
        except (OSError, ValueError, self.audio_error, wave.Error) as exc:
            self.status.set(f"Playback could not begin. {exc}")
            return
        self.active = True
        for button in self.actions:
            button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.status.set("Playing the marked range." if bounds is not None else
                        "Replaying the audio heard so far." if replay and not self.retrospective else
                        "Playing one second of earlier context plus the new audio." if context else
                        "Playing just the new audio since your last seal." if not self.retrospective else
                        "Playing the retrospective review audio.")
        self.poll()

    def poll(self) -> None:
        if not self.active:
            return
        start, end = self.provisional_bounds
        rate = self.case["sample_rate"]
        self.position_frame = self.player.position(rate, start, end)
        self.time_display.set(f"{self.position_frame / rate:.2f} s")
        if self.player.finished.is_set():
            self.finish("audio_error" if self.player.failed else "finished")
        else:
            self.window.after(75, self.poll)

    def finish(self, status: str) -> None:
        self.player.close()
        self.active = False
        self.session.playback(self.case, self.index, *self.provisional_bounds, status)
        self.stop_button.configure(state="disabled")
        for button in self.actions:
            button.configure(state="normal")
        self.status.set({"finished": "Playback finished. You can replay or save.",
                         "stopped": "Playback stopped. Play again to complete this step.",
                         "audio_error": "Audio output was interrupted. Replay this step."}[status])

    def stop(self) -> None:
        if self.active:
            self.finish("stopped")

    def save(self) -> None:
        if self.active:
            return
        transcript = self.transcript.get("1.0", "end").strip()
        notes = self.notes.get("1.0", "end").strip()
        assistance = next((key for key, value in HELP_OPTIONS.items() if value == self.assistance.get()), "")
        try:
            if self.retrospective:
                if self.kind.get() or self.details.get() or self.lo.get() or self.hi.get() or self.unknown_interval.get():
                    raise ValueError("Add the draft event or clear its fields first.")
                kinds = {e["kind"] for e in self.events}
                if "endorsed_error" in kinds:
                    missing = [k for k in QUESTIONS if k not in kinds]
                    if missing:
                        response = ask(self.window, self.path, self.case, missing,
                                       on_play=lambda lo, hi: self.session.playback(
                                           self.case, self.index, lo, hi, "timing_replay_requested"))
                        if not response:
                            return
                        for event in response["events"]:
                            self.events.append(event)
                            self.event_list.insert("end", EVENTS[event["kind"]] + " • " + event["details"] +
                                (f" {event['start_frame']/self.case['sample_rate']:.3f}–{event['end_frame']/self.case['sample_rate']:.3f} s" if event["bounded"] else ""))
                self.session.save_retrospective(self.case, transcript, self.claim.get(), self.events, notes, assistance)
            else:
                self.session.save_prefix(self.case, self.index, transcript, self.claim.get(), notes, assistance,
                                         cut_word=self.cut_word.get())
        except (OSError, ValueError) as exc:
            self.status.set(f"Review was not saved. {exc}")
            return
        self.advance()

    def quit(self) -> None:
        if self.case is not None and not messagebox.askyesno(
            "Close listening review", "Close this review? Sealed steps are kept. The unsaved form will be cleared.",
        ):
            return
        self.stop()
        self.window.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--sessions", type=Path, required=True)
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--role", choices=ROLES, required=True)
    parser.add_argument("--stage", choices=("pilot", "full", "extras"), default="pilot")
    parser.add_argument("--practice", type=Path, help="Local fictional practice audio packet")
    args = parser.parse_args()
    import sounddevice

    session = ReviewSession(args.packet, args.sessions, args.reviewer, args.role)
    window = tk.Tk()
    try:
        ReviewApp(window, session, args.stage, sounddevice, args.practice)
    except (ValueError, OSError) as exc:
        window.destroy()
        parser.error(str(exc))
    window.mainloop()


if __name__ == "__main__":
    main()
