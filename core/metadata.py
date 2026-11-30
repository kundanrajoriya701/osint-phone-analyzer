import phonenumbers
from phonenumbers import PhoneNumberType, carrier, geocoder, timezone
from pydantic import BaseModel
from typing import List, Optional

from core.parser import ParsedPhone, parse_phone_number

LINE_TYPE_MAP = {
    PhoneNumberType.MOBILE: "MOBILE",
    PhoneNumberType.FIXED_LINE: "FIXED_LINE",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "FIXED_LINE_OR_MOBILE",
    PhoneNumberType.TOLL_FREE: "TOLL_FREE",
    PhoneNumberType.PREMIUM_RATE: "PREMIUM_RATE",
    PhoneNumberType.SHARED_COST: "SHARED_COST",
    PhoneNumberType.VOIP: "VOIP",
    PhoneNumberType.PERSONAL_NUMBER: "PERSONAL_NUMBER",
    PhoneNumberType.PAGER: "PAGER",
    PhoneNumberType.UAN: "UAN",
    PhoneNumberType.VOICEMAIL: "VOICEMAIL",
    PhoneNumberType.UNKNOWN: "UNKNOWN",
}


class PhoneMetadata(BaseModel):
    parsed: ParsedPhone
    line_type: str = "UNKNOWN"
    original_carrier: Optional[str] = None
    region_description: Optional[str] = None
    timezones: List[str] = []
    mnp_caveat: str = (
        "Carrier reflects original telecom allocation and does not account for "
        "Mobile Number Portability (MNP)."
    )


def extract_metadata(raw_number: str, default_region: str = "IN") -> PhoneMetadata:
    """Extract offline carrier, region, timezone, and line-type metadata."""
    parsed_result = parse_phone_number(raw_number, default_region)

    if not parsed_result.is_valid or not parsed_result.e164:
        return PhoneMetadata(parsed=parsed_result)

    number_obj = phonenumbers.parse(parsed_result.e164, None)
    num_type = phonenumbers.number_type(number_obj)

    carrier_name = carrier.name_for_number(number_obj, "en") or None
    region_desc = geocoder.description_for_number(number_obj, "en") or None
    tz_list = list(timezone.time_zones_for_number(number_obj))

    return PhoneMetadata(
        parsed=parsed_result,
        line_type=LINE_TYPE_MAP.get(num_type, "UNKNOWN"),
        original_carrier=carrier_name,
        region_description=region_desc,
        timezones=tz_list,
    )