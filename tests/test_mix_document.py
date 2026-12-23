"""The Mix Document rules, and that schema, code and page agree on them."""

import re

import jsonschema
import pytest

from conftest import ROOT, STEM_PITCH
from core import mix_document as md

STEMS = list(STEM_PITCH)
JUNK = [None, 5, "x", [], {"stems": 3, "global": "no"}, {"stems": {"vocals": "wide"}},
        {"stems": {"vocals": {"mode": 7, "gain_db": "loud", "depth": float("nan"),
                              "rate_hz": None, "sync_beats": "x"}},
         "global": {"speed": float("inf"), "reverb": [], "loudness_match": "yes"}}]


def test_ranges_match_the_schema(schema):
    stem = schema["$defs"]["stem"]["properties"]
    master = schema["$defs"]["global"]["properties"]
    assert tuple(sorted(stem["mode"]["enum"])) == tuple(sorted(md.MODES))
    for key, limits in md.STEM_LIMITS.items():
        assert (stem[key]["minimum"], stem[key]["maximum"]) == limits, key
    for key, limits in md.GLOBAL_LIMITS.items():
        assert (master[key]["minimum"], master[key]["maximum"]) == limits, key


def test_page_offers_every_mode():
    source = (ROOT / "shells/web/js/constants.js").read_text()
    table = source[source.index("MODES = [") : source.index("];")]
    assert sorted(re.findall(r'\["(\w+)"', table)) == sorted(md.MODES)


@pytest.mark.parametrize("settings", JUNK)
def test_any_input_becomes_a_valid_document(settings, schema):
    jsonschema.validate(md.normalize(settings, STEMS), schema)
    jsonschema.validate(md.normalize({}, STEMS, current=settings), schema)


def test_values_are_clamped():
    out = md.normalize({"stems": {"vocals": {"mode": "wide", "gain_db": 99, "haas_ms": 1}},
                        "global": {"speed": 9}}, STEMS)
    assert out["stems"]["vocals"]["gain_db"] == 6 and out["stems"]["vocals"]["haas_ms"] == 5
    assert out["global"]["speed"] == 1.2


def test_missing_values_come_from_the_current_settings():
    current = {"stems": {"bass": {"mode": "hard_left", "gain_db": -3, "sync_beats": 4}},
               "global": {"reverb": 0.4, "loudness_match": False}}
    out = md.normalize({"stems": {"bass": {"sync_beats": None}}}, STEMS, current)
    assert out["stems"]["bass"]["mode"] == "hard_left" and out["stems"]["bass"]["gain_db"] == -3
    assert out["stems"]["bass"]["sync_beats"] is None, "null must switch tempo sync off"
    assert out["global"] == {"speed": 1.0, "reverb": 0.4, "loudness_match": False}


def test_schema_refuses_an_unknown_mode(schema):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"stems": {"vocals": {"mode": "sideways"}}, "global": {}}, schema)
