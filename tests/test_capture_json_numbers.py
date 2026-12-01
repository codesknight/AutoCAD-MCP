"""Capture numbers must survive strict JSON clients; no CAD is contacted."""
import json
import math

import pytest

from autocad_mcp.cad.capture import plain
from autocad_mcp.tools.execution_tools import response


@pytest.mark.parametrize("value", [-0.0, -1e-13, -4e-10, 0.0, 1e-13])
def test_rounded_capture_zero_has_canonical_positive_sign(value):
    result = plain([value, [value]])
    for item in (result[0], result[1][0]):
        assert item == 0
        assert math.copysign(1, item) == 1
    envelope = response({"capture": {"plot_origin": result}})
    assert "-0.0" not in envelope.content[0].text
    assert envelope.structuredContent == json.loads(envelope.content[0].text)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_nonfinite_capture_state_still_fails_closed(value):
    with pytest.raises(ValueError, match="CAD_CAPTURE_NONFINITE_STATE"):
        plain(value)


def test_nonzero_capture_numbers_keep_existing_precision_and_sign():
    assert plain([-0.125, 1.1234567894]) == [-0.125, 1.123456789]
