from pathlib import Path

from pydantic import Field
from robot.api import TestSuite

from .plan import Contract


class Step(Contract):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]+$")
    keyword: str
    expect: str
    exclusive: tuple[str, ...]
    operationKeyRef: str | None = None
    checkRef: str | None = None


class Case(Contract):
    testId: str
    steps: tuple[Step, ...] = Field(min_length=1)


class Metadata(Contract):
    suiteId: str
    tests: tuple[Case, ...] = Field(min_length=1)


def read_source(path: Path):
    """RF parst nur die Suite. Library- und Resource-Imports bleiben inaktiv."""
    meta = Metadata.model_validate_json(path.with_suffix(".json").read_bytes())
    suite = TestSuite.from_file_system(path)
    ids = set()
    for case, test in zip(meta.tests, suite.tests, strict=True):
        tags = [tag[3:] for tag in test.tags if tag.startswith("id:")]
        if tags != [case.testId] or case.testId in ids or not test.doc:
            raise ValueError("Unklare Test-ID oder fehlendes Prüfziel")
        ids.add(case.testId)
        steps = set()
        for step, call in zip(case.steps, test.body, strict=True):
            if (
                step.id in steps
                or call.type != "KEYWORD"
                or call.name != step.keyword
                or not call.args
                or call.args[0] != step.id
            ):
                raise ValueError("Schritt nicht eindeutig")
            steps.add(step.id)
    return meta, [
        item.name for item in suite.resource.imports if item.type == "RESOURCE"
    ]
