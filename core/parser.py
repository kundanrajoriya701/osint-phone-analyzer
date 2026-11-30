import phonenumbers
from phonenumbers import NumberParseException, PhoneNumberFormat
from pydantic import BaseModel
from typing import Optional


class ParsedPhone(BaseModel):
    raw_input: str
    is_possible: bool = False
    is_valid: bool = False
    e164: Optional[str] = None
    international: Optional[str] = None
    national: Optional[str] = None
    country_code: Optional[int] = None
    region_code: Optional[str] = None
    error: Optional[str] = None


def parse_phone_number(raw_number: str, default_region: str = "IN") -> ParsedPhone:
    """Parse, validate, and normalize a phone number into standard formats."""
    cleaned = raw_number.strip()
    if not cleaned:
        return ParsedPhone(raw_input=raw_number, error="Empty phone number provided.")

    try:
        parsed = phonenumbers.parse(cleaned, default_region)
    except NumberParseException as exc:
        return ParsedPhone(raw_input=raw_number, error=f"Parse error: {exc}")

    is_possible = phonenumbers.is_possible_number(parsed)
    is_valid = phonenumbers.is_valid_number(parsed)

    return ParsedPhone(
        raw_input=raw_number,
        is_possible=is_possible,
        is_valid=is_valid,
        e164=phonenumbers.format_number(parsed, PhoneNumberFormat.E164),
        international=phonenumbers.format_number(parsed, PhoneNumberFormat.INTERNATIONAL),
        national=phonenumbers.format_number(parsed, PhoneNumberFormat.NATIONAL),
        country_code=parsed.country_code,
        region_code=phonenumbers.region_code_for_number(parsed),
    )