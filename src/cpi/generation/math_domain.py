"""English arithmetic adapter with a controlled event grammar."""
from fractions import Fraction
from operator import add,sub,mul,truediv
from .design import Problem
from .engine import Event

SMALL="zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS="zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()


def words(n: int) -> str:
    if n<20:
        return SMALL[n]
    if n<100:
        return TENS[n//10]+(" "+SMALL[n%10] if n%10 else "")
    return words(n//100)+" hundred"+(" "+words(n%100) if n%100 else "")


def number(text: str) -> int:
    if text.isdigit():
        return int(text)
    result=0
    for token in text.split():
        if token=="hundred":
            result*=100
        elif token in SMALL:
            result+=SMALL.index(token)
        else:
            result+=10*TENS.index(token)
    return result


def leads(p: Problem) -> tuple:
    if p.split=="construction_test":
        return "I end up with","A friend suggested","Let me take that back."
    return [("I get","Someone said","Wait, I take that back."),
            ("The result is","They said","Sorry, I withdraw that."),
            ("That leaves me with","A friend said","Wait, I retract that.")][p.a%3]


class EnglishMath:
    def source(self,p: Problem) -> str:
        return "digit_renderer" if p.split=="source_test" else "spoken_number_renderer"

    def examples(self,p: Problem):
        if p.split=="source_test":
            yield from ledger_examples(p)
            return
        fmt=str if p.split=="source_test" else words
        say,quote,undo=leads(p)
        setup=Event(f"What is {fmt(p.a)} {p.op} {fmt(p.b)}?","setup")
        ok=Event(f"{say} {fmt(p.answer)}.","endorse",p.answer)
        bad=Event(f"{say} {fmt(p.wrong)}.","endorse",p.wrong)
        correction=Event(undo,"retract")
        hesitation=Event("Um,","hesitate")
        quoted=Event(f"{quote} {fmt(p.wrong)}.","quote",p.wrong)
        for variant,tail in {
            "correct":[ok], "incorrect":[bad], "self_correction":[bad,correction,ok],
            "quoted":[quoted],"incomplete":[Event(say+"...","incomplete")],
            "hesitant":[hesitation,ok],"delayed_correction":[bad,hesitation,correction,ok],
            "quoted_then_endorsed":[quoted,ok],"wrong_after_pause":[hesitation,bad],
            "retracted":[bad,correction],
        }.items():
            yield variant,[setup,*tail]

    def validate(self,p: Problem,variant: str,events: list[Event]) -> None:
        # Independently solve the rendered question. No call to the parser under test.
        question=events[0]
        left,right=question.text.removeprefix("What is ").removesuffix("?").split(" "+p.op+" ")
        a,b=number(left),number(right)
        fn={"plus":add,"minus":sub,"times":mul,"divided by":truediv}[p.op]
        exact=fn(Fraction(a),Fraction(b))
        if (a,b,exact)!=(p.a,p.b,p.answer) or question.action!="setup" or question.value is not None:
            raise ValueError("Arithmetic or setup mismatch")
        say,quote,undo=leads(p)
        tags=[]
        for event in events[1:]:
            if event.action in {"endorse","quote"}:
                prefix=(say if event.action=="endorse" else quote)+" "
                if not event.text.startswith(prefix) or not event.text.endswith("."):
                    raise ValueError("Unverified assertion")
                value=number(event.text[len(prefix):-1])
                if value!=event.value:
                    raise ValueError("Mismatched assertion")
                tags.append(("T" if value==exact else "F") if event.action=="endorse" else "Q")
            else:
                expected,tag={"retract":(undo,"R"),"hesitate":("Um,","H"),
                              "incomplete":(say+"...","I")}[event.action]
                if event.text!=expected or event.value is not None:
                    raise ValueError("Invalid transition")
                tags.append(tag)
        required={"correct":"T","incorrect":"F","self_correction":"FRT","quoted":"Q",
                  "incomplete":"I","hesitant":"HT","delayed_correction":"FHRT",
                  "quoted_then_endorsed":"QT","wrong_after_pause":"HF","retracted":"FR"}
        if "".join(tags)!=required[variant]:
            raise ValueError("Transition mismatch")


def ledger_examples(p: Problem):
    """Reserved renderer. Expand symbolic ledgers, with digits and fixed punctuation."""
    say,quote,undo=leads(p)
    table={
        "A":Event(f"{say} {p.answer}.","endorse",p.answer),
        "B":Event(f"{say} {p.wrong}.","endorse",p.wrong),
        "W":Event(undo,"retract"),"P":Event("Um,","hesitate"),
        "Q":Event(f"{quote} {p.wrong}.","quote",p.wrong),
        "I":Event(say+"...","incomplete")}
    for name,seq in (("correct","A"),("incorrect","B"),("self_correction","BWA"),
                     ("quoted","Q"),("incomplete","I"),("hesitant","PA"),
                     ("delayed_correction","BPWA"),("quoted_then_endorsed","QA"),
                     ("wrong_after_pause","PB"),("retracted","BW")):
        yield name,[Event(p.question,"setup"),*(table[t] for t in seq)]
