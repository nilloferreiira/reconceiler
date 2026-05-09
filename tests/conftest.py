import pytest


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    # Exit code 5 means "no tests collected" — acceptable while suite is empty.
    if exitstatus == 5:
        session.exitstatus = 0
