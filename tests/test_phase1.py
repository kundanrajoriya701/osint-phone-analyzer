from core.parser import parse_phone_number
from core.metadata import extract_metadata


def test_valid_indian_mobile():
    result = extract_metadata("+91 98100 00000")
    assert result.parsed.is_valid is True
    assert result.parsed.e164 == "+919810000000"
    assert result.parsed.region_code == "IN"
    assert result.line_type == "MOBILE"


def test_valid_indian_landline_default_region():
    result = extract_metadata("011-23456789")
    assert result.parsed.is_valid is True
    assert result.parsed.e164 == "+911123456789"
    assert result.line_type == "FIXED_LINE"
    assert result.region_description == "New Delhi"


def test_invalid_short_number():
    result = extract_metadata("12345")
    assert result.parsed.is_valid is False
    assert result.line_type == "UNKNOWN"
    assert result.original_carrier is None


def test_empty_input():
    result = parse_phone_number("   ")
    assert result.is_valid is False
    assert result.error == "Empty phone number provided."


def test_non_numeric_garbage():
    result = parse_phone_number("not-a-phone-number")
    assert result.is_valid is False
    assert result.error is not None