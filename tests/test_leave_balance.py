"""Leave lookup against the seeded Postgres (skipped if the container isn't running).

The seed data covers 2026 only, so moving "today" shows what happens at the turn of the year.
"""
import psycopg
import pytest

from helpdesk import config, mcp_server


@pytest.fixture(autouse=True)
def _needs_db():
    try:
        psycopg.connect(config.PG_DSN, connect_timeout=3).close()
    except psycopg.OperationalError:
        pytest.skip("Postgres is not running (docker compose up -d)")


def _balance(monkeypatch, year, employee_id="E102"):
    monkeypatch.setattr(mcp_server, "_current_year", lambda: year)
    return mcp_server.get_leave_balance(employee_id)


def test_same_year_has_no_note(monkeypatch):
    result = _balance(monkeypatch, 2026)
    assert (result["year"], result["total_remaining"]) == (2026, 17.5)
    assert "note" not in result


def test_new_year_falls_back_to_last_year_and_says_so(monkeypatch):
    result = _balance(monkeypatch, 2027)
    assert (result["year"], result["total_remaining"]) == (2026, 17.5)
    assert len(result["balances"]) == 3          # one year's rows, not several added together
    assert "2026" in result["note"] and "2027" in result["note"]


def test_no_balance_on_record_is_an_error_not_zero(monkeypatch):
    assert "error" in _balance(monkeypatch, 2025)


def test_unknown_employee(monkeypatch):
    assert "error" in _balance(monkeypatch, 2027, "E999")
