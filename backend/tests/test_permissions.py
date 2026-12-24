URL = "/api/v1/settings"
SUPERUSER_SETTING = "log_min_duration_statement"


def test_operator_can_change_user_settings(client, login):
    r = client.post(f"{URL}/work_mem", headers=login("operator"), json={"value": "8192"})
    assert r.status_code == 200, r.text


def test_operator_cannot_change_superuser_settings(client, login):
    r = client.post(f"{URL}/{SUPERUSER_SETTING}", headers=login("operator"), json={"value": "0"})
    assert r.status_code == 403


def test_operator_cannot_change_them_in_a_batch_either(client, login):
    r = client.post(
        f"{URL}/batch",
        headers=login("operator"),
        json={"changes": [{"name": SUPERUSER_SETTING, "value": "0"}]},
    )
    assert r.json()["changes"][0]["status"] == "failed"


def test_admin_can_change_and_roll_back_superuser_settings(client, login):
    admin = login("admin")
    r = client.post(f"{URL}/{SUPERUSER_SETTING}", headers=admin, json={"value": "250"})
    assert r.status_code == 200, r.text
    r = client.post(f"{URL}/rollback/{r.json()['change_id']}", headers=admin)
    assert r.status_code == 200, r.text
