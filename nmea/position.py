"""Coordinate conversion and distance.

NMEA writes a position as degrees and minutes in one number: ``3004.5120`` is
30 degrees and 4.5120 minutes. This module turns that into the decimal degrees
that maps, log files and every other library expect, and back again.
"""

from __future__ import annotations

import math
from typing import Tuple

EARTH_RADIUS_M = 6371008.8


def decimal_degrees(value: str, hemisphere: str) -> float:
    """Convert an NMEA ``ddmm.mmmm`` field plus hemisphere to decimal degrees.

    South and west are negative. The hemisphere letter is case insensitive.
    """
    text = value.strip()
    if not text:
        raise ValueError("empty coordinate")
    hemi = hemisphere.strip().upper()
    if hemi not in ("N", "S", "E", "W"):
        raise ValueError("hemisphere must be N, S, E or W, got %r" % (hemisphere,))
    raw = float(text)
    if raw < 0:
        raise ValueError("NMEA coordinates are unsigned; the hemisphere carries the sign")
    degrees = int(raw // 100)
    minutes = raw - degrees * 100
    if minutes >= 60.0:
        raise ValueError("minutes field is out of range: %r" % (text,))
    result = degrees + minutes / 60.0
    if hemi in ("S", "W"):
        result = -result
    return result


def nmea_field(value: float, is_latitude: bool) -> Tuple[str, str]:
    """Turn decimal degrees into an NMEA field and its hemisphere.

    Latitudes get two degree digits, longitudes three, which is what the
    standard requires and what a receiver expects.
    """
    if is_latitude and not -90.0 <= value <= 90.0:
        raise ValueError("latitude out of range: %r" % (value,))
    if not is_latitude and not -180.0 <= value <= 180.0:
        raise ValueError("longitude out of range: %r" % (value,))
    hemisphere = ("S" if value < 0 else "N") if is_latitude else ("W" if value < 0 else "E")
    magnitude = abs(value)
    degrees = int(magnitude)
    minutes = (magnitude - degrees) * 60.0
    width = 2 if is_latitude else 3
    return "%0*d%07.4f" % (width, degrees, minutes), hemisphere


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres between two decimal-degree positions.

    Haversine on a spherical Earth. Good to about 0.5 percent, which is plenty
    for logging a track and not what you want for surveying.
    """
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = phi2 - phi1
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_M * math.asin(math.sqrt(a))
