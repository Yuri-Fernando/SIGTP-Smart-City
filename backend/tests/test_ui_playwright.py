"""Browser test of the v0.2 operational dashboard. Skipped when Playwright or Chromium is unavailable.
Set SIGTP_UI_SCREENSHOTS=<dir> to save 1280 px and 375 px captures."""
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def server(tmp_path_factory, seeded_template):
    db = tmp_path_factory.mktemp("ui") / "ui.db"
    shutil.copyfile(seeded_template, db)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = {**os.environ, "SIGTP_DB": str(db), "PYTHONPATH": str(ROOT / "backend")}
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "sigtp.api:app", "--host", "127.0.0.1", "--port", str(port)],
                            cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(120):
        try:
            urllib.request.urlopen(url + "/api/health", timeout=1)
            break
        except OSError:
            time.sleep(0.5)
    else:
        proc.kill()
        pytest.fail("server did not start")
    yield url
    proc.terminate()
    proc.wait(timeout=10)


@pytest.mark.parametrize("width", [1280, 375])
def test_operations_tab_renders_without_console_errors(server, width):
    with playwright.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # browser binaries not installed
            pytest.skip(f"Chromium unavailable: {exc}")
        page = browser.new_page(viewport={"width": width, "height": 900})
        errors, external = [], []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda req: external.append(req.url) if not req.url.startswith(server) and not req.url.startswith("data:") else None)
        page.goto(server)
        page.click('[data-tab="operations"]')
        page.wait_for_selector("#opsInstances tr[data-id]", timeout=20000)
        assert page.locator("#opsInstances tr[data-id]").count() == 8
        assert "25,0%" in page.inner_text("#opsKpis")
        assert "Sem evidência" in page.inner_text("#opsInstances")
        assert "dia civil 2026-12-02" in page.inner_text("#opsInstances")
        page.wait_for_selector("#opsStops tr")
        page.locator("#opsInstances tr[data-id]").nth(1).click()
        page.wait_for_selector("#opsDetail:not([hidden])")
        assert "rev. 2" in page.inner_text("#opsRevisions")
        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        folder = os.environ.get("SIGTP_UI_SCREENSHOTS")
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(folder) / f"operacao-{width}.png"), full_page=True)
        browser.close()
    assert errors == [] and external == []
    assert not overflow


@pytest.mark.parametrize("width", [1280, 375])
def test_analytics_tab_renders_access_scenario_and_metrics(server, width):
    with playwright.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:
            pytest.skip(f"Chromium unavailable: {exc}")
        page = browser.new_page(viewport={"width": width, "height": 900})
        errors, external = [], []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("request", lambda req: external.append(req.url) if not req.url.startswith(server) and not req.url.startswith("data:") else None)
        page.goto(server)
        page.click('[data-tab="analytics"]')
        page.wait_for_function("document.querySelectorAll('#axSens tr').length === 3", timeout=60000)
        page.wait_for_function("document.querySelector('#axStatus').textContent.includes('zonas alcançadas')", timeout=60000)
        kpis = page.inner_text("#axKpis")
        assert "A1" in kpis and "LINHA RETA" in kpis and "A3" in kpis
        assert page.locator("#axScenario tr").count() >= 2 and "Pareto" in page.inner_text("#axFrontier")
        assert page.locator("#axMap path").count() > 150
        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        folder = os.environ.get("SIGTP_UI_SCREENSHOTS")
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(folder) / f"acesso-{width}.png"), full_page=True)
        browser.close()
    assert errors == [] and external == []
    assert not overflow
