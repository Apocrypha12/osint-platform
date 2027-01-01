"""Offline checks on a phone number: validity, country, line type and time zones. No network."""
import phonenumbers
from phonenumbers import timezone

TYPES = {
    phonenumbers.PhoneNumberType.FIXED_LINE: "fixed line",
    phonenumbers.PhoneNumberType.MOBILE: "mobile",
    phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "fixed line or mobile",
    phonenumbers.PhoneNumberType.TOLL_FREE: "toll free",
    phonenumbers.PhoneNumberType.PREMIUM_RATE: "premium rate",
    phonenumbers.PhoneNumberType.VOIP: "VoIP",
    phonenumbers.PhoneNumberType.PERSONAL_NUMBER: "personal",
    phonenumbers.PhoneNumberType.PAGER: "pager",
    phonenumbers.PhoneNumberType.UAN: "shared cost",
    phonenumbers.PhoneNumberType.VOICEMAIL: "voicemail",
}


def analyze(number: str) -> dict:
    if not number.startswith("+"):
        raise ValueError("Start the number with + and its country code, such as +15551234567")
    try:
        parsed = phonenumbers.parse(number)
    except phonenumbers.NumberParseException as error:
        raise ValueError(f"That is not a phone number: {error}") from None
    zones = [z for z in timezone.time_zones_for_number(parsed) if z != "Etc/Unknown"]
    return {
        "valid": phonenumbers.is_valid_number(parsed),
        "possible": phonenumbers.is_possible_number(parsed),
        "country": phonenumbers.region_code_for_number(parsed),
        "type": TYPES.get(phonenumbers.number_type(parsed), "unknown"),
        "international": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
        "e164": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
        "time_zones": zones,
    }
