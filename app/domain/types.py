from enum import Enum


class InactivityBucket(Enum):
    ACTIVE = "Ativo"
    OVER_1H = "> 1h"
    OVER_3H = "> 3h"
    OVER_6H = "> 6h"
    OVER_24H = "> 24h"
    NEVER = "Nunca"


class TrendDirection(Enum):
    UP = "up"
    DOWN = "down"
    STABLE = "stable"


PERIOD_OPTIONS = {
    "24 horas": "24 hours",
    "7 dias": "7 days",
    "30 dias": "30 days",
}
