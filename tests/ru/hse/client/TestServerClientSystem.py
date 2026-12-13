import os
import shutil
import socket
import time
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from uuid import uuid4

import pytest

from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.Client import Client


def _wait_for_server(process, host: str, port: int, timeout_s: float = 12.0) -> None:
    # The JAR opens the port before adding routes. Balance is registered last,
    # and looking up the balance without a valid session does not change state.
    path = "/account/balance"
    probe = f"POST http://{host}:{port}{path}"
    payload = b'{"login":"","session":0}'
    expected_prefix = f"{OperationResponse.NOT_LOGGED}|1|".encode("ascii")
    deadline = time.monotonic() + timeout_s
    last_result = "no response yet"
    while True:
        if process.poll() is not None:
            raise RuntimeError(
                f"Java server exited with status {process.returncode} "
                f"while waiting for {probe}; last probe: {last_result}"
            )
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError(
                f"Java server not ready within {timeout_s:g}s: "
                f"{probe}; last probe: {last_result}"
            )

        try:
            with closing(
                HTTPConnection(host, port, timeout=min(remaining, 0.3))
            ) as conn:
                conn.request(
                    "POST", path, payload, {"Content-Type": "application/json"}
                )
                with conn.getresponse() as response:
                    last_result = f"HTTP {response.status} {response.reason}"
                    if response.status != 404:
                        if response.status == 200:
                            body = response.read(512)
                            if body.startswith(expected_prefix):
                                return
                            last_result += f" with body {body!r}"
                        raise RuntimeError(
                            f"Unexpected response to {probe}: {last_result}"
                        )
        except (ConnectionError, TimeoutError) as error:
            last_result = f"{type(error).__name__}: {error}"
        except (OSError, HTTPException) as error:
            raise RuntimeError(f"{probe} failed: {error}") from error

        time.sleep(max(0, min(0.1, deadline - time.monotonic())))


def _stop_server(process) -> None:
    try:
        process.communicate(input="stop\n", timeout=5)
    except TimeoutExpired:
        process.terminate()
        try:
            process.communicate(timeout=3)
        except TimeoutExpired:
            process.kill()
            process.communicate()


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        if os.getenv("SERVER_URL"):
            yield
            return

        java = shutil.which("java")
        if java is None:
            pytest.fail("Install a full Java 17+ runtime to run the system tests")

        with socket.socket() as port_check:
            try:
                port_check.bind(("127.0.0.1", 7000))
            except OSError as error:
                pytest.fail(f"Local server needs port 7000: {error}")

        project_root = Path(__file__).resolve().parents[4]
        jar = project_root / "server" / "HomeTask04Java.jar"
        workdir = tmp_path_factory.mktemp("java-server")
        log_path = workdir / "server.log"
        with log_path.open("w", encoding="utf-8") as log:
            with Popen(
                [java, "-jar", str(jar)],
                cwd=workdir,
                stdin=PIPE,
                stdout=log,
                stderr=STDOUT,
                text=True,
            ) as process:
                try:
                    try:
                        _wait_for_server(process, "127.0.0.1", 7000)
                    except RuntimeError as error:
                        server_log = log_path.read_text(
                            encoding="utf-8", errors="replace"
                        )
                        pytest.fail(f"{error}\nJava log ({log_path}):\n{server_log}")
                    yield
                finally:
                    _stop_server(process)

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://127.0.0.1:7000"), None)

    def test_client_register_success(self):
        login = f"register_{uuid4().hex}"

        account = self.client.register(login, "somePassword")

        assert account is not None
        assert isinstance(account.active_session, int)
        assert account.active_session >= 0
        assert self.client.deposit(account, 12.5) == 12.5
        assert self.client.withdraw(account, 2.5) == 10.0
        assert self.client.get_balance(account) == 10.0
        assert self.client.logout(account) is True

    def test_client_login_success(self):
        login = f"relogin_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        assert self.client.logout(account) is True

        account = self.client.login(login, "somePassword")

        assert account is not None
        assert isinstance(account.active_session, int)
        assert account.active_session >= 0
        assert self.client.logout(account) is True

    def test_duplicate_registration_distinguishes_local_and_remote(self):
        login = f"duplicate_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert account is not None

        with pytest.raises(OperationException) as error:
            self.client.register(login, "somePassword")
        assert error.value.response.code == OperationResponse.ALREADY_INITIATED

        assert self.client.logout(account) is True
        assert self.client.register(login, "somePassword") is None
        remote = self.client.account_manager.get_exceptions()[-1].response
        assert remote.code == OperationResponse.ALREADY_LOGGED
        assert remote.body is None
