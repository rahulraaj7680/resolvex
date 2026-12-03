"""AI services for issue classification, duplicate detection, and priority scoring."""

from dataclasses import dataclass
from datetime import datetime, timezone
import math
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.naive_bayes import MultinomialNB

from app.models.domain import Issue, IssuePriority, IssueStatus


@dataclass(frozen=True)
class CategoryPrototype:
    slug: str
    name: str
    risk_weight: float
    training_samples: tuple[str, ...]


CATEGORY_CORPUS: tuple[CategoryPrototype, ...] = (
    CategoryPrototype(
        slug="electrical",
        name="Electrical / Equipment",
        risk_weight=28.0,
        training_samples=(
            "ceiling fan making unusual noise in classroom",
            "power outlet sparking electrical short circuit socket",
            "projector bulb flickering tube light not working",
            "switchboard burnt smell voltage fluctuation tripped breaker",
            "lab computer equipment power supply failure ups beeping",
            "corridor lights dead dark stairwell lighting outage",
        ),
    ),
    CategoryPrototype(
        slug="plumbing",
        name="Plumbing & Water",
        risk_weight=26.0,
        training_samples=(
            "water leakage leaking pipe washroom ceiling dripping",
            "tap broken restroom sink flooded clogged drain",
            "drinking water cooler not working low pressure",
            "bathroom toilet flush broken sewer odor overflow",
            "overhead tank leaking water supply stopped hostel",
        ),
    ),
    CategoryPrototype(
        slug="it-network",
        name="IT & Network",
        risk_weight=22.0,
        training_samples=(
            "wifi not working slow internet disconnection router down",
            "lan ethernet port dead network outage seminar hall",
            "smart board software crash printer offline campus portal",
            "access point blinking red packet loss weak signal",
            "server lab internet connection drops every five minutes",
        ),
    ),
    CategoryPrototype(
        slug="classroom",
        name="Classroom Infrastructure",
        risk_weight=16.0,
        training_samples=(
            "broken bench desk chair wobbly podium lecture hall",
            "whiteboard damaged door hinge lock broken window glass",
            "curtain rod fallen blackboard cracked acoustic panel loose",
            "classroom door latch jammed seating capacity damaged",
        ),
    ),
    CategoryPrototype(
        slug="hvac",
        name="HVAC & Cooling",
        risk_weight=18.0,
        training_samples=(
            "air conditioner not cooling ac leaking water warm room",
            "ventilation exhaust fan stopped auditorium hot humid",
            "thermostat error hvac unit noisy compressor rattling",
        ),
    ),
    CategoryPrototype(
        slug="hostel",
        name="Hostel Maintenance",
        risk_weight=20.0,
        training_samples=(
            "hostel room bed frame cupboard lock wardrobe hinge broken",
            "geyser hot water heater not working dormitory corridor",
            "hostel mess dining hall fan mosquito mesh torn",
            "balcony railing loose room door stopper damaged",
        ),
    ),
    CategoryPrototype(
        slug="sanitation",
        name="Sanitation & Cleanliness",
        risk_weight=15.0,
        training_samples=(
            "garbage bin overflowing unclean washroom bad odor",
            "dustbin not emptied corridor littering sweeping required",
            "cafeteria hygiene spill floor slippery cleaning needed",
        ),
    ),
    CategoryPrototype(
        slug="safety",
        name="Safety & Security",
        risk_weight=35.0,
        training_samples=(
            "fire extinguisher expired emergency exit blocked alarm fault",
            "cctv camera offline dark pathway broken staircase railing",
            "main gate lock broken unauthorized entry safety hazard",
            "exposed live wire dangerous glass shards emergency",
        ),
    ),
)

_SLUG_TO_PROTO = {c.slug: c for c in CATEGORY_CORPUS}


class CampusAIEngine:
    """Lightweight, explainable NLP engine trained in-memory at startup."""

    def __init__(self) -> None:
        texts: list[str] = []
        labels: list[str] = []
        for cat in CATEGORY_CORPUS:
            for sample in cat.training_samples:
                texts.append(sample)
                labels.append(cat.slug)

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        X = self.vectorizer.fit_transform(texts)
        self.classifier = MultinomialNB(alpha=0.35)
        self.classifier.fit(X, labels)
        self.classes = list(self.classifier.classes_)

    def classify_issue(self, title: str, description: str) -> dict:
        """Predict the top campus issue category with calibrated confidence."""
        combined = f"{title} {description}".strip()
        vec = self.vectorizer.transform([combined])
        probs = self.classifier.predict_proba(vec)[0]

        # Keyword boost for domain terms so short descriptions remain accurate
        lower = combined.lower()
        keyword_hits: dict[str, list[str]] = {
            "electrical": ["fan", "light", "socket", "power", "electric", "breaker", "bulb", "projector", "switch", "spark"],
            "plumbing": ["water", "leak", "pipe", "tap", "flush", "drain", "sink", "washroom", "cooler", "flood"],
            "it-network": ["wifi", "wi-fi", "internet", "network", "lan", "router", "ethernet", "printer", "signal"],
            "classroom": ["desk", "chair", "bench", "whiteboard", "podium", "door", "window", "classroom"],
            "hvac": ["ac", "air conditioner", "cooling", "hvac", "ventilation", "thermostat"],
            "hostel": ["hostel", "dorm", "geyser", "bed", "cupboard", "wardrobe", "mess"],
            "sanitation": ["clean", "garbage", "dustbin", "trash", "odor", "smell", "dirty", "sanitation", "hygiene"],
            "safety": ["fire", "cctv", "hazard", "emergency", "exit", "railing", "exposed wire", "security"],
        }

        adjusted = np.array(probs, dtype=float)
        matched_keywords: dict[str, list[str]] = {}
        for idx, slug in enumerate(self.classes):
            hits = [kw for kw in keyword_hits.get(slug, []) if re.search(rf"\b{re.escape(kw)}\b", lower)]
            matched_keywords[slug] = hits
            if hits:
                adjusted[idx] += 0.18 * len(hits)

        total = float(adjusted.sum()) or 1.0
        normalized = adjusted / total

        ranked_indices = np.argsort(normalized)[::-1]
        best_idx = int(ranked_indices[0])
        best_slug = self.classes[best_idx]
        best_proto = _SLUG_TO_PROTO[best_slug]

        candidates = [
            {
                "slug": self.classes[int(i)],
                "name": _SLUG_TO_PROTO[self.classes[int(i)]].name,
                "confidence": round(float(normalized[int(i)]), 3),
            }
            for i in ranked_indices[:3]
        ]

        hits_for_best = matched_keywords.get(best_slug, [])
        explanation = (
            f"Matched domain terms ({', '.join(hits_for_best[:4])}) with semantic profile for {best_proto.name}."
            if hits_for_best
            else f"Classified via n-gram text similarity to historical {best_proto.name} reports."
        )

        return {
            "suggested_category_slug": best_slug,
            "suggested_category_name": best_proto.name,
            "confidence": round(float(normalized[best_idx]), 3),
            "explanation": explanation,
            "candidates": candidates,
        }

    def find_duplicates(
        self,
        title: str,
        description: str,
        open_issues: list[Issue],
        location_id: str | None = None,
        exclude_issue_id: str | None = None,
        threshold: float = 0.22,
    ) -> list[dict]:
        """Compute TF-IDF cosine similarity against active open issues."""
        candidates = [
            issue
            for issue in open_issues
            if issue.id != exclude_issue_id
            and not issue.is_archived
            and issue.status not in (IssueStatus.CLOSED, IssueStatus.REJECTED)
        ]
        if not candidates:
            return []

        query_text = f"{title} {description}".strip()
        corpus = [f"{iss.title} {iss.description}".strip() for iss in candidates]

        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        matrix = vec.fit_transform([query_text, *corpus])
        sims = cosine_similarity(matrix[0:1], matrix[1:])[0]

        results: list[dict] = []
        for idx, issue in enumerate(candidates):
            score = float(sims[idx])
            if location_id and issue.location_id == location_id:
                score = min(1.0, score + 0.12)
            if score >= threshold:
                loc_label = (
                    f"{issue.location.building} · {issue.location.room}" if issue.location else None
                )
                results.append(
                    {
                        "issue_id": issue.id,
                        "title": issue.title,
                        "status": issue.status.value,
                        "priority": issue.priority.value,
                        "similarity": round(score, 3),
                        "location_label": loc_label,
                        "created_at": issue.created_at,
                    }
                )

        results.sort(key=lambda item: item["similarity"], reverse=True)
        return results[:5]

    def recommend_priority(
        self,
        title: str,
        description: str,
        category_slug: str | None = None,
        affected_users_count: int = 1,
        pending_hours: float = 0.0,
    ) -> dict:
        """Explainable multi-factor priority scoring (0-100 scale)."""
        text = f"{title} {description}".lower()
        score = 15.0
        reasons: list[str] = []

        # 1. Category base risk
        if not category_slug:
            category_slug = self.classify_issue(title, description)["suggested_category_slug"]
        proto = _SLUG_TO_PROTO.get(category_slug)
        if proto:
            score += proto.risk_weight
            reasons.append(f"Category '{proto.name}' baseline operational weight (+{int(proto.risk_weight)})")

        # 2. Urgency / hazard keywords
        critical_terms = ("fire", "spark", "sparking", "shock", "flood", "flooding", "exposed wire", "emergency", "gas", "collapse")
        high_terms = ("outage", "broken", "blocked", "dead", "no water", "no power", "down", "overflow", "leaking")
        medium_terms = ("noise", "unusual noise", "flickering", "slow", "loose", "damaged", "dripping", "jammed")

        if any(term in text for term in critical_terms):
            score += 38.0
            reasons.append("Safety/emergency hazard indicators detected (+38)")
        elif any(term in text for term in high_terms):
            score += 22.0
            reasons.append("Service disruption keywords detected (+22)")
        elif any(term in text for term in medium_terms):
            score += 10.0
            reasons.append("Equipment degradation or intermittent fault indicators (+10)")

        # 3. Affected users count (logarithmic scaling)
        if affected_users_count > 1:
            impact_bonus = min(22.0, round(6.0 * math.log2(affected_users_count), 1))
            score += impact_bonus
            reasons.append(f"Impacts ~{affected_users_count} campus users (+{impact_bonus})")

        # 4. Pending duration
        if pending_hours >= 24:
            age_bonus = min(15.0, round(pending_hours / 12.0, 1))
            score += age_bonus
            reasons.append(f"Pending for {int(pending_hours)}h (+{age_bonus})")

        # 5. Operational location impact
        if any(zone in text for zone in ("lab", "auditorium", "server", "exam", "hostel", "classroom")):
            score += 8.0
            reasons.append("Affects active academic or residential zone (+8)")

        score = min(100.0, round(score, 1))
        if score >= 75.0:
            priority = IssuePriority.CRITICAL
        elif score >= 55.0:
            priority = IssuePriority.HIGH
        elif score >= 32.0:
            priority = IssuePriority.MEDIUM
        else:
            priority = IssuePriority.LOW

        return {
            "suggested_priority": priority,
            "score": score,
            "reasons": reasons,
        }


ai_engine = CampusAIEngine()
