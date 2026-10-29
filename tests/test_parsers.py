import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from common import ACTIVE_RE, to_num  # noqa: E402
import fetch_mis  # noqa: E402
import fetch_tdcc  # noqa: E402


def test_to_num():
    assert to_num("1,234") == 1234.0
    assert to_num("2189739000.000000") == 2189739000.0
    assert to_num(5) == 5.0
    assert to_num("-") is None and to_num("") is None and to_num(None) is None


def test_active_regex():
    assert ACTIVE_RE.match("00980A") and ACTIVE_RE.match("00983D")
    assert not ACTIVE_RE.match("0050") and not ACTIVE_RE.match("00679B") and not ACTIVE_RE.match("00757")


def test_mis_parse_mixed_types_and_filters():
    payload = {"a1": [{"msgArray": [
        {"a": "00980A", "b": "x", "c": "773730000", "d": "500000", "e": "23.50", "f": "23.75", "g": "0.26", "h": "23.65", "i": "20261027", "j": "14:07:51"},
        {"a": "00983D", "b": "y", "c": "99,197,000", "d": "-500,000", "e": "9.8", "f": "9.9", "g": 0.1, "h": "9.84", "i": "20261027", "j": "14:07:51"},
        {"a": "0050", "b": "passive", "c": 1, "d": 0, "e": 1, "f": 1, "g": 0, "h": 1, "i": "20261027", "j": "14:00:00"},
        {"a": "00981A", "b": "bad date", "c": "1", "i": ""},
    ]}]}
    rows = {r["ticker"]: r for r in fetch_mis.parse(payload)}
    assert set(rows) == {"00980A", "00983D"}
    assert rows["00980A"]["units"] == 773730000 and rows["00980A"]["date"] == "2026-10-27"
    assert rows["00983D"]["units"] == 99197000 and rows["00983D"]["units_diff"] == -500000
    assert rows["00980A"]["nav_prev"] == 23.65


def test_tdcc_parse():
    text = "資料日期,證券代號,持股分級,人數,股數,占集保庫存數比例%\n" \
           "20261022,00980A,15,24,135337442,17.63\n" \
           "20261022,00980A,17,71314,767230000,100.00\n" \
           "20261022,00980A,3,11005,90855401,11.84\n" \
           "20261022,2330,17,1,1,100.00\n"
    rows = fetch_tdcc.parse(text)
    assert rows == [{"ticker": "00980A", "date": "2026-10-22", "src": "tdcc", "big_holder_pct": 17.63,
                     "holders": 71314, "total_shares": 767230000}]
