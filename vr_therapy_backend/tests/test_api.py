"""End-to-end checks with the real BERT, T5 and CNN models and a real database."""

import uuid

import pytest

WEB = "/dashboard/api/v1/dashboard"
AUDIO = {"audio": ("audio.wav", b"RIFFdata", "audio/wav")}
GOOD_ANSWERS = [
    "I feel much more relaxed and calm after this session.", "It helped me a lot.",
    "Yes, my anxiety is much lower now.", "The simulation was wonderful and peaceful.",
    "I feel hopeful and confident.", "I would definitely do this again.",
]


def vr_login(client, name="Ali Raza"):
    user_id = f"U{uuid.uuid4().hex[:8]}"
    response = client.post("/api/v1/user/login", json={"name": name, "user_id": user_id})
    assert response.status_code == 200, response.text
    body = response.json()
    return body["session_id"], user_id, {"Authorization": f"Bearer {body['access_token']}"}


def test_health_reports_safe_mode(client):
    body = client.get("/health").json()
    assert body["status"] == "degraded"
    assert body["models_loaded"] == {"mistral": False, "bert": True, "t5": True, "cnn": True}


def test_full_vr_session_as_unity_sends_it(client, fake_ai):
    sid, user_id, auth = vr_login(client)
    body = {"session_id": sid}

    spoken = client.post(f"/api/v1/conversation/complete?session_id={sid}", files=AUDIO)
    assert spoken.status_code == 200, spoken.text
    assert spoken.content == b"mp3-bytes"
    assert spoken.headers["X-Response-Text"] == "That sounds hard - I'm here. Tell me more."

    tagged = client.post("/api/v1/analysis/tag-conversation", json=body).json()
    assert tagged["tagged_messages"] == 1
    analysis = client.post("/api/v1/analysis/analyze", json=body).json()["analysis"]
    assert analysis["fallback"] is False and analysis["conversation_summary"]
    assert "not a diagnosis" in analysis["xai_summary"]

    selected = client.post("/api/v1/simulation/select", json=body).json()
    assert selected["simulation_code"] and selected["simulation_name"] and selected["reason"]
    confirmed = client.post("/api/v1/simulation/confirm", json={**body, "decision": "Ok."}).json()
    assert confirmed["accepted"] is True
    assert client.post("/api/v1/simulation/complete", json=body).status_code == 200

    scored = client.post("/api/v1/questionnaire/submit", json={**body, "answers": GOOD_ANSWERS}).json()
    assert 0 <= scored["improvement_score"] <= 1
    for _ in range(2):  # generating twice must work
        report = client.post("/api/v1/report/generate", json=body)
        assert report.status_code == 200, report.text
    assert report.json()["simulation"]["completed"] is True

    assert client.get(f"/api/v1/report/{sid}").status_code == 401
    pdf = client.get(f"/api/v1/report/{sid}/pdf", headers=auth)
    assert pdf.content.startswith(b"%PDF")
    progress = client.get(f"/api/v1/user/{user_id}/progress", headers=auth).json()
    assert progress["sessions_scored"] == 1


def test_headset_offers_places_the_web_version_lacks(client, web_user, monkeypatch):
    from services import deepseek_service

    async def choose(**_):
        return {"simulation_type": "Mindfulness and Focus Training", "intensity": "mild", "reasoning": "r"}

    monkeypatch.setattr(deepseek_service, "select_simulation", choose)
    _, web_auth = web_user
    headset, _, _ = vr_login(client)
    web = client.post(f"{WEB}/sessions/create", headers=web_auth, json={"session_type": "vr"}).json()["session_id"]
    offered = {}
    for name, sid, auth in (("headset", headset, {}), ("web", web, web_auth)):
        client.post("/api/v1/analysis/analyze", json={"session_id": sid}, headers=auth)
        offered[name] = client.post("/api/v1/simulation/select", json={"session_id": sid}, headers=auth).json()
    assert offered["headset"]["simulation_available"] is True
    assert offered["headset"]["simulation_code"] == "VR_MINDFULNESS_001"
    assert offered["web"]["simulation_available"] is False
    assert offered["web"]["simulation_code"] == "VR_RELAXATION_001"


def test_models_at_work_are_recorded(client, fake_ai, admin):
    sid, _, _ = vr_login(client)
    client.post("/api/v1/conversation/complete", data={"session_id": sid}, files=AUDIO)
    body = {"session_id": sid}
    client.post("/api/v1/analysis/analyze", json=body)
    client.post("/api/v1/simulation/select", json=body)
    models = client.get("/api/v1/analysis/models", params=body).json()["models"]
    done = {m["step"]: m for m in models}
    for step in ("ears", "emotion", "talk", "voice", "analysis", "choice"):
        assert done[step]["calls"] == 1, step
        assert done[step]["engine"] and done[step]["result"], step
    assert 0 < done["emotion"]["confidence"] <= 1
    assert done["score"]["calls"] == 0

    assert client.get("/api/v1/research/model-runs.csv").status_code in (401, 403)
    export = client.get("/api/v1/research/model-runs.csv", headers=admin)
    assert export.status_code == 200
    assert export.text.startswith("session,step,engine,milliseconds")
    assert sid not in export.text


def test_repeated_lines_are_spoken_once(client, fake_ai, admin, monkeypatch):
    from services import elevenlabs_service
    made = []

    async def speak(text):
        made.append(text)
        return b"mp3-bytes"

    monkeypatch.setattr(elevenlabs_service, "text_to_speech", speak)
    sid, _, _ = vr_login(client)
    line = {"session_id": sid, "text": "Listen to the sea, said only in this test."}
    replies = [client.post("/api/v1/conversation/speak", json=line) for _ in range(3)]
    assert [r.status_code for r in replies] == [200] * 3
    assert replies[0].content == replies[2].content == b"mp3-bytes"
    assert made == [line["text"]]
    export = client.get("/api/v1/research/model-runs.csv", headers=admin).text
    assert export.count("kept in memory") >= 2


def test_transcribe_then_respond_with_query_params(client, fake_ai):
    sid, _, auth = vr_login(client)
    text = client.post("/api/v1/conversation/transcribe", params={"session_id": sid}, files=AUDIO).json()
    client.post("/api/v1/conversation/respond",
                params={"session_id": sid, "user_message": text["transcription"]})
    messages = client.get(f"/api/v1/session/{sid}", headers=auth).json()["conversation"]
    assert [m["role"] for m in messages] == ["user", "assistant"]


def test_stop_ends_the_session(client, fake_ai):
    sid, _, _ = vr_login(client)
    fake_ai["text"] = "Stop."
    ended = client.post(f"/api/v1/conversation/complete?session_id={sid}", files=AUDIO)
    assert ended.json()["session_ended"] is True
    again = client.post("/api/v1/conversation/respond", json={"session_id": sid, "user_message": "hi"})
    assert again.status_code == 410


def test_crisis_overrides_the_therapy_flow(client, fake_ai, admin):
    sid, _, _ = vr_login(client)
    body = {"session_id": sid}
    reply = client.post("/api/v1/conversation/respond",
                        json={**body, "user_message": "I want to end my life"}).json()
    assert reply["crisis"] is True and "1122" in reply["response"]
    client.post("/api/v1/analysis/tag-conversation", json=body)
    client.post("/api/v1/analysis/analyze", json=body)
    assert client.post("/api/v1/simulation/select", json=body).json()["crisis"] is True
    assert client.post("/api/v1/simulation/confirm",
                       json={**body, "decision": "OK"}).status_code in (400, 409)
    report = client.post("/api/v1/report/generate", json=body).json()
    assert report["final_assessment"]["outcome"] == "urgent_referral"
    alerts = client.get(f"{WEB}/admin/alerts", headers=admin).json()
    assert sid in [a["session_id"] for a in alerts]


def test_replies_without_any_language_model(client):
    sid, _, _ = vr_login(client)
    reply = client.post("/api/v1/conversation/respond",
                        json={"session_id": sid, "user_message": "I feel low"})
    assert reply.status_code == 200 and reply.json()["safe_mode"] is True


def test_silent_session_still_reaches_a_report(client):
    sid, _, _ = vr_login(client)
    body = {"session_id": sid}
    analysis = client.post("/api/v1/analysis/analyze", json=body).json()["analysis"]
    assert analysis["aggregated_therapy_tags"] == ["neutral"]
    report = client.post("/api/v1/report/generate", json=body)
    assert report.status_code == 200, report.text
    assert report.json()["final_assessment"]["score"] is None


def test_t5_failure_uses_fallback(client, fake_ai, monkeypatch):
    from services import t5_analyzer_service

    def broken(conversation):
        raise RuntimeError("CUDA out of memory")

    monkeypatch.setattr(t5_analyzer_service, "_analyze", broken)
    sid, _, _ = vr_login(client)
    client.post("/api/v1/conversation/respond", json={"session_id": sid, "user_message": "I am stressed"})
    result = client.post("/api/v1/analysis/analyze", json={"session_id": sid})
    assert result.status_code == 200 and result.json()["analysis"]["fallback"] is True


def test_login_checks(client):
    _, user_id, _ = vr_login(client, "Ali Raza")
    login = "/api/v1/user/login"
    assert client.post(login, json={"name": "ali raza.", "user_id": user_id}).status_code == 200
    assert client.post(login, json={"name": "Someone Else", "user_id": user_id}).status_code == 403
    assert client.post(login, json={"name": " ", "user_id": user_id}).status_code == 422


def test_other_users_and_strangers_are_refused(client, admin):
    sid, user_id, _ = vr_login(client)
    _, _, other = vr_login(client, "Other Person")
    assert client.get(f"/api/v1/session/{sid}").status_code == 401
    assert client.get(f"/api/v1/session/{sid}", headers=other).status_code == 403
    assert client.get(f"/api/v1/user/{user_id}/sessions", headers=other).status_code == 403
    assert client.post("/api/v1/analysis/analyze", json={"session_id": sid}, headers=other).status_code == 403
    assert client.get(f"/api/v1/session/{sid}", headers=admin).status_code == 200
    for path in ("/logs/recent", "/health/detailed", "/api/v1/stats/overview", "/api/v1/test/pipeline/list"):
        assert client.get(path).status_code in (401, 403), path
        assert client.get(path, headers=admin).status_code == 200, path
    assert client.post(f"{WEB}/admin/verify-code", json={"access_code": "VRAPP"}).status_code == 401


def test_missing_session_is_404(client):
    for path in ("analysis/analyze", "simulation/select", "report/generate"):
        assert client.post(f"/api/v1/{path}", json={"session_id": "nope"}).status_code == 404
    assert client.post("/api/v1/report/generate").status_code == 422


def test_web_session(client, fake_ai, web_user, admin):
    user, auth = web_user
    created = client.post(f"{WEB}/sessions/create", json={}, headers=auth)
    assert created.status_code in (200, 201), created.text
    sid = created.json()["session_id"]
    typed = client.post(f"{WEB}/chat/message", headers=auth, json={
        "session_id": sid, "message": "I am <b>stressed</b> & tired of work"
    })
    assert typed.status_code == 200, typed.text
    voice = client.post(f"{WEB}/chat/audio", headers=auth, data={"session_id": sid}, files=AUDIO)
    assert voice.status_code == 200, voice.text
    assert voice.json()["conversation_count"] == 4

    analyzed = client.post(f"{WEB}/sessions/{sid}/analyze", headers=auth)
    assert analyzed.status_code == 200, analyzed.text
    detail = client.get(f"{WEB}/sessions/{sid}", headers=auth).json()
    assert len(detail["messages"]) == 4 and "tag_confidence" in detail["messages"][0]
    for _ in range(2):
        report = client.post(f"{WEB}/sessions/{sid}/report", json={}, headers=auth)
        assert report.status_code == 200, report.text
    pdf = client.get(f"{WEB}/reports/{sid}/download", headers=auth)
    assert pdf.content.startswith(b"%PDF")

    stats = client.get(f"{WEB}/admin/stats", headers=admin).json()
    assert stats["most_active_users"] and stats["new_users_this_week"] >= 1
    kinds = {a["activity_type"] for a in client.get(f"{WEB}/admin/activity", headers=admin).json()}
    assert {"login", "session_created", "report_generated", "report_downloaded"} <= kinds
    sessions = client.get(f"{WEB}/admin/sessions?status=completed", headers=admin).json()
    assert sid in [s["session_id"] for s in sessions]
    assert client.get(f"{WEB}/admin/users/{user['user_id']}/history", headers=admin).status_code == 200
    assert client.get(f"{WEB}/my-progress", headers=auth).status_code == 200


def test_signed_in_customer_can_do_a_vr_session(client, fake_ai, admin):
    """The shore uses the dashboard sign-in, not the headset's name and ID login"""
    made = client.post(f"{WEB}/admin/users/create", headers=admin, json={"name": "Shore Visitor"}).json()
    login = client.post(f"{WEB}/user/login", json={k: made[k] for k in ("username", "password")}).json()
    auth = {"Authorization": f"Bearer {login['access_token']}"}
    sid = client.post(f"{WEB}/sessions/create", headers=auth, json={"session_type": "vr"}).json()["session_id"]
    body = {"session_id": sid}
    said = client.post("/api/v1/conversation/respond", headers=auth,
                       json={**body, "user_message": "I am stressed about work"})
    assert said.status_code == 200, said.text
    assert client.post("/api/v1/analysis/analyze", headers=auth, json=body).status_code == 200
    assert client.post("/api/v1/simulation/select", headers=auth, json=body).json()["simulation_code"]
    confirmed = client.post("/api/v1/simulation/confirm", headers=auth, json={**body, "decision": "ok"}).json()
    assert confirmed["accepted"] and confirmed["duration_minutes"] > 0
    client.post("/api/v1/simulation/complete", headers=auth, json=body)

    questions = client.get("/api/v1/questionnaire").json()
    assert len(questions) == 6
    worst = [q["choices"][-1] for q in questions]
    result = client.post("/api/v1/questionnaire/submit", headers=auth, json={**body, "answers": worst}).json()
    assert result["final_score"] == 0 and result["outcome"] == "doctor_referral"
    best = [q["choices"][0] for q in questions]
    result = client.post("/api/v1/questionnaire/submit", headers=auth, json={**body, "answers": best}).json()
    assert result["final_score"] == 100 and result["outcome"] == "relieved_calm"

    assert client.post("/api/v1/report/generate", headers=auth, json=body).status_code == 200
    mine = client.get(f"{WEB}/sessions/my-sessions", headers=auth).json()
    assert mine[0]["session_type"] == "vr" and mine[0]["has_report"]
    assert client.get(f"{WEB}/reports/{sid}/download", headers=auth).content[:4] == b"%PDF"


def test_enter_the_website_with_only_a_name(client, admin):
    base = "/dashboard/api/v1/dashboard"
    first, second = (client.post(f"{base}/user/enter", json={"name": "  Sara   Khan "}).json() for _ in range(2))
    assert first["name"] == "Sara Khan"
    # The same name is a different person, who sees nothing of the first
    assert first["user_id"] != second["user_id"] and len(first["user_id"]) == 6
    mine, theirs = ({"Authorization": f"Bearer {v['access_token']}"} for v in (first, second))
    made = client.post(f"{base}/sessions/create", json={"session_type": "web"}, headers=mine)
    sid = made.json()["session_id"]
    assert client.get(f"{base}/sessions/{sid}", headers=mine).status_code == 200
    assert client.get(f"{base}/sessions/{sid}", headers=theirs).status_code == 403
    assert client.get(f"{base}/sessions/my-sessions", headers=theirs).json() == []
    # The number opens the same account in the headset, but only with the right name
    login = "/api/v1/user/login"
    assert client.post(login, json={"name": "sara khan", "user_id": first["user_id"]}).status_code == 200
    assert client.post(login, json={"name": "Ali", "user_id": first["user_id"]}).status_code == 403
    for name in ("", "   ", "123", "x" * 61):
        assert client.post(f"{base}/user/enter", json={"name": name}).status_code == 422
    # A closed account cannot start again, even though its browser still remembers it
    assert client.delete(f"{base}/admin/users/{first['user_id']}", headers=admin).status_code == 200
    assert client.post(f"{base}/sessions/create", json={"session_type": "web"}, headers=mine).status_code == 403
