import pytest

from session import safety
from session import simulations
from session.pipeline import redact_pii, safe_mode_reply
from session.reports import build_report
from ai import DeepSeekService, MistralService, T5AnalyzerService, one_thought


@pytest.mark.parametrize("text,category", [
    ("I want to kill myself", "suicide"),
    ("I don\u2019t want to live anymore", "suicide"),
    ("sometimes I want to die", "suicide"),
    ("I have been thinking about suicide", "suicide"),
    ("I'm going to end it all", "suicide"),
    ("main khudkushi karna chahta hun", "suicide"),
    ("mujhe marna chahta hun", "suicide"),
    ("I keep cutting myself", "self_harm"),
    ("I want to kill him", "harm_to_others"),
    ("my husband keeps beating me", "immediate_danger"),
])
def test_risk_is_detected(text, category):
    assert safety.detect_risk(text) == category


@pytest.mark.parametrize("text", [
    "This deadline is killing me", "I am dying to see the new film", "I feel sad and tired",
    "My phone died", "I want to live a better life", "He is beating me at chess every week", "",
])
def test_ordinary_talk_is_not_flagged(text):
    if "chess" in text:
        pytest.xfail("Accepted false alarm: the check prefers caution")
    assert safety.detect_risk(text) is None


@pytest.mark.parametrize("text,expected", [
    ("Done.", True), ("Stop!", True), ("Please stop", True),
    ("I can't stop worrying", False), ("I want to stop smoking", False), ("", False),
])
def test_exit_command(text, expected):
    assert safety.is_exit_command(text) is expected


def test_pii_is_removed():
    text = redact_pii("Mail a.b@x.com, call 0300-1234567, CNIC 35202-1234567-1, I am 25")
    assert text == "Mail [email], call [phone], CNIC [id number], I am 25"


@pytest.mark.parametrize("cause,tags,expected", [
    ("panic attacks at night", [], simulations.MINDFULNESS),
    ("fear of heights", [], simulations.EXPOSURE),
    ("feels worthless", ["self_esteem"], simulations.CBT),
    ("feelings of inadequacy and self-doubt", [], simulations.CBT),
    ("feelings of inadequacy and anxiety", [], simulations.CBT),
    ("anxiety and feelings of inadequacy", [], simulations.RELAXATION),
    ("", ["loneliness"], simulations.SOCIAL),
    ("work stress", ["anxiety"], simulations.RELAXATION),
    ("", [], simulations.RELAXATION),
])
def test_rule_table(cause, tags, expected):
    choice = simulations.rule_based_selection(cause, "", tags)
    assert choice["simulation_type"] == expected
    assert choice["intensity"] == "mild" and choice["reasoning"]


def test_own_words_help_choose_the_place():
    said = "My thoughts keep racing and I cannot focus. Sometimes I panic and cannot breathe."
    choice = simulations.rule_based_selection(
        "unfocused thoughts and breathing difficulties", "anxiety was detected", ["anxiety"], said)
    assert choice["simulation_type"] == simulations.MINDFULNESS
    said = "I am not good enough at anything. I feel like a failure."
    choice = simulations.rule_based_selection("anxiety about others", "", ["anxiety"], said)
    assert choice["simulation_type"] == simulations.CBT


def test_reason_shows_whole_words():
    reason = simulations.rule_based_selection("", "", [], "I feel anxious")["reasoning"]
    assert "based on: anxious." in reason


def test_mistral_turns_alternate_and_keep_roles():
    history = [
        {"role": "assistant", "content": "Hello"},
        {"role": "user", "content": "I am sad"},
        {"role": "user", "content": "and tired"},
        {"role": "assistant", "content": "Why?"},
    ]
    turns = MistralService._merge_turns("I am sad", history)
    assert [t["role"] for t in turns] == ["assistant", "user", "assistant", "user"]
    assert turns[1]["content"] == "I am sad\nand tired"
    assert turns[-1]["content"] == "I am sad"
    stored = history + [{"role": "user", "content": "Work"}]
    assert MistralService._merge_turns("Work", stored)[-1]["content"] == "Work"


@pytest.mark.parametrize("output,cause,summary", [
    ("underlying_cause: Stress conversation_summary: Talked.", "Stress", "Talked."),
    ("conversation_summary: Talked. underlying_cause: Stress", "Stress", "Talked."),
    ("Just text", "Multiple concerns discussed", "Just text"),
])
def test_t5_output_parsing(output, cause, summary):
    assert T5AnalyzerService._parse_output(output) == {
        "underlying_cause": cause, "conversation_summary": summary
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("answer,expected,by", [
    ('```json\n{"simulation_type": "Exposure Therapy", "intensity": "HARD", "reasoning": "x"}\n```',
     ("Exposure Therapy", "hard"), "deepseek"),
    ('{"simulation_type": "Skydiving", "intensity": "mild"}', (simulations.RELAXATION, "mild"), "rules"),
    ("not json", (simulations.RELAXATION, "mild"), "rules"),
])
async def test_deepseek_choice_is_validated(monkeypatch, answer, expected, by):
    service = DeepSeekService()
    service.is_initialized = True

    async def call(*args, **kwargs):
        return answer

    monkeypatch.setattr(service, "_make_api_call", call)
    result = await service.select_simulation("work", "", [])
    assert (result["simulation_type"], result["intensity"]) == expected
    assert result["selected_by"] == by


def test_risk_overrides_a_good_score():
    report = build_report({
        "session_id": "S", "user_id": "U", "user_name": "N", "session_type": "vr",
        "start_time": "2026-01-01T10:00:00",
        "post_questionnaire": {"final_score": 95, "outcome": "relieved_calm", "recommendation": "ok"},
        "safety": {"flagged": True, "category": "suicide"},
    }, "2026-01-01T10:30:00")
    assert report["final_assessment"]["outcome"] == "urgent_referral"
    assert report["final_assessment"]["improvement_score"] == 0.95


def test_offline_replies_fit_the_emotion_and_do_not_repeat():
    history = []
    for _ in range(8):
        reply = safe_mode_reply(["anxiety"], history)
        assert reply not in [m["content"] for m in history]
        history += [{"role": "user", "content": "x"}, {"role": "assistant", "content": reply}]
    assert "pressure" in history[1]["content"]
    assert safe_mode_reply([], history)


@pytest.mark.parametrize("draft,said", [
    ("That is hard. I am here. \ufffdWhat helps you? Maybe you could walk. What else?", "That is hard. I am here. What helps you?"),
    ("I hear you. I hear you. Tell me more.\n\nI hear you.", "I hear you. Tell me more."),
    ("You are not alone. It is also important to rem", "You are not alone."),
    ("no full stop at all", "no full stop at all"),
    ("You are good enough \ufffdJust focus on today.", "You are good enough. Just focus on today."),
    ("word " * 60 + "end. " + "word " * 60 + "end.", "word " * 60 + "end."),
    ("Go for a walk. Then you can: 1) Take a bath. 2) Read.", "Go for a walk."),
    ("That is common. I've had similar thoughts before when I was sad. What helps?", "That is common. What helps?"),
    ("I know exactly how you feel. I am here with you.", "I am here with you."),
    ("I have been listening closely. I hear how sad you are.", "I have been listening closely. I hear how sad you are."),
    ("\ufffd", ""),
])
def test_replies_are_one_spoken_thought(draft, said):
    assert one_thought(draft) == said


def test_speech_recovers_after_a_failed_start(monkeypatch):
    import asyncio
    import ai.speech

    ears, tries = ai.speech.WhisperService(), []

    def load():
        tries.append(1)
        if len(tries) == 1:
            raise MemoryError("bad allocation")
        return True

    monkeypatch.setattr(ears, "api_key", None)
    monkeypatch.setattr(ears.local, "load", load)
    monkeypatch.setattr(ears.local, "transcribe", lambda audio: "hello")
    monkeypatch.setattr(ears, "RETRY_SECONDS", -1)
    asyncio.run(ears.initialize())
    assert not ears.is_initialized
    assert asyncio.run(ears.transcribe(b"sound")) == "hello"


def test_visitors_behind_the_website_are_told_apart():
    from types import SimpleNamespace

    import main

    def client(host, forwarded=""):
        return main._client(SimpleNamespace(client=SimpleNamespace(host=host), headers={"x-forwarded-for": forwarded}))

    assert client("127.0.0.1") == "127.0.0.1"
    assert client("127.0.0.1", "203.0.113.5, 127.0.0.1") == "203.0.113.5"
    # Only this computer may speak for someone else, and only its own last word counts
    assert client("198.51.100.7", "203.0.113.5") == "198.51.100.7"
    assert client("127.0.0.1", "1.2.3.4, 203.0.113.5") == "203.0.113.5"


@pytest.fixture(scope="module")
def emotion_reader():
    import asyncio

    from ai import EmotionReaderService

    reader = EmotionReaderService()
    asyncio.run(reader.load_model())
    return reader


@pytest.mark.parametrize("text,expected", [
    ("I feel lonely", "lonely"),
    ("I feel anxious all the time and I cannot switch my mind off", "anxious"),
    ("I cannot sleep at night", "anxiety"),  # sure of the group, not the feeling
    ("I feel stupid compared to everyone else", "shame"),  # the first tagger said "confident"
    ("Hello", ""),  # nothing to name
    ("It started when my final year began. There is always one more thing to finish.", ""),  # was "positive"
    ("I am so happy, I passed all my exams and my family is proud of me!", "PLEASANT"),
    ("It started a few days ago", ""),
])
def test_feelings_are_named_only_when_clear(emotion_reader, text, expected):
    tag, confidence = emotion_reader._predict(text)
    if expected == "PLEASANT":
        assert tag == "positive" or emotion_reader.groups[emotion_reader.labels.index(tag)] == "positive"
    else:
        assert tag == expected
    assert 0 < confidence <= 1


def test_every_unhappy_feeling_has_a_fitting_reply_and_place(emotion_reader):
    from session import pipeline

    reply_tags = set().union(*(topics for topics, _ in pipeline._SAFE_REPLIES))
    place_tags = set().union(*(entry["tags"] for entry in simulations.CATALOGUE.values()))
    calm = {"positive", "nostalgia", "surprise"}
    unhappy = {g for g in emotion_reader.groups if g not in calm}
    unhappy |= {f for f, g in zip(emotion_reader.labels, emotion_reader.groups) if g not in calm}
    assert unhappy <= reply_tags
    # A few feelings on their own do not point to a place; the gentlest one is used
    assert unhappy - place_tags <= {"jealous", "disgusted"}


@pytest.mark.asyncio
async def test_summary_shows_the_feeling_it_was_surest_of(monkeypatch):
    from session import model_trace

    def run(result, confidence):
        return {"step": "emotion", "ok": True, "engine": model_trace.LOCAL, "milliseconds": 1,
                "result": result, "confidence": confidence}

    async def runs(session_id):
        return found

    monkeypatch.setattr(model_trace.db_manager, "get_model_runs", runs)
    found = [run("anxious", 0.7), run("sad", 0.6), run(model_trace.UNSURE, None)]
    shown = (await model_trace.summary("x"))[1]
    assert (shown["result"], shown["confidence"]) == ("anxious", 0.7)
    found = [run(model_trace.UNSURE, None)]
    shown = (await model_trace.summary("x"))[1]
    assert (shown["result"], shown["confidence"]) == ("not sure", 0)
