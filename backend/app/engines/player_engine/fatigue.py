def fatigue_performance_multiplier(fatigue: int) -> float:
    fatigue = max(0, min(100, fatigue))
    if fatigue < 20:
        return 1.0
    if fatigue < 50:
        return 1.0 - (fatigue - 20) * 0.002
    if fatigue < 80:
        return 0.94 - (fatigue - 50) * 0.006
    return max(0.65, 0.76 - (fatigue - 80) * 0.004)
