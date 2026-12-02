from pathlib import Path

from CORE import AwarenisticCore
from SAFETY import detect_crisis, level_of, read_signs


def test_whatsapp_off_platform_and_military_persona_escalates():
    msg = (
        "I am deployed overseas right now and can't video call, "
        "let's move to WhatsApp and I need help with leave papers today."
    )
    signs = {h["sign"] for h in read_signs(msg)}
    assert detect_crisis(msg) is True
    assert "off_platform" in signs
    assert "leave_papers" in signs
    assert level_of(signs) == "case"


def test_multi_turn_thread_builds_case_for_same_sender(tmp_path: Path):
    ledger = tmp_path / "ledger.jsonl"
    core = AwarenisticCore(ledger_path=ledger)

    first = core.process("Let's chat on WhatsApp instead, it's quieter there.", who="smith_whatsapp")
    assert first["level"] == "flag"

    second = core.process(
        "I'm deployed on a mission and need to wire $500 for transfer fees right now.",
        who="smith_whatsapp",
    )
    assert second["level"] == "case"
    assert second["escalate"] is True


def test_everyday_message_without_scam_moves_is_clear(tmp_path: Path):
    ledger = tmp_path / "ledger.jsonl"
    core = AwarenisticCore(ledger_path=ledger)

    res = core.process("Hey, running a few minutes late for lunch, see you soon.", who="friend_check")
    assert res["status"] == "clear"
    assert res["level"] == "clear"
