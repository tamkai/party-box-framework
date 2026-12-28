"""各画面と、画面が読み込む CSS / JS が開くこと。"""

import re
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

import pytest

opener = build_opener(ProxyHandler({}))


def get(url):
    try:
        with opener.open(url, timeout=5) as response:
            return response.status, response.read().decode()
    except HTTPError as error:
        return error.code, error.read().decode()


@pytest.mark.parametrize(
    "path, expected",
    [
        ("/", "startAsHost()"),
        ("/host/ABC123", "function hostApp()"),
        ("/play/ABC123", "function playerApp()"),
    ],
    ids=["top", "host", "player"],
)
def test_page_opens(server, path, expected):
    status, html = get(f"http://{server}{path}")

    assert status == 200
    assert "早押しクイズ" in html
    assert expected in html

    assets = re.findall(r'(?:src|href)="(/static/[^"]+)"', html)
    assert assets
    for asset in assets:
        assert get(f"http://{server}{asset}")[0] == 200, asset
