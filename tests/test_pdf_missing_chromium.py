"""Tests for PDF export behavior when Chromium is unavailable."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes.export import get_app_db
from src.export import pdf_service
from src.storage.app_db import AppDatabase

EXPECTED_MSG = (
    "PDF export needs Chromium. Run: uv run playwright install chromium. "
    "On a restricted network, install it on an unrestricted machine, or use "
    "the HTML export and print to PDF from the browser."
)


def _create_synthetic_db(tmp_path):
    db_path = tmp_path / "pdf_missing_chromium.sqlite"
    temp_db = AppDatabase(str(db_path))
    kundali = temp_db.create_kundali(
        name="Test Native",
        local_datetime="1992-07-15T10:30:00",
        timezone="Asia/Kolkata",
        lat=26.9124,
        lon=75.7873,
        place_name="Jaipur",
        datetime_utc="1992-07-15T05:00:00+00:00",
    )
    return temp_db, kundali["id"]


def test_export_pdf_returns_503_when_browser_path_missing(tmp_path, monkeypatch):
    """Pointing PLAYWRIGHT_BROWSERS_PATH to a nonexistent folder returns HTTP 503."""
    missing_dir = tmp_path / "nonexistent_playwright_browsers"
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(missing_dir))

    temp_db, kid = _create_synthetic_db(tmp_path)
    app.dependency_overrides[get_app_db] = lambda: temp_db
    try:
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post("/api/v1/export/pdf", json={"kundali_id": kid, "preset": "basic"})
        assert resp.status_code == 503, f"Expected 503, got {resp.status_code}: {resp.text[:300]}"
        assert resp.json().get("detail") == EXPECTED_MSG
    finally:
        app.dependency_overrides.clear()


def test_export_pdf_returns_503_when_all_chromium_launches_fail(tmp_path, monkeypatch):
    """If Playwright Chromium and all fallback channels fail to launch, return HTTP 503."""
    missing_dir = tmp_path / "nonexistent_playwright_browsers"
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(missing_dir))

    class _MissingChromium:
        def launch(self, **kwargs):
            raise RuntimeError(
                f"BrowserType.launch: Executable doesn't exist at {missing_dir}"
            )

    class _FakePlaywright:
        chromium = _MissingChromium()

    class _FakeCM:
        def __enter__(self):
            return _FakePlaywright()

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(pdf_service, "sync_playwright", lambda: _FakeCM())

    temp_db, kid = _create_synthetic_db(tmp_path)
    app.dependency_overrides[get_app_db] = lambda: temp_db
    try:
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post("/api/v1/export/pdf", json={"kundali_id": kid, "preset": "basic"})
        assert resp.status_code == 503, f"Expected 503, got {resp.status_code}: {resp.text[:300]}"
        assert resp.json().get("detail") == EXPECTED_MSG
    finally:
        app.dependency_overrides.clear()


def test_health_and_html_export_keep_working_without_chromium(tmp_path, monkeypatch):
    """Health check and HTML export must succeed even when Chromium is unavailable."""
    missing_dir = tmp_path / "nonexistent_playwright_browsers"
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(missing_dir))
    monkeypatch.setattr(pdf_service, "sync_playwright", lambda: (_ for _ in ()).throw(AssertionError("Playwright must not be needed")))

    temp_db, kid = _create_synthetic_db(tmp_path)
    app.dependency_overrides[get_app_db] = lambda: temp_db
    try:
        client = TestClient(app, raise_server_exceptions=True)

        health_resp = client.get("/api/v1/health")
        assert health_resp.status_code == 200

        html_resp = client.post("/api/v1/export/html", json={"kundali_id": kid, "preset": "basic"})
        assert html_resp.status_code == 200
        assert "text/html" in html_resp.headers.get("content-type", "")
        assert "Test Native" in html_resp.text
    finally:
        app.dependency_overrides.clear()
