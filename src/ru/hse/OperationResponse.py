import base64
from typing import ClassVar

from javaobj.v1.beans import JavaClass, JavaObject, JavaString
from javaobj.v1.core import dumps, loads


_JAVA_NUMBERS = {
    int: ("java.lang.Long", 4290774380558885855, "J"),
    float: ("java.lang.Double", -9172774392245257468, "D"),
}
_JAVA_INTEGRAL_CLASSES = {"java.lang.Long", "java.lang.Integer"}
_LONG_MIN = -(2**63)
_LONG_MAX = 2**63 - 1


class _JavaNumber(JavaObject):
    def __init__(self, value: int | float):
        super().__init__()
        value_type = int if isinstance(value, int) else float
        name, uid, field_type = _JAVA_NUMBERS[value_type]
        if isinstance(value, int):
            value = int.__int__(value)
            if not _LONG_MIN <= value <= _LONG_MAX:
                raise ValueError(
                    "Response integer is outside the signed Java Long range"
                )
        else:
            value = float.__float__(value)
        number = JavaClass()
        number.name = "java.lang.Number"
        number.serialVersionUID = -8742448824652078965
        number.flags = 2  # SC_SERIALIZABLE

        descriptor = JavaClass()
        descriptor.name = name
        descriptor.serialVersionUID = uid
        descriptor.flags = number.flags
        descriptor.superclass = number
        descriptor.fields_names = ["value"]
        descriptor.fields_types = [JavaString(field_type)]
        self.classdesc = descriptor
        self.value = value


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: object = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        if isinstance(self.body, (int, float)) and not isinstance(self.body, bool):
            serialized = dumps(_JavaNumber(self.body))
            return f"{self.code}|2|{base64.b64encode(serialized).decode('ascii')}"
        raise ValueError(f"Unsupported response body: {type(self.body).__name__}")

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        try:
            return cls._parse_response(string)
        except Exception:
            return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse_response(cls, string: str) -> "OperationResponse":
        code_text, separator, rest = string.partition("|")
        code = int(code_text)
        if code < 0:
            raise ValueError("Negative response code")
        return cls(code, cls._parse_body(rest) if separator else None)

    @classmethod
    def _parse_body(cls, rest: str) -> object:
        mode, separator, payload = rest.partition("|")
        if not separator:
            raise ValueError("Missing body separator")
        match int(mode):
            case 1:
                return payload
            case 2:
                return cls._decode_number(payload)
            case 3:
                return cls._parse_response(payload)
            case _:
                raise ValueError("Unknown body mode")

    @staticmethod
    def _decode_number(payload: str) -> int | float:
        if len(payload) > 1024:
            raise ValueError("Numeric response is too large")
        wrapped = loads(base64.b64decode(payload, validate=True))
        descriptor = getattr(wrapped, "classdesc", None)
        value: object = getattr(wrapped, "value", None)
        name = getattr(descriptor, "name", None)
        if name == "java.lang.Double" and isinstance(value, float):
            return value
        if name in _JAVA_INTEGRAL_CLASSES and type(value) is int:
            if _LONG_MIN <= value <= _LONG_MAX:
                return value
        raise ValueError("Invalid Java numeric value")

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
