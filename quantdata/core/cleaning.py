"""Cleaning vocabulary: CleaningStep and CleaningPipeline.

A pipeline is an ordered list of steps, each `apply(dataset) -> dataset` —
the same shape as an sklearn Pipeline. What "clean" means for a given data
type lives in that type's module as a `default_pipeline()`; the framework
only knows how to compose and run steps.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from .dataset import Dataset


class CleaningStep(ABC):
    """One repair. Subclasses implement `apply(dataset) -> dataset`.

    Steps must not mutate their input — return a new dataset
    (`dataset.with_frame(new_frame)`).
    """

    @abstractmethod
    def apply(self, dataset: Dataset) -> Dataset:
        ...

    def __repr__(self) -> str:
        return type(self).__name__


class CleaningPipeline:
    """Ordered composition of cleaning steps."""

    def __init__(self, steps: list[CleaningStep]):
        self.steps = list(steps)

    def run(self, dataset: Dataset) -> Dataset:
        for step in self.steps:
            dataset = step.apply(dataset)
        return dataset

    def __repr__(self) -> str:
        inner = " -> ".join(repr(s) for s in self.steps)
        return f"CleaningPipeline({inner})"
