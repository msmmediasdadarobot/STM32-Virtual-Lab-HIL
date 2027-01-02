"""Real browser regression for native HTML form submission (synthetic accounts)."""
import os
from threading import Thread
import pytest
from stm32_hil.auth import AuthStore
from stm32_hil.pedagogy import Register
from stm32_hil.local_portal import create_server

def test_browser_student_first_login(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    executable = os.environ.get("CHROMIUM_EXECUTABLE")
    if not executable:
        pytest.skip("Set CHROMIUM_EXECUTABLE to an installed Chromium/Chrome executable")
    db, adb = tmp_path/"research", tmp_path/"accounts"
    reg = Register(adb)
    sid = reg.add_student("S01", "Synthetic student", "G1", "2027")
    reg.add_session("My synthetic session", "TP01", "G1", 15, 2)
    auth = AuthStore(adb)
    auth.bootstrap("prof", "teacher-password")
    auth.provision_student(auth.login("prof", "teacher-password"), sid, "student", "temporary-password")
    server = create_server(db, adb, 0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    try:
        with playwright.sync_playwright() as p:
            browser = p.chromium.launch(executable_path=executable, headless=True)
            try:
                page = browser.new_page()
                origins = []
                page.on("request", lambda req: origins.append(req.all_headers().get("origin")) if req.method == "POST" else None)
                page.goto(origin)
                page.locator('[name=login]').fill("student")
                page.locator('[name=password]').fill("temporary-password")
                page.get_by_role("button", name="Connexion").click()
                assert origins[-1] == origin
                playwright.expect(page.get_by_text("Changer le mot de passe temporaire")).to_be_visible()
                page.locator('[name=old]').fill("temporary-password")
                page.locator('[name=new]').fill("student-password")
                page.locator('[name=confirm]').fill("student-password")
                page.get_by_role("button", name="Changer puis se reconnecter").click()
                page.locator('[name=login]').fill("student")
                page.locator('[name=password]').fill("student-password")
                page.get_by_role("button", name="Connexion").click()
                playwright.expect(page.get_by_text("My synthetic session")).to_be_visible()
                page.get_by_role("link", name="Ouvrir la séance").click()
                playwright.expect(page.get_by_role("heading", name="Travail à remettre")).to_be_visible()
                page.get_by_role("button", name="Créer mon carnet").click()
                for key in ("prep","measurements","analysis","conclusion"):
                    page.locator(f'textarea[name={key}]').fill("Synthetic observation")
                page.get_by_role("button", name="Enregistrer le brouillon").click()
                page.get_by_role("link", name="Simuler et joindre une capture").click()
                page.get_by_role("button", name="Exécuter la simulation").click()
                page.get_by_role("button", name="Joindre cette capture simulée").click()
                playwright.expect(page.get_by_text("Capture simulée",exact=False)).to_be_visible()
                page.locator('[name=confirm]').check()
                page.get_by_role("button", name="Remettre le carnet").click()
                playwright.expect(page.get_by_text("Carnet en lecture seule",exact=False)).to_be_visible()
                page.get_by_role("link", name="Catalogue des TP").click()
                playwright.expect(page.get_by_role("link", name="Lire la fiche")).to_have_count(16)
                page.get_by_role("link", name="Lire la fiche").first.click()
                playwright.expect(page.get_by_role("heading", name="Travail à remettre")).to_be_visible()
                page.get_by_role("link", name="Expérimenter en simulation").click()
                page.get_by_role("button", name="Exécuter la simulation").click()
                playwright.expect(page.get_by_role("heading", name="Oscilloscope virtuel")).to_be_visible()
                playwright.expect(page.get_by_role("heading", name="Mesures calculées sur les échantillons")).to_be_visible()
                page.get_by_role("link", name="Tableau de bord").click()
                page.get_by_role("link", name="Mes carnets").click()
                playwright.expect(page.get_by_text("Remis",exact=True)).to_be_visible()
                page.get_by_role("button", name="Déconnexion").click()
                playwright.expect(page.get_by_role("button", name="Connexion")).to_be_visible()
                assert origins == [origin]*10
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)
