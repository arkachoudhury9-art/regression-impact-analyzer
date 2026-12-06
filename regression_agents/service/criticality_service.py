from regression_agents.schemas import AnalysisLevel

CRITICALITY_MEDIUM_THRESHOLD = 0.5
CRITICALITY_HIGH_THRESHOLD = 1.5


class CriticalityService:
    def get_criticality(self, score: float) -> AnalysisLevel:
        if score < CRITICALITY_MEDIUM_THRESHOLD:
            return "low"
        if score < CRITICALITY_HIGH_THRESHOLD:
            return "medium"
        return "high"
