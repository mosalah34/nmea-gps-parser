# nmea-gps-parser

Parse the NMEA 0183 sentences a GPS module sends over a serial port: position,
fix quality, satellite count, speed, course and the satellites in the solution.

Pure Python, no dependencies, and no serial port code. The parser takes strings,
so a recorded log or a test can be replayed on a desk without a receiver
attached.

## What it handles

A receiver such as a NEO-6M, a u-blox M10 or an ESP32 with a GPS module streams
text lines at 1 Hz or faster:

```
$GPGGA,120000,3003.0000,N,03115.0000,E,1,08,0.95,24.6,M,15.2,M,1.2,0000*68
$GPRMC,120000,A,3003.0000,N,03115.0000,E,7.8,39.5,261226,0.0,E,A*2D
$GPGSA,A,3,07,08,10,15,18,23,27,28,,,,,1.42,0.95,1.06*03
```

Each line starts with `$`, carries comma separated fields, and ends with `*` and
two hex digits: the XOR of every character between the `$` and the `*`. A line
whose checksum does not match has been corrupted on the wire and is refused
rather than parsed into a wrong position.

This package parses three sentence types:

| Type | What it carries |
| --- | --- |
| GGA | UTC time, latitude, longitude, fix quality, satellite count, HDOP, altitude |
| RMC | UTC time, status, latitude, longitude, speed in knots, course, date |
| GSA | fix mode and type, the satellite ids in the solution, PDOP, HDOP, VDOP |

Anything else raises `NmeaError` instead of being silently ignored, so a missing
type shows up in your logs.

## Install

Copy the `nmea` directory into your project, or install it locally:

```
pip install -e .
```

## Use

```python
from nmea import NmeaError, parse

line = serial_port.readline().decode("ascii", "replace")
try:
    sentence = parse(line)
except NmeaError:
    pass  # a corrupted line; skip it and read the next one
else:
    if sentence["type"] == "GGA" and sentence["has_fix"]:
        print(sentence["latitude"], sentence["longitude"], sentence["satellites"])
```

Parsed results are plain dictionaries:

```
{'type': 'GGA', 'talker': 'GP', 'utc': '120000', 'latitude': 30.05,
 'longitude': 31.25, 'fix_quality': 1, 'satellites': 8, 'hdop': 0.95,
 'altitude_m': 24.6, 'has_fix': True}
```

`talker` is `GP` for GPS only, `GN` for a receiver using several
constellations, and so on. Fields a receiver has not filled in yet, which is what
it sends before its first fix, come back as `None`, and `has_fix` says whether
the line describes a real position.

## API

| Call | Meaning |
| --- | --- |
| `parse(sentence)` | One line to a dictionary. Raises `NmeaError` on a bad checksum, a short line or an unknown type. |
| `checksum_ok(sentence)` | Whether the trailing hex digits match the line. Never raises. |
| `checksum(sentence)` | The XOR value as an integer. |
| `with_checksum(body)` | Build a valid line from a body such as `GPGGA,120000,...`. Useful for tests and replays. |
| `fields(sentence)` | The comma separated fields, checksum removed. |
| `decimal_degrees(value, hemisphere)` | `3003.0000` and `N` to `30.05`; south and west are negative. |
| `nmea_field(value, is_latitude)` | Decimal degrees back to an NMEA field and its hemisphere. |
| `distance_m(lat1, lon1, lat2, lon2)` | Great-circle distance in metres, haversine on a spherical Earth. |

## Demo

`examples/demo.py` feeds a short synthetic stream to the parser: five fixes ten
seconds apart at 7.8 knots on a course of 39.5 degrees, one line from before the
receiver had a fix, and one line whose checksum does not match. The positions are
made up. No receiver and no hardware are involved.

```
python examples/demo.py
```

Output, identical on every run because the stream is fixed:

```
synthetic NMEA stream: 5 fixes, 1 line rejected

 #     utc    latitude   longitude  sats  hdop  knots  course  step(m)
 1  120000   30.050000   31.250000     8  0.95    7.8    39.5        -
 2  120010   30.050278   31.250265     8  0.95    7.8    39.5     40.1
 3  120020   30.050557   31.250530     8  0.95    7.8    39.5     40.1
 4  120030   30.050835   31.250795     8  0.95    7.8    39.5     40.1
 5  120040   30.051113   31.251060     8  0.95    7.8    39.5     40.1

total distance 160.4 m over 40 s
mean speed from the positions 4.01 m/s, which is 7.8 knots
speed reported by the RMC lines 7.8 knots
satellites in the solution 07 08 10 15 18 23 27 28, fix type 3, hdop 0.95
rejected $GPRMC -> checksum mismatch in '$GPRMC,120046,A,3005.0500,N,03125.4900,E,7.8,39.5,261226,0.0,E,A*00'
```

The distance measured between the fixes and the speed the receiver reports agree,
which is the quickest way to see that the coordinate conversion is right: a
decimal-degree bug shows up as a step of a few hundred metres or a track that
runs the wrong way.

## Tests

```
python -m pytest
```

34 tests: checksum validation, all three sentence types including the no-fix
cases, coordinate conversion in both directions and both hemispheres, distance,
and the error paths (corrupted line, short line, unknown type, non-numeric
field).

## Notes and limits

- NMEA writes a coordinate as degrees and minutes with four decimal places on
  the minutes, which is about 1.85 m per step. Two positions closer together
  than that can read as identical, so do not use this for precision work.
- `distance_m` uses a spherical Earth. It is within about 0.5 percent, which is
  fine for a track log and not what you want for surveying.
- Parsing only. This package does not open a serial port, does not configure the
  receiver, and does not handle the binary u-blox protocol.
- The demo and the tests use synthetic sentences. Nothing here has been run
  against a real GPS module or on an ESP32; the parsing is pure string handling,
  so it behaves the same anywhere Python runs, but it has been exercised on a
  desktop only.
