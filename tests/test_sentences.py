import pytest

from nmea import NmeaError, checksum_ok, fields, parse, with_checksum

GGA_FIX = "$GPGGA,120000,3003.0000,N,03115.0000,E,1,08,0.95,24.6,M,15.2,M,1.2,0000*68"
RMC_FIX = "$GPRMC,120000,A,3003.0000,N,03115.0000,E,7.8,39.5,261226,0.0,E,A*2D"
GSA_FIX = "$GPGSA,A,3,07,08,10,15,18,23,27,28,,,,,1.42,0.95,1.06*03"
GGA_NO_FIX = "$GPGGA,120045,,,,,0,00,,,M,,M,,0000*64"
RMC_VOID = "$GPRMC,120045,V,,,,,,,261226,,,N*52"


def test_a_correct_checksum_passes():
    assert checksum_ok(GGA_FIX) is True
    assert checksum_ok(RMC_FIX) is True
    assert checksum_ok(GSA_FIX) is True


def test_a_wrong_checksum_fails():
    assert checksum_ok("$GPRMC,120046,A,3005.0500,N,03125.4900,E,7.8,39.5,261226,0.0,E,A*00") is False


def test_a_sentence_with_no_checksum_fails():
    assert checksum_ok("$GPGGA,120000,3003.0000,N") is False


def test_a_sentence_that_is_not_nmea_fails():
    assert checksum_ok("hello*00") is False


def test_fields_are_split_without_the_checksum():
    parts = fields(GGA_FIX)
    assert parts[0] == "GPGGA"
    assert parts[1] == "120000"
    assert len(parts) == 15


def test_gga_gives_the_position_and_the_fix_quality():
    fix = parse(GGA_FIX)
    assert fix["type"] == "GGA"
    assert fix["talker"] == "GP"
    assert fix["utc"] == "120000"
    assert fix["latitude"] == pytest.approx(30.05)
    assert fix["longitude"] == pytest.approx(31.25)
    assert fix["fix_quality"] == 1
    assert fix["satellites"] == 8
    assert fix["hdop"] == pytest.approx(0.95)
    assert fix["altitude_m"] == pytest.approx(24.6)
    assert fix["has_fix"] is True


def test_gga_before_the_receiver_has_a_fix():
    fix = parse(GGA_NO_FIX)
    assert fix["fix_quality"] == 0
    assert fix["has_fix"] is False
    assert fix["latitude"] is None
    assert fix["longitude"] is None
    assert fix["satellites"] == 0
    assert fix["hdop"] is None
    assert fix["altitude_m"] is None


def test_rmc_gives_speed_course_and_date():
    fix = parse(RMC_FIX)
    assert fix["type"] == "RMC"
    assert fix["status"] == "A"
    assert fix["speed_knots"] == pytest.approx(7.8)
    assert fix["course_deg"] == pytest.approx(39.5)
    assert fix["date"] == "261226"
    assert fix["latitude"] == pytest.approx(30.05)
    assert fix["has_fix"] is True


def test_a_void_rmc_has_no_fix():
    fix = parse(RMC_VOID)
    assert fix["status"] == "V"
    assert fix["has_fix"] is False
    assert fix["latitude"] is None
    assert fix["speed_knots"] is None


def test_gsa_lists_the_satellites_in_the_solution():
    fix = parse(GSA_FIX)
    assert fix["type"] == "GSA"
    assert fix["mode"] == "A"
    assert fix["fix_type"] == 3
    assert fix["satellites"] == [7, 8, 10, 15, 18, 23, 27, 28]
    assert fix["pdop"] == pytest.approx(1.42)
    assert fix["hdop"] == pytest.approx(0.95)
    assert fix["vdop"] == pytest.approx(1.06)


def test_a_corrupted_sentence_is_refused():
    with pytest.raises(NmeaError):
        parse("$GPRMC,120046,A,3005.0500,N,03125.4900,E,7.8,39.5,261226,0.0,E,A*00")


def test_an_empty_line_is_refused():
    with pytest.raises(NmeaError):
        parse("")
    with pytest.raises(NmeaError):
        parse("   ")


def test_an_unsupported_type_is_refused():
    with pytest.raises(NmeaError):
        parse(with_checksum("GPVTG,39.5,T,,M,7.8,N,14.4,K,A"))


def test_a_short_sentence_is_refused():
    with pytest.raises(NmeaError):
        parse(with_checksum("GPGGA,120000,3003.0000,N"))


def test_a_multi_constellation_talker_is_kept():
    fix = parse(with_checksum("GNGGA,120000,3003.0000,N,03115.0000,E,1,12,0.80,24.6,M,15.2,M,1.2,0000"))
    assert fix["talker"] == "GN"
    assert fix["satellites"] == 12


def test_with_checksum_builds_a_valid_sentence():
    body = "GPGGA,120000,3003.0000,N,03115.0000,E,1,08,0.95,24.6,M,15.2,M,1.2,0000"
    sentence = with_checksum(body)
    assert sentence == GGA_FIX
    assert checksum_ok(sentence) is True


def test_with_checksum_replaces_an_existing_one():
    assert with_checksum(GGA_FIX) == GGA_FIX
    assert with_checksum("$" + GGA_FIX[1:]) == GGA_FIX


def test_a_bad_number_is_reported_with_its_field():
    with pytest.raises(NmeaError):
        parse(with_checksum("GPGGA,120000,3003.0000,N,03115.0000,E,1,08,not-a-number,24.6,M,15.2,M,1.2,0000"))
