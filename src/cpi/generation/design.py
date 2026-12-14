"""Group-first sampling. No benchmark or listener data enters this module."""
from dataclasses import dataclass
from pathlib import Path
from random import Random
import hashlib
import json
import tomllib

CONFIG = Path(__file__).with_name("arithmetic.toml")
SPLITS = ("development", "validation", "group_test", "construction_test", "source_test")
MODES = ("correct", "incorrect", "self_correction", "quoted", "incomplete")


def key(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",",":")).encode()).hexdigest()


@dataclass(frozen=True)
class Problem:
    a: int
    op: str
    b: int
    answer: int
    split: str

    @property
    def group(self) -> str:
        return key([self.a,self.op,self.b])[:20]

    @property
    def question(self) -> str:
        return f"What is {self.a} {self.op} {self.b}?"

    @property
    def wrong(self) -> int:
        return self.answer+1 if self.answer%10!=9 else self.answer-1


def config(path: Path=CONFIG) -> dict:
    return tomllib.loads(path.read_text())


def design(cfg: dict) -> list[Problem]:
    if (cfg["domain"],cfg["language"])!=("arithmetic","en"):
        raise ValueError("No registered adapter for this combination")
    rng=Random(cfg["seed"])
    seen=set()
    out=[]
    for split in SPLITS:
        for i in range(cfg[split]):
            for _ in range(10000):
                op=("plus","minus","times","divided by")[i%4]
                b=rng.randint(3,12)
                n=rng.randint(4,12) if op=="times" else rng.randint(21,74)
                a,y=[(n,n+b),(n+b,n),(n,n*b),(n*b,n)][i%4]
                family=tuple(sorted((a,b,y)))
                if family not in seen and 10<=y<100 and y%10 and y!=b:
                    seen.add(family)
                    out.append(Problem(a,op,b,y,split))
                    break
            else:
                raise ValueError("Finite operand pool exhausted. Expand coverage before scaling.")
    return out
