"""
Transparent Contextual Urgency Scoring Engine (CRITICAL / HIGH / MEDIUM / LOW).
Formula: Score = 40*S + 25*H + 15*I + 10*V + 10*T  (each factor in [0, 1], total 0-100)
"""
from typing import Dict, Any, List


CRITICAL_KEYWORDS = [
    "pipeline burst", "major water pipeline burst", "flooded", "flooding",
    "live wire", "electric wire", "electrocution", "spark", "sparks", "fire", "gas leak",
    "blast", "collapse", "leaning pole", "armed", "fight", "violence", "attack",
    "life-threatening", "serious accident", "severe sewage overflow",
    "తెగిపడిన", "ప్రమాదం", "అత్యవసర", "గొడవ", "short circuit", "exposed wire",
]

HIGH_KEYWORDS = [
    "water leakage", "water lekage", "lekage", "leekage", "water is continuously leaking", "continuously leaking", "public pipeline",
    "pipe line", "pipeline leak", "water waste", "wasting", "no water supply", "no drinking water",
    "contaminated", "sewage", "dengue", "malaria", "fever", "vomiting", "illness", "sick",
    "medicines unavailable", "medicine shortages", "essential medicine", "hospital",
    "large garbage", "dangerous pothole", "serious drainage", "pollution", "factory smoke",
    "నీళ్లు వృథాగా", "వృథా అవుతున్నాయి", "పైప్ లైన్", "కలుషిత", "డెంగ్యూ", "జ్వరం",
    "మురుగునీరు", "దుర్వాసన", "దోమలు", "అత్యవసర మందులు", "మందులు అందుబాటులో లేవు",
    "నీళ్లు రావడం లేదు", "నీళ్లు రావట్లేదు", "water supply ledu",
]

VULNERABLE_KEYWORDS = [
    "school", "college", "hospital", "children", "kids", "elderly", "bus stop", "market",
    "పాఠశాల", "కాలేజీ", "పిల్లలు", "ఆసుపత్రి", "హాస్పిటల్",
]

RECURRENCE_KEYWORDS = [
    "days", "week", "daily", "repeated", "again", "still", "no action", "months", "continuously",
    "రోజులుగా", "వారాలుగా", "తరచుగా", "roju", "nundi",
]

MEDIUM_IMPACT_KEYWORDS = [
    "pothole", "potholes", "road damage", "small pothole", "garbage", "streetlight", "street light",
    "drainage", "water supply", "water shortage", "power cut", "traffic",
    "గుంతలు", "చెత్త", "నీటి కొరత", "వీధి దీపాలు", "ట్రాఫిక్",
]


def compute_urgency(
    title: str,
    description: str,
    department: str = "",
    subcategory: str = "",
    duplicate_count: int = 1,
) -> Dict[str, Any]:
    text = f"{title} {description} {department} {subcategory}".lower()
    reasons: List[str] = []

    crit_hits = [kw for kw in CRITICAL_KEYWORDS if kw in text]
    high_hits = [kw for kw in HIGH_KEYWORDS if kw in text]
    med_hits = [kw for kw in MEDIUM_IMPACT_KEYWORDS if kw in text]
    vuln_hits = [kw for kw in VULNERABLE_KEYWORDS if kw in text]
    rec_hits = [kw for kw in RECURRENCE_KEYWORDS if kw in text]

    S = min(1.0, 0.75 + 0.10 * len(crit_hits)) if crit_hits else (0.45 if high_hits else 0.0)
    H = min(1.0, 0.65 + 0.15 * len(high_hits)) if high_hits else 0.0
    base_I = 0.70 if (crit_hits or high_hits) else (0.50 if med_hits else 0.20)
    I = min(1.0, base_I + min(0.30, max(0, duplicate_count - 1) * 0.10))
    V = min(1.0, 0.70 + 0.15 * len(vuln_hits)) if vuln_hits else 0.0
    T = min(1.0, 0.60 + 0.15 * len(rec_hits)) if rec_hits else 0.25

    if crit_hits:
        reasons.append(f"Critical safety/emergency risk ({', '.join(crit_hits[:3])})")
    if high_hits:
        reasons.append(f"High severity civic/health impact ({', '.join(high_hits[:3])})")
    if duplicate_count > 1:
        reasons.append(f"Multiple citizen reports ({duplicate_count} in cluster)")
    elif med_hits:
        reasons.append(f"Civic infrastructure impact ({', '.join(med_hits[:2])})")
    if vuln_hits:
        reasons.append(f"Vulnerable location ({', '.join(vuln_hits[:2])})")

    raw_score = 40 * S + 25 * H + 15 * I + 10 * V + 10 * T
    score = int(round(max(0, min(100, raw_score))))

    # Special Water Leakage & Critical Overrides
    critical_override = False
    is_water_leak = any(k in text for k in [
        "water leak", "water leakage", "water lekage", "lekage", "leekage", "leaking", "pipeline", "pipe line",
        "నీళ్లు వృథా", "వృథా అవుతున్నాయి", "పైప్ లైన్"
    ])
    is_burst_flood = any(k in text for k in ["burst", "flooded", "flooding"])

    if crit_hits or (is_water_leak and is_burst_flood):
        score = max(score, 85)
        priority = "CRITICAL"
        critical_override = True
        reasons.insert(0, "CRITICAL emergency override applied")
    elif is_water_leak or high_hits:
        # Water leakage must NEVER receive LOW priority (HIGH minimum)
        score = max(score, 68)
        priority = "HIGH"
        if is_water_leak:
            reasons.insert(0, "Water leakage rule: minimum HIGH priority")
    elif score >= 80:
        priority = "CRITICAL"
    elif score >= 60:
        priority = "HIGH"
    elif score >= 35 or med_hits:
        score = max(score, 40)
        priority = "MEDIUM"
    else:
        priority = "LOW"

    if not reasons:
        reasons.append("Standard civic service request")

    return {
        "urgency_score": score,
        "priority": priority,
        "critical_override": critical_override,
        "factors": {"S": round(S, 2), "H": round(H, 2), "I": round(I, 2), "V": round(V, 2), "T": round(T, 2)},
        "reason": "; ".join(reasons),
    }
