"""Offline tests: no model download needed. Run: python tests/test_offline.py"""
import math, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import torch  # noqa: F401
except ImportError:  # lets these tests run without PyTorch installed
    sys.modules["torch"] = types.ModuleType("torch")

import extras
from paraphrase import replace_synonyms, synonyms


def fake_engine():
    cfg = types.SimpleNamespace(seeding_scheme="lefthash", greenlist_ratio=0.25, bias=2.0, hashing_key=1)
    model = types.SimpleNamespace(config=types.SimpleNamespace(_name_or_path="gpt2"))
    return types.SimpleNamespace(watermark_config=cfg, model=model)


RESULT = dict(detected=True, z_score=7.5, p_value=1e-13, tokens_scored=60, green_tokens=30, green_fraction=0.5)


def test_synonyms_reproducible_and_partial():
    text = "Ocean pollution harms marine life because it is important for people."
    a, b = replace_synonyms(text, 50, seed=7), replace_synonyms(text, 50, seed=7)
    assert a == b and a != text
    assert replace_synonyms(text, 0) == text
    assert a.split()[0][0].isupper()


def test_roc_perfect_and_chance():
    perfect = extras.roc_curve([5, 6, 7], [-1, 0, 1])
    assert perfect["auc"] == 1.0 and perfect["fpr"][0] == 0 and perfect["tpr"][-1] == 1
    assert extras.roc_curve([1, 1], [1, 1])["auc"] == 0.5
    assert math.isnan(extras.roc_curve([], [1])["auc"])


def test_unsigned_report_can_be_forged_but_signed_cannot():
    eng = fake_engine()
    plain = extras.build_report(eng, "hello world", RESULT)
    forged = extras.forge_report(plain)
    assert extras.verify_report(forged)["report_intact"] is True   # unkeyed hash is fooled

    signed = extras.build_report(eng, "hello world", RESULT, signing_key="s3cret")
    v = extras.verify_report(signed, "hello world", "s3cret")
    assert v == {"report_intact": True, "signature": "valid", "text_matches": True}
    forged = extras.forge_report(signed)
    v = extras.verify_report(forged, None, "s3cret")
    assert v["report_intact"] is True and v["signature"] == "invalid"
    assert extras.verify_report(signed, None, "wrong")["signature"] == "invalid"
    assert extras.verify_report(signed)["signature"] == "key_not_given"


def test_stripping_signature_is_caught_and_edit_breaks_hash():
    eng = fake_engine()
    signed = extras.build_report(eng, "t", RESULT, signing_key="k")
    stripped = {k: v for k, v in signed.items() if k != "signature_hmac_sha256"}
    assert extras.verify_report(stripped, None, "k")["signature"] == "missing"
    edited = dict(signed, text_characters=999)
    assert extras.verify_report(edited, None, "k")["report_intact"] is False
    assert extras.verify_report(signed, "t!", "k")["text_matches"] is False


def test_no_key_fingerprint_in_report():
    assert "key_fingerprint" not in str(extras.build_report(fake_engine(), "t", RESULT))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
    print("wordnet:", len(synonyms("important")) > 0, synonyms("important")[:4])
    print(replace_synonyms("Ocean pollution harms marine life because it is important for people.", 50))
