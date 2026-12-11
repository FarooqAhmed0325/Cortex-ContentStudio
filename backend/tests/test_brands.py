from tests.helpers import BRAND, create_brand, generate, marketer


def test_brand_crud_flow(client):
    headers = marketer(client)

    created = create_brand(client, headers)
    assert created["brand_name"] == "TechPro"
    assert created["preferred_words"] == "innovative, reliable"

    listed = client.get("/api/v1/brands", headers=headers).json()
    assert [b["id"] for b in listed] == [created["id"]]

    fetched = client.get(f"/api/v1/brands/{created['id']}", headers=headers)
    assert fetched.status_code == 200 and fetched.json()["brand_voice"] == "Professional"

    updated = client.patch(
        f"/api/v1/brands/{created['id']}",
        json={"brand_voice": "Bold", "avoided_words": "cheap"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["brand_voice"] == "Bold"
    assert updated.json()["brand_name"] == "TechPro"  # untouched fields stay

    assert client.delete(f"/api/v1/brands/{created['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/brands/{created['id']}", headers=headers).status_code == 404


def test_brand_validation(client):
    headers = marketer(client)
    assert client.post("/api/v1/brands", json={**BRAND, "brand_name": "  "}, headers=headers).status_code == 422
    assert client.post("/api/v1/brands", json={**BRAND, "brand_voice": ""}, headers=headers).status_code == 422
    missing = {k: v for k, v in BRAND.items() if k != "brand_name"}
    assert client.post("/api/v1/brands", json=missing, headers=headers).status_code == 422


def test_duplicate_brand_name_conflicts_case_insensitively(client):
    headers = marketer(client)
    create_brand(client, headers)
    response = client.post("/api/v1/brands", json={**BRAND, "brand_name": "techpro"}, headers=headers)
    assert response.status_code == 409


def test_two_marketers_can_use_the_same_brand_name(client):
    company_a = marketer(client, "a@example.com", org="company-a")
    company_b = marketer(client, "b@example.com", org="company-b")
    create_brand(client, company_a)
    create_brand(client, company_b)


def test_rename_to_existing_name_conflicts(client):
    headers = marketer(client)
    create_brand(client, headers)
    other = create_brand(client, headers, brand_name="Other")
    response = client.patch(f"/api/v1/brands/{other['id']}", json={"brand_name": "TechPro"}, headers=headers)
    assert response.status_code == 409


def test_brand_with_content_cannot_be_deleted(client):
    headers = marketer(client)
    brand = create_brand(client, headers)
    generate(client, headers, brand["id"])
    response = client.delete(f"/api/v1/brands/{brand['id']}", headers=headers)
    assert response.status_code == 409
    assert client.get(f"/api/v1/brands/{brand['id']}", headers=headers).status_code == 200
