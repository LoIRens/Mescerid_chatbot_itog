def test_create_session(client, auth_headers):
    resp = client.post("/chat/session", headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert "session_id" in data


def test_send_message_and_save_both(client, auth_headers):
    session_resp = client.post("/chat/session", headers=auth_headers)
    session_id = session_resp.json()["session_id"]

    msg_resp = client.post("/chat/message", headers=auth_headers, json={
        "session_id": session_id,
        "text": "Привет",
    })
    assert msg_resp.status_code == 200
    assert msg_resp.json()["sender"] == "bot"
    assert len(msg_resp.json()["text"]) > 0


def test_get_history(client, auth_headers):
    session_resp = client.post("/chat/session", headers=auth_headers)
    session_id = session_resp.json()["session_id"]

    client.post("/chat/message", headers=auth_headers, json={
        "session_id": session_id, "text": "Доставка",
    })
    client.post("/chat/message", headers=auth_headers, json={
        "session_id": session_id, "text": "Спасибо",
    })

    history = client.get(f"/chat/history/{session_id}", headers=auth_headers)
    assert history.status_code == 200
    messages = history.json()["messages"]
    assert len(messages) == 4
    assert messages[0]["sender"] == "user"
    assert messages[1]["sender"] == "bot"