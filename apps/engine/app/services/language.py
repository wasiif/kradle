from app.schemas import Direction, Language

_ARABIC_RANGES = (
    (0x0600, 0x06FF),
    (0x0750, 0x077F),
    (0xFB50, 0xFDFF),
    (0xFE70, 0xFEFF),
)


def _is_arabic_letter(char: str) -> bool:
    if not char.isalpha():
        return False
    codepoint = ord(char)
    return any(start <= codepoint <= end for start, end in _ARABIC_RANGES)


def detect_language(text: str) -> tuple[Language, Direction]:
    arabic = 0
    latin = 0

    for char in text:
        if "A" <= char <= "Z" or "a" <= char <= "z":
            latin += 1
        elif _is_arabic_letter(char):
            arabic += 1

    total = arabic + latin
    if total and arabic / total >= 0.20:
        return ("ur", "rtl")
    if latin:
        return ("en", "ltr")
    return ("und", "ltr")
