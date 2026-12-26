"""Parse NMEA 0183 sentences from a GPS module.

``parse()`` turns one sentence into a dictionary, ``checksum_ok()`` validates a
line, ``decimal_degrees()`` converts a coordinate and ``distance_m()`` measures
between two positions. Pure Python, no dependencies, no serial port.
"""

from .position import decimal_degrees, distance_m, nmea_field
from .sentences import NmeaError, checksum, checksum_ok, fields, parse, with_checksum

__all__ = [
    "NmeaError",
    "checksum",
    "checksum_ok",
    "decimal_degrees",
    "distance_m",
    "fields",
    "nmea_field",
    "parse",
    "with_checksum",
]

__version__ = "0.1.0"
