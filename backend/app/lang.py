"""Tiny language helper: zh vs en by script."""
import re

_CJK = re.compile(r"[一-鿿]")
_LAT = re.compile(r"[A-Za-z]")


def detect(text: str | None) -> str:
    t = text or ""
    cjk, lat = len(_CJK.findall(t)), len(_LAT.findall(t))
    return "zh" if cjk and cjk * 3 >= lat else "en"


def match(interview_lang: str | None, wanted: str | None) -> bool:
    """mixed interviews count for both tabs."""
    if not wanted or wanted == "all":
        return True
    return (interview_lang or "en") in (wanted, "mixed")
