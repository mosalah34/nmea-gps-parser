import pytest

from nmea import decimal_degrees, distance_m, nmea_field


def test_north_and_east_are_positive():
    assert decimal_degrees("3003.0000", "N") == pytest.approx(30.05)
    assert decimal_degrees("03115.0000", "E") == pytest.approx(31.25)


def test_south_and_west_are_negative():
    assert decimal_degrees("3003.0000", "S") == pytest.approx(-30.05)
    assert decimal_degrees("03115.0000", "W") == pytest.approx(-31.25)


def test_the_hemisphere_letter_is_case_insensitive():
    assert decimal_degrees("3003.0000", "n") == pytest.approx(30.05)


def test_a_coordinate_with_no_minutes_is_a_whole_degree():
    assert decimal_degrees("3000.0000", "N") == pytest.approx(30.0)


def test_minutes_must_be_below_sixty():
    with pytest.raises(ValueError):
        decimal_degrees("3060.0000", "N")


def test_a_bad_hemisphere_is_refused():
    with pytest.raises(ValueError):
        decimal_degrees("3003.0000", "X")
    with pytest.raises(ValueError):
        decimal_degrees("3003.0000", "")


def test_an_empty_field_is_refused():
    with pytest.raises(ValueError):
        decimal_degrees("", "N")


def test_a_signed_nmea_field_is_refused():
    with pytest.raises(ValueError):
        decimal_degrees("-3003.0000", "N")


def test_a_latitude_gets_two_degree_digits_and_a_longitude_three():
    assert nmea_field(30.05, True) == ("3003.0000", "N")
    assert nmea_field(31.25, False) == ("03115.0000", "E")


def test_the_sign_decides_the_hemisphere():
    assert nmea_field(-30.05, True) == ("3003.0000", "S")
    assert nmea_field(-31.25, False) == ("03115.0000", "W")


def test_a_longitude_keeps_its_leading_zeros():
    field, hemi = nmea_field(5.5, False)
    assert field == "00530.0000"
    assert hemi == "E"


def test_the_conversion_round_trips():
    for value, is_lat in ((30.0500, True), (-30.0500, True), (31.2500, False), (-0.1275, False)):
        field, hemi = nmea_field(value, is_lat)
        assert decimal_degrees(field, hemi) == pytest.approx(value, abs=1e-7)


def test_a_position_out_of_range_is_refused():
    with pytest.raises(ValueError):
        nmea_field(91.0, True)
    with pytest.raises(ValueError):
        nmea_field(181.0, False)


def test_the_distance_to_the_same_point_is_zero():
    assert distance_m(30.05, 31.25, 30.05, 31.25) == pytest.approx(0.0)


def test_one_degree_of_latitude_is_about_111_kilometres():
    assert distance_m(30.0, 31.0, 31.0, 31.0) == pytest.approx(111195, rel=0.01)


def test_a_ten_second_step_at_seven_point_eight_knots():
    # 7.8 knots for 10 s on a course of 39.5 degrees: about 40 metres.
    assert distance_m(30.0500, 31.2500, 30.0502781, 31.2502649) == pytest.approx(40.1, rel=0.02)
