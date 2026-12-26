"""Parsing for the NMEA 0183 sentences a GPS module sends over a serial port.

A receiver streams text lines at 1 Hz or faster. Each line starts with ``$``,
carries comma separated fields, and ends with ``*`` and two hex digits that are
the XOR of everything between the ``$`` and the ``*``. Three sentence types cover
what a logger usually needs: GGA for the fix itself, RMC for speed, course and
date, and GSA for which satellites are in the solution and the dilution of
precision.

The module never touches a serial port itself: it takes strings, so it is
testable on a desk.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .position import decimal_degrees


class NmeaError(ValueError):
    """Raised for a malformed sentence, a checksum mismatch or an unknown type."""


def _body(sentence: str) -> str:
    """Everything between ``$`` and ``*``."""
    text = sentence.strip()
    if not text.startswith("$"):
        raise NmeaError("sentence must start with '$'")
    star = text.rfind("*")
    if star < 0:
        raise NmeaError("sentence has no checksum")
    return text[1:star]


def checksum(sentence: str) -> int:
    """The XOR of every character between ``$`` and ``*``."""
    value = 0
    for ch in _body(sentence):
        value ^= ord(ch)
    return value


def checksum_ok(sentence: str) -> bool:
    """Whether the trailing two hex digits match the sentence body.

    A sentence with no checksum, or with a malformed one, is not valid.
    """
    text = sentence.strip()
    star = text.rfind("*")
    if star < 0 or len(text) - star < 3:
        return False
    try:
        expected = int(text[star + 1:star + 3], 16)
    except ValueError:
        return False
    try:
        actual = checksum(text)
    except NmeaError:
        return False
    return actual == expected


def with_checksum(body: str) -> str:
    """Build a sentence from a body such as ``GPGGA,123519,...``.

    Useful for tests and for replaying a recorded track.
    """
    text = body.strip()
    if text.startswith("$"):
        text = text[1:]
    if "*" in text:
        text = text.split("*", 1)[0]
    return "$%s*%02X" % (text, checksum("$" + text + "*00"))


def fields(sentence: str) -> List[str]:
    """The comma separated fields of a sentence, without the checksum."""
    return _body(sentence).split(",")


def _float(value: str, name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        raise NmeaError("%s is not a number: %r" % (name, value))


def _int(value: str, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise NmeaError("%s is not an integer: %r" % (name, value))


def _coordinate(value: str, hemisphere: str, name: str) -> Optional[float]:
    if not value or not hemisphere:
        return None
    try:
        return decimal_degrees(value, hemisphere)
    except ValueError as exc:
        raise NmeaError("%s is not a valid coordinate: %s" % (name, exc))


def parse(sentence: str) -> Dict[str, Any]:
    """Parse one sentence into a dictionary.

    The result always has ``type`` (``GGA``, ``RMC`` or ``GSA``) and ``talker``
    (``GP`` for GPS, ``GN`` for a multi-constellation receiver, and so on).
    Fields that are present but empty, which is what a receiver sends before it
    has a fix, come back as ``None``.
    """
    if not sentence or not sentence.strip():
        raise NmeaError("empty sentence")
    if not checksum_ok(sentence):
        raise NmeaError("checksum mismatch in %r" % (sentence.strip(),))
    parts = fields(sentence)
    header = parts[0]
    if len(header) < 5:
        raise NmeaError("header too short: %r" % (header,))
    talker, kind = header[:2], header[2:]

    if kind == "GGA":
        if len(parts) < 15:
            raise NmeaError("GGA needs 15 fields, got %d" % (len(parts),))
        quality = _int(parts[6], "fix quality")
        return {
            "type": "GGA",
            "talker": talker,
            "utc": parts[1],
            "latitude": _coordinate(parts[2], parts[3], "latitude"),
            "longitude": _coordinate(parts[4], parts[5], "longitude"),
            "fix_quality": quality,
            "satellites": _int(parts[7], "satellite count") if parts[7] else 0,
            "hdop": _float(parts[8], "hdop") if parts[8] else None,
            "altitude_m": _float(parts[9], "altitude") if parts[9] else None,
            "has_fix": quality > 0,
        }

    if kind == "RMC":
        if len(parts) < 12:
            raise NmeaError("RMC needs 12 fields, got %d" % (len(parts),))
        status = parts[2]
        if status not in ("A", "V"):
            raise NmeaError("RMC status must be A or V, got %r" % (status,))
        return {
            "type": "RMC",
            "talker": talker,
            "utc": parts[1],
            "status": status,
            "latitude": _coordinate(parts[3], parts[4], "latitude"),
            "longitude": _coordinate(parts[5], parts[6], "longitude"),
            "speed_knots": _float(parts[7], "speed") if parts[7] else None,
            "course_deg": _float(parts[8], "course") if parts[8] else None,
            "date": parts[9],
            "has_fix": status == "A",
        }

    if kind == "GSA":
        if len(parts) < 18:
            raise NmeaError("GSA needs 18 fields, got %d" % (len(parts),))
        satellites = [_int(item, "satellite id") for item in parts[3:15] if item]
        return {
            "type": "GSA",
            "talker": talker,
            "mode": parts[1],
            "fix_type": _int(parts[2], "fix type"),
            "satellites": satellites,
            "pdop": _float(parts[15], "pdop") if parts[15] else None,
            "hdop": _float(parts[16], "hdop") if parts[16] else None,
            "vdop": _float(parts[17], "vdop") if parts[17] else None,
        }

    raise NmeaError("unsupported sentence type %r" % (kind,))
