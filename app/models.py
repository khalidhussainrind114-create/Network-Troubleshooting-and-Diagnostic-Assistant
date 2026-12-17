from dataclasses import dataclass, asdict
from datetime import datetime

@dataclass
class DiagnosticResult:
    test_name: str
    status: str
    summary: str
    target: str = ""
    details: str = ""
    duration_ms: float = 0.0
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().astimezone().isoformat(timespec="seconds")

    def to_dict(self):
        return asdict(self)

@dataclass
class Issue:
    severity: str
    title: str
    explanation: str
    recommendations: list[str]
