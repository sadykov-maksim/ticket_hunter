import hashlib
import hmac
import json
from urllib.parse import urlencode

import pytest

from app.api.webapp import verify_telegram_init_data


def _sign_init_data(user_dict: dict, bot_token: str) -> str:
    pairs = {
        "auth_date": "1766570000",
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
        "user": json.dumps(user_dict, separators=(",", ":")),
        "start_param": "src-vk__cmp-miniapp",
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    sig = hmac.new(secret, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    pairs["hash"] = sig
    return urlencode(pairs)


def test_verify_valid_init_data():
    token = "123456:TEST_TOKEN"
    init_data = _sign_init_data({"id": 42, "first_name": "Alex", "username": "alex"}, token)
    parsed = verify_telegram_init_data(init_data, token)
    assert parsed["id"] == 42
    assert parsed["username"] == "alex"
    assert parsed["start_param"] == "src-vk__cmp-miniapp"


def test_verify_rejects_tampered_init_data():
    token = "123456:TEST_TOKEN"
    init_data = _sign_init_data({"id": 42, "first_name": "Alex"}, token).replace("Alex", "Mallory")
    with pytest.raises(ValueError):
        verify_telegram_init_data(init_data, token)
