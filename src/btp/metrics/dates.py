"""Canonical dates for answer matching (declared in RESEARCH_LOG W1-PREREG).

2WikiMultihopQA writes dates as "8 August 1975" or "August 8, 1975"; both map
to "1975-08-08". Month-and-year maps to "1975-08". Anything else returns None.
"""
import re

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
_MP = "|".join(MONTHS)


def canon_date(s):
    t = s.lower().replace(",", " ")
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", t)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + _MP + r")\s+(\d{3,4})\b", t)
    if m:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"\b(" + _MP + r")\s+(\d{1,2})(?:st|nd|rd|th)?\s+(\d{3,4})\b", t)
    if m:
        return f"{int(m.group(3)):04d}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"\b(" + _MP + r")\s+(\d{3,4})\b", t)
    if m:
        return f"{int(m.group(2)):04d}-{MONTHS[m.group(1)]:02d}"
    return None
