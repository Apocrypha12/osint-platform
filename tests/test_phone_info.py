import pytest

from scripts.phone_info import analyze


def test_describes_a_number_without_network():
    result = analyze("+447912345678")
    assert result["country"] == "GB"
    assert result["type"] == "mobile"
    assert result["e164"] == "+447912345678"
    assert result["international"] == "+44 7912 345678"


def test_invalid_number_is_reported_not_raised():
    result = analyze("+15555550123")
    assert result["valid"] is False
    assert result["type"] == "unknown"


def test_needs_a_country_code():
    with pytest.raises(ValueError, match="country code"):
        analyze("07700900123")


def test_rejects_text():
    with pytest.raises(ValueError, match="not a phone number"):
        analyze("+abc")
