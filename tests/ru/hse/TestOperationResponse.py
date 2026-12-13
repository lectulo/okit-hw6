from enum import IntEnum

import pytest

from ru.hse.OperationResponse import OperationResponse


class IntegerPayload(IntEnum):
    SESSION = 21


class FloatPayload(float):
    pass


@pytest.mark.parametrize(
    ("payload", "expected", "expected_type"),
    [
        (IntegerPayload.SESSION, 21, int),
        (FloatPayload(2.5), 2.5, float),
        (-(2**63), -(2**63), int),
        (2**63 - 1, 2**63 - 1, int),
    ],
)
def test_java_number_round_trip(payload, expected, expected_type):
    wire = OperationResponse(OperationResponse.SUCCEED, payload).to_result_string()
    response = OperationResponse.from_string(wire)

    assert response.code == OperationResponse.SUCCEED
    assert type(response.body) is expected_type
    assert response.body == expected


@pytest.mark.parametrize("payload", [-(2**63) - 1, 2**63])
def test_out_of_range_java_long_is_rejected(payload):
    with pytest.raises(ValueError, match="signed Java Long range"):
        OperationResponse(OperationResponse.SUCCEED, payload).to_result_string()


def test_bool_is_not_a_supported_numeric_payload():
    with pytest.raises(ValueError, match="Unsupported response body: bool"):
        OperationResponse(OperationResponse.SUCCEED, True).to_result_string()


@pytest.mark.parametrize(
    "wire", ["0|3|not-a-response", "0|3|4|3|0|2|?", "0|3|-1|1|bad"]
)
def test_malformed_nested_response_invalidates_whole_message(wire):
    result = OperationResponse.from_string(wire)

    assert result.code == OperationResponse.UNDEFINED_ERROR
    assert result.body == wire


def test_valid_nested_error_is_preserved():
    wire = "4|3|5|1|nested|detail"
    result = OperationResponse.from_string(wire)

    assert result.code == OperationResponse.INCORRECT_RESPONSE
    assert isinstance(result.body, OperationResponse)
    assert result.body.code == OperationResponse.UNDEFINED_ERROR
    assert result.body.body == "nested|detail"
    assert result.to_result_string() == wire
