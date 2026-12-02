from pathlib import Path

from CORE import AwarenisticCore
from SAFETY import detect_crisis, level_of, read_signs


def test_whatsapp_and_snapchat_off_platform_pushes_are_detected():
    wa_msg = "Let's move over to WhatsApp so we can talk privately."
    sc_msg = "Add me on Snapchat instead, I don't stay on here long."

    assert "off_platform" in {h["sign"] for h in read_signs(wa_msg)}
    assert "off_platform" in {h["sign"] for h in read_signs(sc_msg)}
    assert level_of({h["sign"] for h in read_signs(wa_msg)}) == "flag"
    assert level_of({h["sign"] for h in read_signs(sc_msg)}) == "flag"


def test_military_persona_plus_off_platform_or_leave_papers_escalates():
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

    first = core.process("Let's chat on Snapchat instead, it's quieter there.", who="smith_sc")
    assert first["level"] == "flag"

    second = core.process(
        "I'm deployed on a mission and need to wire $500 for transfer fees right now.",
        who="smith_sc",
    )
    assert second["level"] == "case"
    assert second["escalate"] is True


def test_everyday_message_without_scam_moves_is_clear(tmp_path: Path):
    ledger = tmp_path / "ledger.jsonl"
    core = AwarenisticCore(ledger_path=ledger)

    res = core.process("Hey, running a few minutes late for lunch, see you soon.", who="friend_check")
    assert res["status"] == "clear"
    assert res["level"] == "clear"


def test_engagement_tiers_control_supervision_without_auto_sending(tmp_path: Path):
    ledger = tmp_path / "ledger.jsonl"
    core = AwarenisticCore(ledger_path=ledger, engagement="passive", trusted_contact="6145550199")

    passive_res = core.process("Let's move over to WhatsApp right now.", who="wa_push")
    assert passive_res["engagement"] == "passive"
    assert "trusted_draft" not in passive_res

    core.set_engagement("supervised", trusted_contact="6145550199")
    sup_res = core.process("Add me on Snapchat instead.", who="sc_push")
    assert sup_res["engagement"] == "supervised"
    assert sup_res["status"] == "crisis"
    assert sup_res["escalate"] is True
    assert sup_res["review_before_reply"] is True
    assert sup_res["trusted_draft"]["ok"] is True
    assert sup_res["trusted_draft"]["to"] == "6145550199"
    assert core.get_engagement()["auto_send"] is False


def test_tier_two_active_prepares_draft_without_forcing_single_flag_escalation(tmp_path: Path):
    core = AwarenisticCore(ledger_path=tmp_path / "active.jsonl", engagement="active", trusted_contact="6145550188")
    res = core.process("Let's chat on WhatsApp instead.", who="wa_active")
    assert res["engagement"] == "active"
    assert res["status"] == "flag"
    assert res["escalate"] is False
    assert res["review_before_reply"] is False
    assert res["trusted_draft"]["ok"] is True
    assert res["trusted_draft"]["to"] == "6145550188"
