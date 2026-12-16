"""Explainable ML conversion prediction & driver attribution service using scikit-learn."""

from __future__ import annotations

from typing import Dict, List
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from backend.data.database import DatabaseManager
from backend.data.generator import compute_transaction_contribution
from backend.models.schemas import (
    FeatureImportanceItem,
    MLInsightsResponse,
    SegmentPredictionItem,
)


def _friendly_feature_label(raw_name: str) -> str:
    mapping = {
        "payment_method": "Payment Method",
        "device_type": "Checkout Device",
        "customer_segment": "Customer Segment",
        "offer_applied": "Offer / Discount",
        "transaction_amount": "Order Amount (INR)",
        "is_high_ticket": "High-Ticket Order (>= ₹15,000)",
        "hour_of_day": "Checkout Hour of Day",
        "is_recent_14d": "Recent 14-Day Window",
    }
    return mapping.get(raw_name, raw_name.replace("_", " ").title())


def run_conversion_ml(db: DatabaseManager, merchant_id: str) -> MLInsightsResponse:
    """Train interpretable Logistic Regression baseline + Gradient Boosted Trees on merchant rows."""
    merchant = db.fetch_merchant(merchant_id)
    if not merchant:
        raise ValueError(f"Merchant '{merchant_id}' not found")

    rows = db.fetch_transactions(merchant_id=merchant_id)
    if len(rows) < 100:
        raise ValueError(f"Insufficient transaction rows for ML training ({len(rows)} found)")

    df = pd.DataFrame(rows)
    df["is_high_ticket"] = (df["transaction_amount"] >= 15000.0).astype(int)
    df["hour_of_day"] = pd.to_datetime(df["timestamp"]).dt.hour
    max_ts = pd.to_datetime(df["timestamp"]).max()
    df["is_recent_14d"] = (pd.to_datetime(df["timestamp"]) >= (max_ts - pd.Timedelta(days=14))).astype(int)

    margin = float(merchant["gross_margin_rate"])
    refund_fee = float(merchant["refund_processing_fee"])
    df["net_contribution"] = [
        compute_transaction_contribution(
            float(amt), int(comp), str(ref), float(disc), float(cost), margin, refund_fee
        )
        for amt, comp, ref, disc, cost in zip(
            df["transaction_amount"],
            df["order_completed"],
            df["refund_status"],
            df["discount_amount"],
            df["applicable_payment_cost"],
        )
    ]

    cat_cols = ["payment_method", "device_type", "customer_segment", "offer_applied"]
    num_cols = ["transaction_amount", "is_high_ticket", "hour_of_day", "is_recent_14d"]
    feature_cols = cat_cols + num_cols

    X = df[feature_cols]
    y = df["order_completed"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=20261215, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
            ("num", StandardScaler(), num_cols),
        ]
    )

    lr_pipe = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("clf", LogisticRegression(max_iter=1000, random_state=20261215)),
        ]
    )
    gb_pipe = Pipeline(
        steps=[
            ("prep", preprocessor),
            (
                "clf",
                HistGradientBoostingClassifier(
                    max_depth=5, max_iter=120, learning_rate=0.08, random_state=20261215
                ),
            ),
        ]
    )

    lr_pipe.fit(X_train, y_train)
    gb_pipe.fit(X_train, y_train)

    lr_probs = lr_pipe.predict_proba(X_test)[:, 1]
    gb_probs = gb_pipe.predict_proba(X_test)[:, 1]

    lr_auc = float(roc_auc_score(y_test, lr_probs))
    gb_auc = float(roc_auc_score(y_test, gb_probs))
    lr_acc = float(accuracy_score(y_test, (lr_probs >= 0.5).astype(int)))
    gb_acc = float(accuracy_score(y_test, (gb_probs >= 0.5).astype(int)))

    # Permutation importance on raw input columns of test split
    perm = permutation_importance(
        gb_pipe, X_test, y_test, n_repeats=5, random_state=20261215, scoring="roc_auc"
    )

    # Extract directional hints from logistic coefficients for numeric/binary features
    lr_coef = lr_pipe.named_steps["clf"].coef_[0]
    ohe_names = lr_pipe.named_steps["prep"].named_transformers_["cat"].get_feature_names_out(cat_cols)
    all_transformed_names = list(ohe_names) + num_cols
    coef_map: Dict[str, float] = dict(zip(all_transformed_names, lr_coef))

    drivers: List[FeatureImportanceItem] = []
    total_imp = float(np.sum(np.maximum(0.0, perm.importances_mean))) or 1.0
    for idx, col in enumerate(feature_cols):
        imp_val = max(0.0, float(perm.importances_mean[idx]))
        if col in num_cols:
            c = coef_map.get(col, 0.0)
            direction = "positive" if c > 0.05 else ("negative" if c < -0.05 else "mixed")
        else:
            direction = "mixed"
        drivers.append(
            FeatureImportanceItem(
                feature=col,
                label=_friendly_feature_label(col),
                importance=round((imp_val / total_imp) * 100.0, 2),
                direction=direction,  # type: ignore[arg-type]
            )
        )
    drivers.sort(key=lambda x: x.importance, reverse=True)

    # Segment-level predicted vs observed conversion
    df["pred_conv"] = gb_pipe.predict_proba(X)[:, 1]
    seg_preds: List[SegmentPredictionItem] = []
    for seg, grp in df.groupby("customer_segment"):
        comp_grp = grp[grp["order_completed"] == 1]
        seg_preds.append(
            SegmentPredictionItem(
                segment=str(seg),
                attempts=int(len(grp)),
                observed_conversion_rate=round(float(grp["order_completed"].mean()) * 100.0, 2),
                predicted_conversion_rate=round(float(grp["pred_conv"].mean()) * 100.0, 2),
                avg_order_value=round(float(comp_grp["transaction_amount"].mean()) if not comp_grp.empty else 0.0, 2),
                avg_net_contribution=round(float(grp["net_contribution"].mean()), 2),
            )
        )
    seg_preds.sort(key=lambda x: x.attempts, reverse=True)

    notes = [
        f"Trained Logistic Regression baseline (ROC-AUC {lr_auc:.3f}) and HistGradientBoostingClassifier (ROC-AUC {gb_auc:.3f}) on {len(df):,} SYNTHETIC checkout attempts.",
        "Feature importance computed via held-out permutation importance on ROC-AUC (no black-box claims).",
        "Observational ML associations guide experiment hypotheses; causality is verified only via randomized controlled experiments.",
    ]

    return MLInsightsResponse(
        merchant_id=merchant_id,
        logistic_auc=round(lr_auc, 3),
        gb_auc=round(gb_auc, 3),
        logistic_accuracy=round(lr_acc * 100.0, 2),
        gb_accuracy=round(gb_acc * 100.0, 2),
        sample_size=int(len(df)),
        top_conversion_drivers=drivers,
        segment_predictions=seg_preds,
        model_notes=notes,
    )
