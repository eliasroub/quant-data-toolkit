import pandas as pd

from quantdata import text
from quantdata.text import TextCorpus, merge_hyphen_splits, merge_splitted_words


def test_pdf_cleaners_repair_hyphenation_and_wrapping():
    # The canonical demo: a PDF splits "inflation" across a line break and
    # hard-wraps mid-sentence.
    demo = "The committee judged that infla-\ntion pressures were\nstill elevated."
    assert merge_splitted_words(merge_hyphen_splits(demo)) == (
        "The committee judged that inflation pressures werestill elevated."
    )


def _corpus(texts):
    return TextCorpus.from_raw(pd.DataFrame({
        "source": [f"doc{i}" for i in range(len(texts))],
        "date": pd.bdate_range("2024-01-01", periods=len(texts)),
        "text": texts,
    }))


def test_audit_flags_empty_encoding_and_duplicate_documents():
    corpus = _corpus([
        "",                              # empty -> extraction failure
        "bad decode â€™ here",           # mojibake
        "same text", "same text",        # duplicates
        "a perfectly fine document.",
    ])
    found = set(text.default_audit().run(corpus).to_frame()["issue_type"])
    assert found == {"empty_document", "encoding_artifact", "duplicate_document"}


def test_default_pipeline_repairs_pdf_artifacts():
    corpus = _corpus(["Growth was mod-\nerate this\nquarter.\n\n\n\nEnd."])
    clean = text.default_pipeline().run(corpus)
    result = clean.frame["text"].iloc[0]
    assert "moderate" in result
    assert "\n\n\n" not in result


def test_clean_corpus_is_clean():
    corpus = _corpus(["First fine document.", "Second fine document."])
    assert text.default_audit().run(corpus).is_clean
