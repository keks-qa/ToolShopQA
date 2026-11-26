from uuid import uuid4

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


if __name__ == "__main__":
    test_registration()