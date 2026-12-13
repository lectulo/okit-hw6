from collections.abc import Callable

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


_STANDARD_ERRORS = {
    OperationResponse.CONNECTION_ERROR: OperationResponse.CONNECTION_ERROR_RESPONSE,
    OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
}


class Account:
    def __init__(self, login: str):
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        return self._perform(
            lambda storage, session: storage.withdraw(self.login, session, amount),
            (OperationResponse.SUCCEED, OperationResponse.NO_MONEY),
            OperationResponse.INCORRECT_SESSION_RESPONSE,
        )

    def deposit(self, amount: float) -> OperationResponse:
        return self._perform(
            lambda storage, session: storage.deposit(self.login, session, amount),
            (OperationResponse.SUCCEED,),
        )

    def get_balance(self) -> OperationResponse:
        return self._perform(
            lambda storage, session: storage.get_balance(self.login, session),
            (OperationResponse.SUCCEED,),
            OperationResponse(OperationResponse.INCORRECT_SESSION),
        )

    def _perform(
        self,
        operation: Callable[[IAccountDataSource, int], OperationResponse],
        numeric_codes: tuple[int, ...],
        incorrect_session: OperationResponse | None = None,
    ) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = operation(self.storage, self.active_session)
        standard_error = _STANDARD_ERRORS.get(response.code)
        if standard_error is not None:
            return standard_error
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        if response.code == OperationResponse.INCORRECT_SESSION:
            return incorrect_session or OperationResponse(
                OperationResponse.INCORRECT_RESPONSE, response
            )
        return self._numeric_response(response, numeric_codes)

    @staticmethod
    def _numeric_response(
        response: OperationResponse, numeric_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code in numeric_codes and isinstance(response.body, float):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data
