URL = "/api/v1/settings/batch"


def test_batch_applies_every_change(client, login):
    r = client.post(
        URL,
        headers=login("admin"),
        json={
            "changes": [
                {"name": "work_mem", "value": "8192"},
                {"name": "enable_seqscan", "value": "off"},
            ],
            "apply_immediately": True,
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["success"] is True
    assert [c["status"] for c in r.json()["changes"]] == ["applied", "applied"]


def test_batch_reports_failures_and_carries_on(client, login):
    r = client.post(
        URL,
        headers=login("admin"),
        json={
            "changes": [
                {"name": "no_such_setting", "value": "1"},
                # Passes our own validation, then rejected by the server.
                {"name": "timezone", "value": "Not/AZone"},
                {"name": "work_mem", "value": "8192"},
            ],
            "apply_immediately": True,
        },
    )
    assert r.status_code == 200, r.text
    assert r.json()["success"] is False
    assert [c["status"] for c in r.json()["changes"]] == ["failed", "failed", "applied"]


def test_batch_without_a_value_is_a_client_error(client, login):
    r = client.post(URL, headers=login("admin"), json={"changes": [{"name": "work_mem"}]})
    assert r.status_code == 422


def test_viewer_cannot_batch_update(client, login):
    r = client.post(URL, headers=login("viewer"), json={"changes": []})
    assert r.status_code == 403
