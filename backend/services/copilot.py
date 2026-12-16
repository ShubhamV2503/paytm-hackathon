"""AI Business Copilot with LLM Provider Abstraction (Module F).

All financial and statistical figures are computed deterministically by backend services
before being passed to the explanation layer. Works 100% locally without any paid API key.
"""

from __future__ import annotations

import json
import urllib.request
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from backend.config import get_settings
from backend.data.database import DatabaseManager
from backend.experiments.manager import list_experiments
from backend.models.schemas import CopilotRequest, CopilotResponse
from backend.services.analytics import build_dashboard
from backend.services.ml_engine import run_conversion_ml
from backend.services.opportunity_engine import detect_opportunities


class CopilotProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    def generate_response(self, question: str, context: Dict[str, Any]) -> str:
        raise NotImplementedError


class LocalDeterministicCopilot(CopilotProvider):
    """Zero-dependency, grounded local explanation engine backed by real database computations."""

    provider_name = "local-deterministic-engine"

    def generate_response(self, question: str, context: Dict[str, Any]) -> str:
        q = question.lower()
        merchant_name = context["merchant_name"]
        kpis = context["kpis"]
        methods = context["payment_methods"]
        segments = context["segments"]
        opportunities = context["opportunities"]
        experiments = context["experiments"]
        ml_drivers = context["ml_drivers"]
        trend_delta = context["recent_14d_conversion_delta_pp"]
        top_failure = context["top_failure_reason"]

        best_method = max(methods, key=lambda m: m["conversion_rate"]) if methods else None
        top_contrib_method = max(methods, key=lambda m: m["merchant_contribution"]) if methods else None
        top_opp = opportunities[0] if opportunities else None
        latest_exp = experiments[0] if experiments else None

        if any(k in q for k in ("declin", "drop", "falling", "why is my checkout", "losing")):
            mob_opp = next((o for o in opportunities if "mobile" in o["title"].lower()), None)
            trend_msg = (
                f"Over the recent 14-day window, checkout conversion shifted by {trend_delta:+.2f} pp vs the prior period."
            )
            failure_msg = (
                f"The #1 failure reason in SYNTHETIC logs is `{top_failure['reason']}` ({top_failure['share_pct']}% of failures)."
                if top_failure
                else ""
            )
            driver_msg = (
                f"Explainable ML attributes the largest conversion variance to **{ml_drivers[0]['label']}** ({ml_drivers[0]['importance']}% importance) and **{ml_drivers[1]['label']}** ({ml_drivers[1]['importance']}%)."
                if len(ml_drivers) >= 2
                else ""
            )
            mob_msg = f" {mob_opp['business_problem']}" if mob_opp else ""
            return (
                f"For **{merchant_name}** (SYNTHETIC data), overall checkout conversion is **{kpis['checkout_conversion_rate']}%** "
                f"across {kpis['total_payment_attempts']:,} attempts. {trend_msg} {failure_msg} {driver_msg}{mob_msg}"
            ).strip()

        if any(k in q for k in ("highest success", "which payment method", "best payment", "payment method")):
            lines = [
                f"- **{m['payment_method']}**: {m['conversion_rate']}% conversion, {m['attempt_share_pct']}% share, ₹{m['merchant_contribution']:,.0f} net contribution"
                for m in methods
            ]
            best_str = (
                f"**{best_method['payment_method']}** leads conversion at **{best_method['conversion_rate']}%**"
                if best_method
                else "No payment method data"
            )
            contrib_str = (
                f", while **{top_contrib_method['payment_method']}** generates the highest total net contribution (₹{top_contrib_method['merchant_contribution']:,.0f})."
                if top_contrib_method
                else "."
            )
            return (
                f"For **{merchant_name}**, {best_str}{contrib_str}\n\n"
                + "\n".join(lines)
                + "\n\n*Note: Observational differences reflect customer mix and ticket size; use controlled experiments before assuming causality.*"
            )

        if any(k in q for k in ("most promising", "best experiment", "what should i test", "recommend", "opportunity")):
            if not top_opp:
                return f"No high-confidence opportunities were detected for **{merchant_name}** under the current dataset."
            return (
                f"Your top AI-detected opportunity for **{merchant_name}** is **{top_opp['title']}** "
                f"(Confidence: **{top_opp['confidence_level']}**, Priority Score: {top_opp['priority_score']}/100).\n\n"
                f"**Why it matters:** {top_opp['business_problem']}\n\n"
                f"**Recommended test:** {top_opp['recommended_intervention']} Expected range: {top_opp['expected_impact_range']} "
                f"(~₹{top_opp['expected_incremental_contribution']:,.0f} estimated contribution potential)."
            )

        if any(k in q for k in ("previous experiment", "experiment result", "did my", "explain my experiment", "ab test", "a/b")):
            completed_exps = [e for e in experiments if e.get("report")]
            if not completed_exps:
                return (
                    f"No completed experiments exist yet for **{merchant_name}**. "
                    "Launch one from AI Opportunities or click **Run Demo Experiment** in Judge Demo mode."
                )
            exp = completed_exps[0]
            rep = exp["report"]
            return (
                f"**Experiment:** {exp['name']} (`{exp['status']}`, seed `{exp['random_seed']}`)\n\n"
                f"{rep['executive_summary']}\n\n"
                f"**Key breakdown:** Control converted at **{rep['control']['conversion_rate']}%** (n={rep['control']['sample_size']}), "
                f"while Treatment converted at **{rep['treatment']['conversion_rate']}%** (n={rep['treatment']['sample_size']}). "
                f"Estimated incremental net contribution: **₹{rep['estimated_incremental_contribution']:,.0f}**. "
                f"**Next step:** {rep['next_recommendation']}"
            )

        if any(k in q for k in ("segment", "investigate", "customer", "refund", "discount", "margin")):
            lowest_conv_seg = min(segments, key=lambda s: s["conversion_rate"]) if segments else None
            highest_ref_seg = max(segments, key=lambda s: s["refund_rate"]) if segments else None
            disc_opp = next((o for o in opportunities if "discount" in o["category"].lower()), None)
            parts = [
                f"Across **{merchant_name}**'s customer segments (SYNTHETIC):"
            ]
            if lowest_conv_seg:
                parts.append(
                    f"- **Lowest conversion:** `{lowest_conv_seg['customer_segment']}` at **{lowest_conv_seg['conversion_rate']}%** "
                    f"(AOV ₹{lowest_conv_seg['average_order_value']:,.0f}, Net Contribution ₹{lowest_conv_seg['merchant_contribution']:,.0f})."
                )
            if highest_ref_seg:
                parts.append(
                    f"- **Highest refund rate:** `{highest_ref_seg['customer_segment']}` at **{highest_ref_seg['refund_rate']}%** refunds."
                )
            if disc_opp:
                parts.append(f"- **Margin alert:** {disc_opp['business_problem']}")
            return "\n".join(parts)

        # Default executive brief
        summary = (
            f"**{merchant_name} Executive Snapshot (SYNTHETIC):** "
            f"{kpis['total_payment_attempts']:,} checkout attempts, **{kpis['checkout_conversion_rate']}%** conversion, "
            f"₹{kpis['total_transaction_value']:,.0f} TTV, and **₹{kpis['merchant_net_contribution']:,.0f}** net contribution "
            f"after ₹{kpis['total_payment_cost']:,.0f} payment costs and ₹{kpis['total_discount_cost']:,.0f} discounts."
        )
        if top_opp:
            summary += f"\n\n**Top AI Opportunity:** {top_opp['title']} ({top_opp['expected_impact_range']})."
        if latest_exp and latest_exp.get("report"):
            summary += f"\n\n**Latest Experiment:** {latest_exp['name']} — {latest_exp['report']['conclusion_status'].replace('_', ' ').title()}."
        return summary


class GeminiCopilotProvider(CopilotProvider):
    """Optional Gemini API explanation wrapper (only formats precomputed deterministic facts)."""

    provider_name = "gemini-api"

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def generate_response(self, question: str, context: Dict[str, Any]) -> str:
        prompt = (
            "You are the Paytm Merchant Mix AI Business Copilot. "
            "Explain the merchant's situation using ONLY the precomputed JSON metrics below. "
            "Do NOT invent any numbers, never equate GMV with net contribution, and clearly note when an experiment is inconclusive or synthetic.\n\n"
            f"METRICS JSON:\n{json.dumps(context, indent=2)}\n\n"
            f"MERCHANT QUESTION: {question}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"]


def _get_provider() -> CopilotProvider:
    settings = get_settings()
    if settings.copilot_provider == "gemini" and settings.gemini_api_key:
        return GeminiCopilotProvider(settings.gemini_api_key, settings.copilot_model)
    return LocalDeterministicCopilot()


def answer_copilot_question(db: DatabaseManager, req: CopilotRequest) -> CopilotResponse:
    dash = build_dashboard(db, req.merchant_id)
    opps = detect_opportunities(db, req.merchant_id)
    ml = run_conversion_ml(db, req.merchant_id)
    exps = list_experiments(db, merchant_id=req.merchant_id)

    if req.experiment_id:
        exps.sort(key=lambda e: 0 if e.experiment_id == req.experiment_id else 1)

    # Calculate 14-day conversion delta from daily trends
    trends = dash.daily_trends
    recent_delta_pp = 0.0
    if len(trends) >= 20:
        recent = trends[-14:]
        prior = trends[:-14]
        r_att = sum(t.attempts for t in recent)
        r_comp = sum(t.completed_orders for t in recent)
        p_att = sum(t.attempts for t in prior)
        p_comp = sum(t.completed_orders for t in prior)
        if r_att > 0 and p_att > 0:
            recent_delta_pp = round((r_comp / r_att - p_comp / p_att) * 100.0, 2)

    context: Dict[str, Any] = {
        "merchant_id": dash.merchant.merchant_id,
        "merchant_name": dash.merchant.name,
        "kpis": dash.kpis.model_dump(),
        "payment_methods": [m.model_dump() for m in dash.payment_method_metrics],
        "segments": [s.model_dump() for s in dash.segment_metrics],
        "top_failure_reason": dash.failure_reasons[0].model_dump() if dash.failure_reasons else None,
        "recent_14d_conversion_delta_pp": recent_delta_pp,
        "ml_drivers": [d.model_dump() for d in ml.top_conversion_drivers[:4]],
        "opportunities": [o.model_dump() for o in opps.opportunities[:4]],
        "experiments": [e.model_dump() for e in exps[:3]],
    }

    provider = _get_provider()
    used_name = provider.provider_name
    try:
        answer = provider.generate_response(req.question, context)
    except Exception:
        fallback = LocalDeterministicCopilot()
        answer = fallback.generate_response(req.question, context)
        used_name = f"{fallback.provider_name} (fallback)"

    key_numbers = [
        {"label": "Checkout Conversion", "value": f"{dash.kpis.checkout_conversion_rate}%"},
        {"label": "Net Contribution", "value": f"₹{dash.kpis.merchant_net_contribution:,.0f}"},
        {"label": "14d Conv. Shift", "value": f"{recent_delta_pp:+.2f} pp"},
        {"label": "Detected Opportunities", "value": str(len(opps.opportunities))},
    ]

    suggested_actions: List[str] = []
    if opps.opportunities:
        suggested_actions.append(f"Simulate '{opps.opportunities[0].title}' in Scenario Simulator")
        suggested_actions.append("Launch a seeded A/B experiment to verify causal uplift")
    if exps and exps[0].report:
        suggested_actions.append(f"Review Impact Report for '{exps[0].name}'")

    followups = [
        "Why is my checkout conversion declining?",
        "Which payment method has the highest success rate?",
        "What is my most promising experiment?",
        "Which customer segment should I investigate?",
        "Explain my experiment results in simple language.",
    ]

    return CopilotResponse(
        merchant_id=req.merchant_id,
        provider_used=used_name,
        answer=answer,
        key_numbers=key_numbers,
        suggested_actions=suggested_actions,
        suggested_followups=followups,
    )
