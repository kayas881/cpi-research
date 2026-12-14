"""Immutable, local review records and pilot readiness."""

import hashlib
import json
import os
import re
import tempfile
import uuid
import wave
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

EXPOSURES = {
    "new": "I have not heard this take or seen its script or model results",
    "earlier_audio": "I heard this take outside this review before",
    "script_or_results": "I saw the script, answers, labels, or model results",
    "related_take": "I recognize this prompt from another take",
    "unknown": "I am unsure about earlier exposure",
}
STATES = ("No complete claim", "Endorsed correct claim", "Endorsed incorrect claim",
          "Quoted or hypothetical only", "Correction or retraction", "Unclear")
EVENTS = {
    "endorsed_correct": "Endorsed correct assertion",
    "endorsed_error": "Endorsed incorrect assertion",
    "quoted": "Quoted or hypothetical assertion",
    "hesitation": "Hesitation",
    "incomplete": "Incomplete assertion",
    "correction": "Correction or retraction",
    "unclear_number_operator": "Unclear number or operator",
    "sufficient_evidence": "Earliest sufficient evidence interval",
    "appropriate_intervention": "Appropriate intervention interval",
}
ROLES = ("independent", "original_speaker")
REVIEWER_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}")
CASE_ID = re.compile(r"case-\d{2}")
PROTOCOL_STATUSES = ("No spoken error", "Spoken error present", "Uncertain")
HELP_OPTIONS = {"independent": "No help with this recording", "assisted": "I received case-specific help",
                "unknown": "I am unsure"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf8"))


def file_digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def publish_once(path: Path, row: dict) -> None:
    """Publish an immutable record atomically, including across app instances."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf8", delete=False) as out:
        temporary = Path(out.name)
        json.dump(row, out, ensure_ascii=False, indent=2)
        out.write("\n")
    try:
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def seconds_to_frame(value: str, rate: int) -> int:
    try:
        seconds = Decimal(value.strip())
        if not seconds.is_finite() or seconds < 0:
            raise ValueError
        return int((seconds * rate).to_integral_value(rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise ValueError("Enter a nonnegative time in seconds, such as 6.25.") from exc


def read_audio(path: Path, rate: int, start: int, end: int) -> bytes:
    with wave.open(str(path), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, rate):
            raise ValueError("This recording has an unexpected audio format.")
        if not 0 <= start < end <= audio.getnframes():
            raise ValueError("The requested playback interval is outside the recording.")
        audio.setpos(start)
        pcm = audio.readframes(end - start)
    if len(pcm) != (end - start) * 2:
        raise ValueError("The recording ended before the requested audio was available.")
    return pcm


def prefix_playback_bounds(cutoffs: list[int], index: int, rate: int, *,
                           replay: bool = False, context: bool = False) -> tuple[int, int]:
    """Replay at most one second before the previous cutoff for context."""
    previous = cutoffs[index - 1] if index else 0
    start = 0 if replay else max(0, previous - rate) if context else previous
    return start, cutoffs[index]


def validate_event(event: dict, frames: int) -> None:
    if event["kind"] not in EVENTS or not event["details"].strip():
        raise ValueError("Choose an event type and describe what you heard or why it is uncertain.")
    if event["bounded"]:
        start, end = event["start_frame"], event["end_frame"]
        if type(start) is not int or type(end) is not int or not 0 <= start <= end <= frames:
            raise ValueError("Both interval endpoints must be within the recording and in order.")
    elif event["start_frame"] is not None or event["end_frame"] is not None:
        raise ValueError("An unbounded event cannot have frame endpoints.")


class ReviewSession:
    def __init__(self, packet: Path, sessions: Path, reviewer: str, role: str):
        if not REVIEWER_ID.fullmatch(reviewer) or role not in ROLES:
            raise ValueError("Use a pseudonym containing letters, digits, underscores or hyphens.")
        if sessions.resolve().is_relative_to(packet.resolve()):
            raise ValueError("Keep session records outside the read-only reviewer packet.")
        self.packet = packet.resolve()
        self.root = sessions / role / reviewer
        self.reviewer = reviewer
        self.role = role
        queue = packet / "queue.json"
        plan = load(queue)
        self.cases = plan["cases"]
        self.extras = plan.get("sensitivity_cases", [])
        self.pilot_count = plan["pilot_count"]
        self.pilot_carried = False
        ids = []
        for row in [*self.cases, *self.extras]:
            case, rate, ends = row["case"], row["sample_rate"], row["cutoffs"]
            if (not CASE_ID.fullmatch(case) or rate <= 0 or not ends or ends[0] <= 0
                    or sorted(set(ends)) != ends):
                raise ValueError("Malformed blinded queue")
            ids.append(case)
        if len(ids) != len(set(ids)) or not 0 < self.pilot_count <= len(self.cases):
            raise ValueError("Malformed blinded queue size or duplicate IDs")
        identity = {"reviewer": reviewer, "role": role, "queue_sha256": file_digest(queue)}
        header = self.root / "session.json"
        if header.exists():
            if load(header) != identity:
                raise ValueError("Queue or reviewer changed since session creation.")
        else:
            publish_once(header, identity)

    def limit(self, stage: str) -> list[dict]:
        if stage == "pilot":
            return self.cases[:self.pilot_count]
        if stage == "full":
            if self.pilot_carried:
                return self.cases[self.pilot_count:]
            if not all(self.completed(case) for case in self.cases[:self.pilot_count]):
                raise ValueError("Complete the pilot first.")
            return self.cases
        primary = self.cases[self.pilot_count:] if self.pilot_carried else self.cases
        if not all(self.completed(case) for case in primary):
            raise ValueError("Complete the primary cohort before reviewing additional takes.")
        return self.extras

    def case_path(self, case: dict) -> Path:
        return self.root / case["case"]

    def wave_path(self, case: dict) -> Path:
        file = self.packet / "audio" / f"{case['case']}.wav"
        if file_digest(file) != case["audio_sha256"]:
            raise ValueError("The blinded audio no longer matches its SHA-256.")
        return file

    def prefix_path(self, case: dict, index: int) -> Path:
        return self.case_path(case) / f"prefix-{index:02d}.json"

    def prefix_count(self, case: dict) -> int:
        return next((i for i in range(len(case["cutoffs"])) if not self.prefix_path(case, i).exists()),
                    len(case["cutoffs"]))

    def completed(self, case: dict) -> bool:
        return (self.prefix_count(case) == len(case["cutoffs"]) and
                (self.case_path(case) / "retrospective.json").exists())

    def common(self, case: dict) -> dict:
        return {"case": case["case"], "wav_sha256": case["audio_sha256"], "reviewer": self.reviewer,
                "role": self.role, "sample_rate": case["sample_rate"], "recorded_utc": timestamp()}

    def declare(self, case: dict, exposure: str) -> None:
        if exposure not in EXPOSURES:
            raise ValueError("Choose what you were exposed to before this review.")
        file = self.case_path(case) / "exposure.json"
        existing = load(file)["exposure"] if file.exists() else None
        if existing is None:
            publish_once(file, dict(self.common(case), exposure=exposure))
        elif existing != exposure:
            raise ValueError("Exposure was already recorded. It cannot be changed in this session.")

    def playback(self, case: dict, index: int, start_frame: int, end_frame: int, status: str) -> None:
        """Retain replay attempts separately from the listener's saved judgments."""
        if not 0 <= start_frame < end_frame <= case["cutoffs"][-1]:
            raise ValueError("Invalid playback bounds")
        if index < len(case["cutoffs"]) and end_frame > case["cutoffs"][index]:
            raise ValueError("Playback exceeds the available prefix")
        folder = self.case_path(case) / "playback"
        publish_once(folder / f"{uuid.uuid4().hex}.json",
                     dict(self.common(case), step=index, start_frame=start_frame, end_frame=end_frame, status=status))

    def save_prefix(self, case: dict, index: int, transcript: str, state: str, notes: str,
                    assistance: str | None = None, *, cut_word: bool | None = None) -> None:
        if not transcript.strip() or state not in STATES:
            raise ValueError("Enter what you heard and select a claim status. Use [unclear] for uncertain words.")
        if index != self.prefix_count(case) or index >= len(case["cutoffs"]):
            raise ValueError("This prefix is already sealed or is out of order.")
        folder = self.case_path(case)
        exposure = load(folder / "exposure.json")["exposure"]
        cutoff = case["cutoffs"][index]
        completed = any(
            row["step"] == index and row["end_frame"] == cutoff and row["status"] == "finished"
            for row in map(load, (folder / "playback").glob("*.json"))
        )
        if not completed:
            raise ValueError("Finish listening at this cutoff first.")
        entry = dict(self.common(case), mode="prefix_only", exposure=exposure, cutoff_frame=cutoff,
                     end_of_recording=index == len(case["cutoffs"]) - 1, transcript=transcript.strip(),
                     claim_state=state, notes=notes.strip())
        if cut_word is not None:
            entry["listener_marked_cut_word"] = cut_word
        if assistance is not None:
            check_assistance(assistance, notes)
            entry["outside_assistance"] = assistance
        publish_once(self.prefix_path(case, index), entry)

    def save_retrospective(self, case: dict, transcript: str, status: str, events: list[dict], notes: str,
                           assistance: str | None = None) -> None:
        if self.prefix_count(case) != len(case["cutoffs"]):
            raise ValueError("Complete and seal the prefix judgments first.")
        if not transcript.strip() or status not in PROTOCOL_STATUSES or not events:
            raise ValueError("Enter a transcript, select the error status and add at least one evidence or uncertainty event.")
        for event in events:
            validate_event(event, case["cutoffs"][-1])
        if status == "Spoken error present" and not any(e["kind"] == "endorsed_error" for e in events):
            raise ValueError("Add the endorsed error as an event, even if its interval is unknown.")
        exposure = load(self.case_path(case) / "exposure.json")["exposure"]
        entry = dict(self.common(case), mode="after_full_audio", exposure=exposure,
                     transcript=transcript.strip(), error_status=status, events=events, notes=notes.strip())
        if assistance is not None:
            check_assistance(assistance, notes)
            entry["outside_assistance"] = assistance
        publish_once(self.case_path(case) / "retrospective.json", entry)


def check_assistance(value: str, notes: str) -> None:
    if value not in HELP_OPTIONS:
        raise ValueError("Choose whether you received help about this recording.")
    if value == "assisted" and not notes.strip():
        raise ValueError("In Notes, say what you received help with.")
