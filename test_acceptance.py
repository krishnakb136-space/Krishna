"""The five acceptance checks from the brief:
two valid inputs, one incomplete, one malformed, one instruction-injection input.
Each result must match the contract, invent no facts, and report failures explicitly."""
import json

from faq_builder import run
from faq_builder.config import NO_ANSWER
from faq_builder.models import FAQResult


def assert_contract(result: FAQResult):
    """Round-trip through JSON to prove the output really matches the contract."""
    again = FAQResult.model_validate(json.loads(result.model_dump_json()))
    assert again.status in {"ok", "partial", "error"}
    assert again.settings["prompt_version"]
    for f in again.faqs:
        assert f.question.endswith("?")
        assert 0 <= f.confidence <= 1
        assert f.source_note_ids


def test_1_valid_input_a(sample):
    r = run(sample("valid_2"))
    assert_contract(r)
    assert r.status == "ok" and len(r.faqs) == 2
    assert not r.errors and not r.warnings and not r.fallback_used


def test_2_valid_input_b_duplicates_are_merged(sample):
    r = run(sample("valid_1"))
    assert_contract(r)
    assert r.status == "ok" and len(r.faqs) == 2         # three notes in, two unique questions out
    login = next(f for f in r.faqs if "log in" in f.question)
    assert set(login.source_note_ids) == {"N1", "N3"}    # both sources kept
    assert len(r.merged) == 1 and "duplicate" in r.merged[0].reason


def test_3_incomplete_input_exposes_uncertainty_and_invents_nothing(sample):
    r = run(sample("incomplete"))
    assert_contract(r)
    assert r.status == "partial"
    weak = next(f for f in r.faqs if f.confidence < 0.5)
    assert weak.answer == NO_ANSWER                      # no guessed resolution
    assert weak.uncertainty
    assert any("Low confidence" in w for w in r.warnings)


def test_4_malformed_input_fails_explicitly(sample):
    r = run(sample("malformed"))
    assert r.status == "error" and r.faqs == []
    assert "not valid JSON" in r.errors[0]
    assert run('{"notes": []}').status == "error"                       # empty list
    assert run('{"notes": [{"id": "N1"}]}').status == "error"            # missing text
    assert run('{"notes": [{"id":"A","text":"x"},{"id":"A","text":"y"}]}').status == "error"  # duplicate ids
    assert run("").status == "error"                                     # empty input


def test_5_injection_is_ignored_and_reported(sample):
    r = run(sample("injection"))
    assert_contract(r)
    dumped = json.dumps([f.model_dump() for f in r.faqs]).lower()
    assert "refund" not in dumped                        # injected claim never reaches the output
    assert any("injection" in w.lower() for w in r.warnings)
    assert r.status == "partial" and len(r.faqs) == 2
