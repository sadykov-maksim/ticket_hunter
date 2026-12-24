from app.services.analytics import parse_start_payload


def test_parse_start_payload_direct():
    parsed = parse_start_payload(None)
    assert parsed["utm_source"] == "direct"


def test_parse_start_payload_referral():
    parsed = parse_start_payload("ref_IVAN42")
    assert parsed["utm_source"] == "referral"
    assert parsed["ref_code"] == "IVAN42"


def test_parse_start_payload_compact_utm():
    parsed = parse_start_payload("src-vk__cmp-summer26__med-cpc")
    assert parsed["utm_source"] == "vk"
    assert parsed["utm_campaign"] == "summer26"
    assert parsed["utm_medium"] == "cpc"
