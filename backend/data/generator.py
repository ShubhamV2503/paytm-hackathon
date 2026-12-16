"""Deterministic synthetic transaction generator for Paytm Merchant Mix Experiment Engine.

All generated records are explicitly marked SYNTHETIC (`is_synthetic = 1`, `SYNTH_TXN_*`).
No real Paytm merchant or customer data is used.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Tuple
import numpy as np

from backend.data.database import DatabaseManager


MERCHANT_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "merchant_id": "merch_elec_mumbai",
        "name": "Apex Electronics Mumbai",
        "category": "electronics",
        "city": "Mumbai",
        "gross_margin_rate": 0.18,
        "refund_processing_fee": 220.0,
        "description": (
            "Consumer electronics retailer in Mumbai selling smartphones, laptops, "
            "4K TVs, and audio accessories across web and mobile apps."
        ),
        "is_synthetic": 1,
    },
    {
        "merchant_id": "merch_fashion_blore",
        "name": "Verve Apparel & Lifestyle",
        "category": "fashion",
        "city": "Bengaluru",
        "gross_margin_rate": 0.42,
        "refund_processing_fee": 140.0,
        "description": (
            "Omnichannel fashion and footwear brand with frequent seasonal discounts, "
            "high UPI adoption, and elevated size-return rates."
        ),
        "is_synthetic": 1,
    },
    {
        "merchant_id": "merch_grocery_delhi",
        "name": "FreshBasket Daily Grocery",
        "category": "grocery",
        "city": "Delhi NCR",
        "gross_margin_rate": 0.22,
        "refund_processing_fee": 45.0,
        "description": (
            "High-frequency daily grocery and household essentials merchant driven by "
            "low-ticket repeat UPI orders and tight unit economics."
        ),
        "is_synthetic": 1,
    },
]

PAYMENT_METHODS = ["UPI", "Credit Card", "Debit Card", "Eligible EMI", "Other"]
DEVICES = ["android_app", "ios_app", "mobile_web", "desktop_web"]
SEGMENTS = [
    "High-Value Shoppers",
    "Price-Sensitive",
    "Returning Loyalists",
    "New Visitors",
    "EMI-Eligible Professionals",
]
FAILURE_REASONS = [
    "checkout_abandoned",
    "otp_timeout",
    "bank_gateway_timeout",
    "card_limit_exceeded",
    "insufficient_funds",
    "upi_collect_expired",
    "user_cancelled",
]


def _compute_payment_cost(method: str, amount: float, offer: str) -> float:
    """Realistic blended payment gateway / subvention cost in INR."""
    if method == "UPI":
        # Low MDR / zero-to-low merchant fee with small platform handling cost
        return round(min(28.0, max(1.5, amount * 0.0032)), 2)
    if method == "Debit Card":
        rate = 0.0085 if amount <= 2000 else 0.0115
        return round(amount * rate, 2)
    if method == "Credit Card":
        return round(amount * 0.0205, 2)
    if method == "Eligible EMI":
        # Subvention higher when zero-cost EMI offer is active
        subvention_rate = 0.031 if offer == "zero_cost_emi_subvention" else 0.0175
        return round(amount * subvention_rate, 2)
    # Other (Netbanking / Wallets / BNPL)
    return round(amount * 0.0165, 2)


def _generate_merchant_rows(
    rng: np.random.Generator,
    merchant: Dict[str, Any],
    count: int,
    start_idx: int,
    end_date: datetime,
) -> List[Dict[str, Any]]:
    category = merchant["category"]
    merchant_id = merchant["merchant_id"]
    rows: List[Dict[str, Any]] = []

    if category == "electronics":
        seg_probs = [0.24, 0.22, 0.22, 0.14, 0.18]
        dev_probs = [0.34, 0.16, 0.30, 0.20]
    elif category == "fashion":
        seg_probs = [0.16, 0.28, 0.24, 0.24, 0.08]
        dev_probs = [0.40, 0.20, 0.28, 0.12]
    else:  # grocery
        seg_probs = [0.10, 0.30, 0.38, 0.18, 0.04]
        dev_probs = [0.54, 0.18, 0.20, 0.08]

    for i in range(count):
        txn_num = start_idx + i
        day_offset = int(rng.integers(0, 60))
        # Recent 14 days get slight volume shift; weekends get higher traffic
        ts_base = end_date - timedelta(days=day_offset)
        hour = int(rng.choice(np.arange(8, 24), p=_hour_weights()))
        minute = int(rng.integers(0, 60))
        second = int(rng.integers(0, 60))
        ts = ts_base.replace(hour=hour, minute=minute, second=second, microsecond=0)
        is_recent_14d = day_offset < 14

        segment = str(rng.choice(SEGMENTS, p=seg_probs))
        device = str(rng.choice(DEVICES, p=dev_probs))

        # Transaction amount by category & segment
        if category == "electronics":
            if segment in ("High-Value Shoppers", "EMI-Eligible Professionals"):
                # Mix of flagship phones/laptops/TVs (16k-72k) and mid-range (7k-18k)
                if rng.random() < 0.72:
                    amount = float(rng.normal(34500, 11500))
                else:
                    amount = float(rng.normal(11500, 3200))
                amount = float(np.clip(amount, 2499.0, 95000.0))
            else:
                if rng.random() < 0.42:
                    amount = float(rng.normal(22500, 7500))
                else:
                    amount = float(rng.normal(5200, 2600))
                amount = float(np.clip(amount, 999.0, 65000.0))
        elif category == "fashion":
            base = 3850 if segment == "High-Value Shoppers" else 2250
            amount = float(np.clip(rng.gamma(shape=2.6, scale=base / 2.6), 499.0, 14500.0))
        else:  # grocery
            base = 1450 if segment in ("High-Value Shoppers", "Returning Loyalists") else 820
            amount = float(np.clip(rng.gamma(shape=2.2, scale=base / 2.2), 180.0, 4800.0))

        amount = round(amount, 2)

        # Payment method selection correlated with amount, category, and segment
        if category == "electronics":
            if amount >= 15000:
                m_probs = [0.24, 0.34, 0.21, 0.13, 0.08]
            else:
                m_probs = [0.46, 0.22, 0.19, 0.03, 0.10]
        elif category == "fashion":
            m_probs = [0.48, 0.21, 0.16, 0.03, 0.12]
        else:  # grocery
            if amount >= 3000:
                m_probs = [0.58, 0.18, 0.14, 0.02, 0.08]
            else:
                m_probs = [0.67, 0.12, 0.14, 0.0, 0.07]

        # Normalize & sample
        m_arr = np.array(m_probs, dtype=float)
        m_arr /= m_arr.sum()
        method = str(rng.choice(PAYMENT_METHODS, p=m_arr))

        # Offer selection
        offer = "none"
        discount = 0.0
        if category == "electronics":
            if method == "Eligible EMI" and amount >= 15000 and rng.random() < 0.45:
                offer = "zero_cost_emi_subvention"
                discount = round(amount * 0.015, 2)
            elif segment == "Returning Loyalists" and rng.random() < 0.36:
                offer = "festive_flat_500"
                discount = 500.0 if amount >= 5000 else 150.0
            elif segment == "Price-Sensitive" and rng.random() < 0.32:
                offer = "instant_discount_5pct"
                discount = round(min(2000.0, amount * 0.05), 2)
        elif category == "fashion":
            if segment in ("Price-Sensitive", "New Visitors") and rng.random() < 0.42:
                offer = "instant_discount_5pct"
                discount = round(min(600.0, amount * 0.05), 2)
            elif method == "UPI" and rng.random() < 0.18:
                offer = "upi_cashback_50"
                discount = 50.0
        else:
            if method == "UPI" and rng.random() < 0.16 and amount >= 600:
                offer = "upi_cashback_50"
                discount = 50.0
            elif segment == "New Visitors" and rng.random() < 0.22:
                offer = "instant_discount_5pct"
                discount = round(min(150.0, amount * 0.05), 2)

        # Conversion / payment success probability (realistic multi-factor model)
        logit = 0.85
        if category == "electronics":
            logit = 0.72
            if method == "UPI":
                logit += 0.55 if amount < 15000 else 0.15
            elif method == "Credit Card":
                logit += 0.22 if amount < 15000 else -0.35
            elif method == "Debit Card":
                logit -= 0.45 if amount >= 15000 else -0.10
            elif method == "Eligible EMI":
                logit += 0.52 if amount >= 15000 else -0.15
            else:
                logit -= 0.32

            # High-value friction on mobile web (recent 3DS / affordability dropoff)
            if amount >= 15000 and method in ("Credit Card", "Debit Card"):
                logit -= 0.38
            if device == "mobile_web":
                logit -= 0.30
                if is_recent_14d:
                    # Realistic recent conversion decline on mobile_web in last 14 days!
                    logit -= 0.38
            elif device in ("android_app", "ios_app"):
                logit += 0.22

            # Offer elasticity differs by segment!
            if offer != "none":
                if segment == "Price-Sensitive":
                    logit += 0.34
                elif segment == "Returning Loyalists":
                    logit += 0.08  # Very low incremental lift on loyalists -> margin erosion!
                else:
                    logit += 0.18

        elif category == "fashion":
            logit = 1.05
            if method == "UPI":
                logit += 0.45
            elif method == "Credit Card":
                logit += 0.18
            elif method == "Debit Card":
                logit -= 0.18
            elif method == "Eligible EMI":
                logit += 0.10
            else:
                logit -= 0.48
            if device == "mobile_web":
                logit -= 0.24
            if offer != "none":
                logit += 0.25 if segment in ("Price-Sensitive", "New Visitors") else 0.10

        else:  # grocery
            logit = 1.45
            if method == "UPI":
                logit += 0.58
            elif method == "Credit Card":
                logit += 0.05
            elif method == "Debit Card":
                logit -= 0.55
            else:
                logit -= 0.40
            if device == "mobile_web":
                logit -= 0.22
            if offer != "none":
                logit += 0.15

        if segment == "Returning Loyalists":
            logit += 0.32
        elif segment == "New Visitors":
            logit -= 0.28

        prob_success = float(1.0 / (1.0 + np.exp(-logit)))
        payment_success = int(rng.random() < prob_success)

        # Occasional post-auth cancel (~1.5% on electronics/fashion, ~0.8% grocery)
        post_auth_drop = 0.015 if category != "grocery" else 0.008
        order_completed = int(payment_success == 1 and rng.random() >= post_auth_drop)

        failure_reason = None
        if payment_success == 0:
            if method in ("Credit Card", "Debit Card") and amount >= 15000:
                r_probs = [0.32, 0.24, 0.10, 0.20, 0.06, 0.0, 0.08]
            elif method == "UPI":
                r_probs = [0.22, 0.02, 0.16, 0.0, 0.14, 0.34, 0.12]
            elif method == "Eligible EMI":
                r_probs = [0.28, 0.18, 0.14, 0.18, 0.08, 0.0, 0.14]
            else:
                r_probs = [0.30, 0.14, 0.30, 0.04, 0.08, 0.0, 0.14]
            r_arr = np.array(r_probs, dtype=float)
            r_arr /= r_arr.sum()
            failure_reason = str(rng.choice(FAILURE_REASONS, p=r_arr))
        elif order_completed == 0:
            failure_reason = "user_cancelled"

        # Refunds on completed orders
        refund_status = "none"
        if order_completed == 1:
            if category == "electronics":
                base_refund = 0.038 if method == "Eligible EMI" else 0.052
                if offer != "none":
                    base_refund += 0.018
            elif category == "fashion":
                base_refund = 0.075
                if offer != "none" and segment in ("Price-Sensitive", "New Visitors"):
                    base_refund += 0.068  # Discount-driven impulse orders refund much more!
            else:
                base_refund = 0.018

            roll = rng.random()
            if roll < base_refund * 0.72:
                refund_status = "refunded"
            elif roll < base_refund:
                refund_status = "partial_refund"

        payment_cost = _compute_payment_cost(method, amount, offer) if payment_success == 1 else 0.0
        if order_completed == 0:
            discount = 0.0

        cust_num = int(rng.integers(1, 2200 if category != "grocery" else 1600))
        rows.append(
            {
                "transaction_id": f"SYNTH_TXN_{txn_num:06d}",
                "merchant_id": merchant_id,
                "customer_id": f"SYNTH_CUST_{category[:3].upper()}_{cust_num:04d}",
                "timestamp": ts.isoformat(),
                "merchant_category": category,
                "payment_method": method,
                "transaction_amount": amount,
                "checkout_attempted": 1,
                "payment_success": payment_success,
                "payment_failure_reason": failure_reason,
                "customer_segment": segment,
                "offer_applied": offer,
                "discount_amount": discount,
                "applicable_payment_cost": payment_cost,
                "refund_status": refund_status,
                "order_completed": order_completed,
                "device_type": device,
                "experiment_group": "unassigned",
                "is_synthetic": 1,
            }
        )
    return rows


def _hour_weights() -> np.ndarray:
    # Hours 8..23 (16 hours) with lunch and evening peaks
    weights = np.array(
        [0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.07, 0.06, 0.06, 0.07, 0.08, 0.09, 0.09, 0.07, 0.05, 0.03],
        dtype=float,
    )
    return weights / weights.sum()


def compute_transaction_contribution(
    transaction_amount: float,
    order_completed: int,
    refund_status: str,
    discount_amount: float,
    applicable_payment_cost: float,
    gross_margin_rate: float,
    refund_processing_fee: float,
) -> float:
    """Deterministic unit contribution calculation. Never equates GMV to profit."""
    if order_completed != 1:
        return 0.0
    if refund_status == "none":
        return round(
            (transaction_amount * gross_margin_rate) - discount_amount - applicable_payment_cost,
            2,
        )
    if refund_status == "partial_refund":
        return round(
            (transaction_amount * 0.5 * gross_margin_rate)
            - (0.5 * discount_amount)
            - applicable_payment_cost
            - refund_processing_fee,
            2,
        )
    # Full refund: zero retained margin, merchant absorbs gateway cost + refund handling fee
    return round(-applicable_payment_cost - refund_processing_fee, 2)


def generate_synthetic_dataset(seed: int = 20261215) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Generate all 3 synthetic merchant profiles and >= 12,900 synthetic transactions."""
    rng = np.random.default_rng(seed)
    end_date = datetime(2026, 12, 15, 21, 0, 0, tzinfo=timezone.utc)

    counts = {
        "merch_elec_mumbai": 4800,
        "merch_fashion_blore": 3900,
        "merch_grocery_delhi": 4200,
    }
    all_rows: List[Dict[str, Any]] = []
    idx = 1
    for m in MERCHANT_DEFINITIONS:
        cnt = counts[m["merchant_id"]]
        rows = _generate_merchant_rows(rng, m, cnt, idx, end_date)
        all_rows.extend(rows)
        idx += cnt

    return MERCHANT_DEFINITIONS, all_rows


def seed_database(db: DatabaseManager, seed: int = 20261215, force: bool = False) -> int:
    """Populate SQLite database with synthetic merchants, transactions, and a baseline experiment."""
    if db.has_data() and not force:
        return 0
    if force:
        db.clear_all_data()

    merchants, rows = generate_synthetic_dataset(seed=seed)
    db.insert_merchants(merchants)
    db.insert_transactions(rows)
    return len(rows)
