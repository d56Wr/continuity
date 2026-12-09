"""Find one-time security codes in SMS text (like macOS "Security Code AutoFill")."""
from __future__ import annotations

import re

# words that mark a message as carrying a code (cs, sk, en, de, pl and common services)
_KEYWORDS = re.compile(
    r"k[oó]d|code|heslo|hesla|pin\b|otp|ověř|overen|ověřen|potvr[dz]|autoriza|přihláš|prihlas|"
    r"verif|password|passcode|login|sign.?in|confirm|token|tan\b|bestätig|kod\b|weryfik|jednoráz",
    re.IGNORECASE)

# numbers that are something else: parcels, orders, accounts, phone numbers…
_OTHER_NUMBER = re.compile(
    r"zásilk|zasilk|balík|balik|objednáv|objednav|faktur|účt|uct[uo]?\b|tel\.?|telefon|"
    r"číslo|cislo|č\.|order|tracking|parcel|package|invoice|account|phone|ref\b|var\.? ?symbol|vs\b",
    re.IGNORECASE)

# 4–8 digits, optionally split in two halves ("123 456", "123-456"); alphanumeric codes like G-123456
_CANDIDATE = re.compile(r"(?<![\w+/.,:-])(?:[A-Z]{1,3}-)?(\d{3,4}[ -]\d{3,4}|\d{4,8})(?![\w/.,:-]*\d)")
_YEAR = re.compile(r"^(19|20)\d{2}$")
_AMOUNT_AFTER = re.compile(r"\s?(kč|czk|eur|€|\$|,-|usd|%|ks|min|km)", re.IGNORECASE)


def find_code(text: str) -> str:
    """The security code in `text`, digits only, or "" if the message doesn't look like one.

    Of the candidate numbers the one closest to a code word wins ("kód: 1234", "123456 is your
    code"). Numbers that are part of a longer one ("Z 319 0773 050"), amounts, years, dates and
    numbers labelled as parcel, order or phone numbers are skipped."""
    if not text:
        return ""
    keywords = [(m.start(), m.end()) for m in _KEYWORDS.finditer(text)]
    if not keywords:
        return ""
    best, best_score = "", None
    for m in _CANDIDATE.finditer(text):
        digits = re.sub(r"\D", "", m.group(1))
        if not 4 <= len(digits) <= 8 or _YEAR.match(digits):
            continue
        before = text[max(0, m.start() - 30):m.start()]
        after = text[m.end():m.end() + 4]
        # part of a longer number written in groups, e.g. a parcel number "Z 319 0773 050"
        if re.search(r"(\d|\b[A-Z])[ -]$", before) or re.match(r"[ -]\d", after):
            continue
        if _AMOUNT_AFTER.match(after) or re.search(r"[€$]\s?$", before):
            continue
        # a label right before the number says what it is
        label = re.split(r"[.!?\n]", before)[-1]
        if _OTHER_NUMBER.search(label) and not _KEYWORDS.search(label[-15:]):
            continue
        distance = min(min(abs(m.start() - e), abs(s - m.end())) for s, e in keywords)
        if distance > 80:
            continue
        score = (distance, -len(digits))
        if best_score is None or score < best_score:
            best, best_score = digits, score
    return best
