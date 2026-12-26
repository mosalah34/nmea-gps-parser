"""Parse a short synthetic NMEA stream.

The stream below is made up: five fixes ten seconds apart at 7.8 knots on a
course of 39.5 degrees, one line from before the receiver had a fix, and one
line whose checksum does not match. Nothing here comes from a real receiver and
no hardware is involved.

In the field these strings arrive one per line on the serial port; the demo just
feeds them to parse() and prints what came out.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nmea import NmeaError, distance_m, parse  # noqa: E402

STREAM = [
    "$GPGGA,120000,3003.0000,N,03115.0000,E,1,08,0.95,24.6,M,15.2,M,1.2,0000*68",
    "$GPRMC,120000,A,3003.0000,N,03115.0000,E,7.8,39.5,261226,0.0,E,A*2D",
    "$GPGGA,120010,3003.0167,N,03115.0159,E,1,08,0.95,24.6,M,15.2,M,1.2,0000*64",
    "$GPRMC,120010,A,3003.0167,N,03115.0159,E,7.8,39.5,261226,0.0,E,A*21",
    "$GPGGA,120020,3003.0334,N,03115.0318,E,1,08,0.95,24.6,M,15.2,M,1.2,0000*64",
    "$GPRMC,120020,A,3003.0334,N,03115.0318,E,7.8,39.5,261226,0.0,E,A*21",
    "$GPGGA,120030,3003.0501,N,03115.0477,E,1,08,0.95,24.6,M,15.2,M,1.2,0000*6B",
    "$GPRMC,120030,A,3003.0501,N,03115.0477,E,7.8,39.5,261226,0.0,E,A*2E",
    "$GPGGA,120040,3003.0668,N,03115.0636,E,1,08,0.95,24.6,M,15.2,M,1.2,0000*67",
    "$GPRMC,120040,A,3003.0668,N,03115.0636,E,7.8,39.5,261226,0.0,E,A*22",
    "$GPGSA,A,3,07,08,10,15,18,23,27,28,,,,,1.42,0.95,1.06*03",
    "$GPGGA,120045,,,,,0,00,,,M,,M,,0000*64",
    "$GPRMC,120045,V,,,,,,,261226,,,N*52",
    "$GPRMC,120046,A,3005.0500,N,03125.4900,E,7.8,39.5,261226,0.0,E,A*00",
]

STEP_SECONDS = 10.0


def main() -> None:
    fixes = []
    speeds = []
    rejected = []
    gsa = None

    for line in STREAM:
        try:
            sentence = parse(line)
        except NmeaError as exc:
            rejected.append((line, str(exc)))
            continue
        if sentence["type"] == "GGA" and sentence["has_fix"]:
            fixes.append(sentence)
        elif sentence["type"] == "RMC" and sentence["speed_knots"] is not None:
            speeds.append(sentence["speed_knots"])
        elif sentence["type"] == "GSA":
            gsa = sentence

    print("synthetic NMEA stream: %d fixes, %d line rejected" % (len(fixes), len(rejected)))
    print()
    print("%2s  %6s  %10s  %10s  %4s  %4s  %5s  %6s  %7s"
          % ("#", "utc", "latitude", "longitude", "sats", "hdop", "knots", "course", "step(m)"))

    total_m = 0.0
    previous = None
    for index, fix in enumerate(fixes, start=1):
        step = 0.0
        if previous is not None:
            step = distance_m(previous["latitude"], previous["longitude"],
                              fix["latitude"], fix["longitude"])
            total_m += step
        step_text = "%7.1f" % step if previous is not None else "%7s" % "-"
        print("%2d  %6s  %10.6f  %10.6f  %4d  %4.2f  %5.1f  %6.1f  %s"
              % (index, fix["utc"], fix["latitude"], fix["longitude"],
                 fix["satellites"], fix["hdop"], speeds[index - 1], 39.5, step_text))
        previous = fix

    seconds = STEP_SECONDS * (len(fixes) - 1)
    print()
    print("total distance %.1f m over %.0f s" % (total_m, seconds))
    print("mean speed from the positions %.2f m/s, which is %.1f knots"
          % (total_m / seconds, total_m / seconds * 3600.0 / 1852.0))
    print("speed reported by the RMC lines %.1f knots" % (sum(speeds) / len(speeds)))
    if gsa is not None:
        print("satellites in the solution %s, fix type %d, hdop %.2f"
              % (" ".join("%02d" % sat for sat in gsa["satellites"]), gsa["fix_type"], gsa["hdop"]))
    for line, reason in rejected:
        print("rejected %s -> %s" % (line.split(",")[0], reason))


if __name__ == "__main__":
    main()
