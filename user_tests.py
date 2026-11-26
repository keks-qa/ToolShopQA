from uuid import uuid4
import os
from playwright.sync_api import sync_playwright, expect
import requests

from api_tests import BASE_URL


def test_registration():
    payload = {
        "first_name": "Test",
        "last_name": "Korisnik",
        "dob": "1995-05-15",
        "address": {
            "street": "Testna",
            "house_number": "12",
            "city": "Beograd",
            "state": "Srbija",
            "country": "RS",
            "postal_code": "11000",
        },
        "phone": "0601234567",
        "email": f"qa_{uuid4().hex}@example.com",
        "password": f"Qa!9_{uuid4().hex}",
    }

    response = requests.post(
        f"{BASE_URL}/users/register",
        json=payload,
        headers={"Accept": "application/json"},
        timeout=30,
    )

    assert response.status_code == 201, (
        f"Registracija HTTP {response.status_code}: {response.text[:500]}"
    )

    user = response.json()

    assert user.get("id"), "Nedostaje ID korisnika"
    assert user.get("email") == payload["email"], "Pogresan email"
    assert user.get("first_name") == payload["first_name"], "Pogresno ime"
    assert user.get("last_name") == payload["last_name"], "Pogresno prezime"

    print("PASS: registracija novog korisnika")

    return {**payload, "id": user["id"]}

def test_ui_login(user):
    ui_url = os.getenv(
        "UI_BASE_URL",
        "https://practicesoftwaretesting.com",
    ).rstrip("/")

    with sync_playwright() as p:
        p.selectors.set_test_id_attribute("data-test")

        browser = p.chromium.launch(
            channel="chrome",
            headless=os.getenv("HEADLESS") == "1",
        )

        try:
            page = browser.new_page()
            page.goto(f"{ui_url}/auth/login")

            page.get_by_test_id("email").fill(user["email"])
            page.get_by_test_id("password").fill(user["password"])

            # Pratimo odgovor na zahtev koji salje browser.
            with page.expect_response(
                lambda response:
                    response.url == f"{BASE_URL}/users/login"
                    and response.request.method == "POST"
            ) as login_info:
                page.get_by_test_id("login-submit").click()

            login = login_info.value
            assert login.status == 200, f"Login HTTP {login.status}"

            # Sacekamo da se zavrsi prelazak na nalog.
            expect(page).to_have_url(
                f"{ui_url}/account",
                timeout=20_000,
            )

            menu = page.get_by_test_id("nav-menu")
            expect(menu).to_be_visible(timeout=20_000)
            expect(menu).to_have_text(
                f"{user['first_name']} {user['last_name']}"
            )

            # Citamo token koji je aplikacija sacuvala posle prijave.
            token = page.evaluate(
                "() => localStorage.getItem('auth-token')"
            )
            assert isinstance(token, str) and token, "Nedostaje token"

            # Istim tokenom proveravamo identitet kroz API.
            profile = requests.get(
                f"{BASE_URL}/users/me",
                headers={"Authorization": f"Bearer {token}"},
                timeout=20,
            )

            assert profile.status_code == 200, (
                f"Profil HTTP {profile.status_code}"
            )

            body = profile.json()
            assert body.get("id") == user["id"], "Pogresan korisnik"
            assert body.get("email") == user["email"], "Pogresan email"

            print("PASS: UI prijava i API profil odgovaraju novom korisniku")
            return token

        finally:
            browser.close()


def test_access_permissions(token):
    url = f"{BASE_URL}/users"

    anonymous = requests.get(
        url,
        headers={"Accept": "application/json"},
        allow_redirects=False,
        timeout=20,
    )

    assert anonymous.status_code == 401, (
        f"Bez tokena: ocekivan 401, dobijen {anonymous.status_code}"
    )
    print("PASS: neprijavljen korisnik nema pristup — 401")

    regular_user = requests.get(
        url,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        },
        allow_redirects=False,
        timeout=20,
    )

    assert regular_user.status_code == 403, (
        f"Obican korisnik: ocekivan 403, dobijen {regular_user.status_code}"
    )
    print("PASS: obican korisnik nema administratorski pristup — 403")

if __name__ == "__main__":
    user = test_registration()
    token = test_ui_login(user)
    test_access_permissions(token)