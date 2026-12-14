"""Reusable text event engine. Reference data stays outside the parser interface."""
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Protocol
import json
import os
import tempfile


@dataclass(frozen=True)
class Event:
    text: str
    action: str
    value: int | None = None


class Domain(Protocol):
    def examples(self, problem: object) -> Iterable[tuple[str,list[Event]]]: ...
    def validate(self, problem: object, variant: str, events: list[Event]) -> None: ...


class SpeechRenderer(Protocol):
    def render(self, text: str, language: str, voice: str, seed: int) -> bytes: ...


def trace(events: list[Event]) -> tuple[str,list]:
    tokens, states = [], []
    current=None
    for event in events:
        words=event.text.split()
        if not words:
            raise ValueError("Empty event")
        for i,token in enumerate(words):
            final=i==len(words)-1
            tokens.append(token)
            action=event.action if final else "pending"
            if action=="endorse":
                current=event.value
            if action=="retract":
                current=None
            states.append(dict(end=len(tokens),action=action,current=current,
                               mentioned=event.value if final else None))
    return " ".join(tokens),states


def generate(adapter: Domain, problems: list, language: str) -> list:
    result=[]
    for p in problems:
        prefixes={}
        for variant,events in adapter.examples(p):
            adapter.validate(p,variant,events)
            text,states=trace(events)
            words=text.split()
            for item in states:
                prefix=tuple(words[:item["end"]])
                if prefixes.setdefault(prefix,item)!=item:
                    raise ValueError("Identical prefix with conflicting reference")
            result.append(dict(id=p.group+"-"+variant,group=p.group,split=p.split,
                language=language,tier="gold",variant=variant,source=adapter.source(p),
                text=text,events=list(map(asdict,events)),trace=states))
    if len({r["text"] for r in result})!=len(result):
        raise ValueError("Duplicate utterance")
    return result


def publish(dest: Path, obj: object) -> None:
    data=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        if dest.read_bytes()!=data:
            raise ValueError(f"Refusing to overwrite {dest}")
        return
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as stream:
        stream.write(data)
        tmp=Path(stream.name)
    try:
        os.link(tmp,dest)
    finally:
        tmp.unlink(missing_ok=True)


def grade(raw: dict, generator: str, judge: dict | None) -> tuple[str,str]:
    """Free-form text cannot be gold even with model agreement."""
    if raw.get("finish_reason")!="stop":
        return "unverified","truncated or failed"
    if not raw.get("text","").strip():
        return "unverified","empty"
    if not judge or judge.get("source")==generator or not judge.get("source"):
        return "unverified","missing independent judge"
    if judge.get("verdict")!="pass":
        return "unverified","not verified"
    return "silver","independent model only"
