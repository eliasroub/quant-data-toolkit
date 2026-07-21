"""Quality checks for text corpora."""
from __future__ import annotations

from ..core import Issue, QualityCheck, Severity
from .corpus import TextCorpus


class EmptyDocumentCheck(QualityCheck):
    """Documents whose text is empty or whitespace — extraction failed."""

    issue_type = "empty_document"

    def run(self, dataset: TextCorpus) -> list[Issue]:
        df = dataset.frame
        mask = df["text"].str.strip() == ""
        issues = []
        for _, r in df.loc[mask, ["source", "date"]].iterrows():
            issues.append(Issue(
                entity=r["source"],
                issue_type=self.issue_type,
                date=r["date"].date(),
                description="Document text is empty (extraction failure?).",
                severity=Severity.HIGH,
            ))
        return issues


class EncodingArtifactCheck(QualityCheck):
    """Replacement characters and mojibake left by bad decoding."""

    issue_type = "encoding_artifact"
    ARTIFACTS = ("�", "â€™", "â€œ", "â€\x9d", "Ã©")

    def run(self, dataset: TextCorpus) -> list[Issue]:
        df = dataset.frame
        issues = []
        for _, r in df.iterrows():
            found = [a for a in self.ARTIFACTS if a in r["text"]]
            if found:
                issues.append(Issue(
                    entity=r["source"],
                    issue_type=self.issue_type,
                    date=r["date"].date(),
                    description=f"Encoding artifacts found: {found}",
                    severity=Severity.MEDIUM,
                ))
        return issues


class DuplicateDocumentCheck(QualityCheck):
    """Identical text appearing under more than one (source, date)."""

    issue_type = "duplicate_document"

    def run(self, dataset: TextCorpus) -> list[Issue]:
        df = dataset.frame
        nonempty = df[df["text"].str.strip() != ""]
        dupes = nonempty[nonempty.duplicated(subset="text", keep=False)]
        issues = []
        for _, r in dupes.iterrows():
            issues.append(Issue(
                entity=r["source"],
                issue_type=self.issue_type,
                date=r["date"].date(),
                description="Document text is identical to another document in the corpus.",
                severity=Severity.LOW,
            ))
        return issues
