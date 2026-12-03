"""
AdaptiveMind - FAST Prediction Validation
------------------------------------------
Fast hold-out validation for the Random Forest predictor versus
the conservative trend baseline.

Unlike the previous walk-forward version, this trains the Random
Forest ONCE on the first part of the historical data and evaluates
on the remaining unseen samples. This is much faster and is suitable
for a quick research comparison.

Outputs:
- prediction_model_comparison.csv
- prediction_backtest.csv
- prediction_model_comparison.png

Run:
    python prediction_validation.py
"""

import csv
import os

DATA_FILE = "data.csv"
BACKTEST_FILE = "prediction_backtest.csv"
SUMMARY_FILE = "prediction_model_comparison.csv"
PLOT_FILE = "prediction_model_comparison.png"

LAGS = 8
MIN_ROWS = 30
TRAIN_RATIO = 0.70

CPU_WEIGHT = 0.45
MEMORY_WEIGHT = 0.55


def clamp(x, low=0.0, high=100.0):
    return max(low, min(high, float(x)))


def calculate_risk(cpu, memory):
    return clamp(cpu * CPU_WEIGHT + memory * MEMORY_WEIGHT)


def weighted_trend(values):
    if len(values) < 2:
        return 0.0

    changes = [
        values[i] - values[i - 1]
        for i in range(1, len(values))
    ]

    weights = list(range(1, len(changes) + 1))
    return sum(c * w for c, w in zip(changes, weights)) / sum(weights)


def trend_predict(values):
    recent = values[-LAGS:]

    if not recent:
        return 0.0

    weights = list(range(1, len(recent) + 1))
    average = sum(v * w for v, w in zip(recent, weights)) / sum(weights)
    trend = weighted_trend(recent)

    prediction = (
        average * 0.80
        + (recent[-1] + trend * 0.20) * 0.20
    )

    low = min(recent)
    high = max(recent)
    margin = max(2.0, (high - low) * 0.20)

    return clamp(
        prediction,
        max(0, low - margin),
        min(100, high + margin)
    )


def read_data():
    rows = []

    if not os.path.exists(DATA_FILE):
        return rows

    with open(DATA_FILE, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            try:
                cpu = clamp(float(row.get("cpu", 0)))
                memory = clamp(float(row.get("memory", 0)))
            except (TypeError, ValueError):
                continue

            rows.append({
                "timestamp": row.get("timestamp", ""),
                "cpu": cpu,
                "memory": memory,
                "risk": calculate_risk(cpu, memory),
                "workload": row.get("workload", "UNKNOWN")
            })

    return rows


def build_features(history):
    if len(history) < LAGS:
        return None

    recent = history[-LAGS:]

    cpu = [r["cpu"] for r in recent]
    memory = [r["memory"] for r in recent]
    risks = [r["risk"] for r in recent]

    features = cpu + memory + risks

    features += [
        weighted_trend(cpu),
        weighted_trend(memory),
        weighted_trend(risks),
        cpu[-1],
        memory[-1],
        risks[-1]
    ]

    short = min(3, len(recent))

    features += [
        sum(cpu[-short:]) / short,
        sum(memory[-short:]) / short,
        sum(risks[-short:]) / short
    ]

    return features


def train_random_forest(train_rows):
    try:
        from sklearn.ensemble import RandomForestRegressor
    except ImportError:
        print("ERROR: scikit-learn is not installed.")
        print("Run: pip install scikit-learn")
        return None

    X = []
    y_cpu = []
    y_memory = []

    for i in range(LAGS, len(train_rows)):
        features = build_features(train_rows[:i])

        if features is None:
            continue

        X.append(features)
        y_cpu.append(train_rows[i]["cpu"])
        y_memory.append(train_rows[i]["memory"])

    if len(X) < 10:
        return None

    cpu_model = RandomForestRegressor(
        n_estimators=150,
        max_depth=8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    memory_model = RandomForestRegressor(
        n_estimators=150,
        max_depth=8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )

    cpu_model.fit(X, y_cpu)
    memory_model.fit(X, y_memory)

    return cpu_model, memory_model


def rf_predict(history, models):
    features = build_features(history)

    if features is None or models is None:
        return None

    cpu_model, memory_model = models

    cpu = float(cpu_model.predict([features])[0])
    memory = float(memory_model.predict([features])[0])

    # Conservative bounds based only on the most recent real history.
    recent = history[-LAGS:]

    recent_cpu = [r["cpu"] for r in recent]
    recent_memory = [r["memory"] for r in recent]

    cpu_margin = max(3.0, (max(recent_cpu) - min(recent_cpu)) * 0.35)
    memory_margin = max(
        3.0,
        (max(recent_memory) - min(recent_memory)) * 0.35
    )

    cpu = clamp(
        cpu,
        max(0, min(recent_cpu) - cpu_margin),
        min(100, max(recent_cpu) + cpu_margin)
    )

    memory = clamp(
        memory,
        max(0, min(recent_memory) - memory_margin),
        min(100, max(recent_memory) + memory_margin)
    )

    return cpu, memory


def mean(values):
    return sum(values) / len(values) if values else 0.0


def save_results(results):
    if not results:
        return

    with open(BACKTEST_FILE, "w", newline="", encoding="utf-8") as f:
        fields = list(results[0].keys())
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)


def create_summary(results):
    trend_cpu = mean([r["trend_cpu_error"] for r in results])
    trend_memory = mean([r["trend_memory_error"] for r in results])
    trend_risk = mean([r["trend_risk_error"] for r in results])

    rf_cpu = mean([r["rf_cpu_error"] for r in results])
    rf_memory = mean([r["rf_memory_error"] for r in results])
    rf_risk = mean([r["rf_risk_error"] for r in results])

    summary = [
        {
            "Model": "Trend Baseline",
            "Evaluated Samples": len(results),
            "CPU MAE": trend_cpu,
            "Memory MAE": trend_memory,
            "Risk MAE": trend_risk,
            "Derived Risk Prediction Score": max(0, 100 - trend_risk)
        },
        {
            "Model": "Random Forest",
            "Evaluated Samples": len(results),
            "CPU MAE": rf_cpu,
            "Memory MAE": rf_memory,
            "Risk MAE": rf_risk,
            "Derived Risk Prediction Score": max(0, 100 - rf_risk)
        }
    ]

    with open(SUMMARY_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)

    return summary


def create_graph(results):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not available; graph skipped.")
        return

    actual = [r["actual_risk"] for r in results]
    trend = [r["trend_risk"] for r in results]
    rf = [r["rf_risk"] for r in results]

    plt.figure(figsize=(12, 6))
    plt.plot(actual, label="Actual Risk")
    plt.plot(trend, label="Trend Baseline")
    plt.plot(rf, label="Random Forest")
    plt.xlabel("Unseen Test Sample")
    plt.ylabel("Adaptive Risk")
    plt.title("AdaptiveMind - Prediction Model Validation")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOT_FILE, dpi=160)
    plt.close()


def main():
    rows = read_data()

    print("\n" + "=" * 64)
    print("ADAPTIVEMIND - FAST PREDICTION VALIDATION")
    print("=" * 64)

    print(f"Available data rows: {len(rows)}")

    if len(rows) < MIN_ROWS:
        print(
            f"Need at least {MIN_ROWS} rows. "
            f"Run monitor.py longer and try again."
        )
        return

    split = int(len(rows) * TRAIN_RATIO)

    # Ensure enough training history and at least a few test samples.
    split = max(split, MIN_ROWS)
    split = min(split, len(rows) - 5)

    train_rows = rows[:split]
    test_rows = rows[split:]

    print(f"Training rows:       {len(train_rows)}")
    print(f"Unseen test rows:    {len(test_rows)}")
    print("\nTraining Random Forest ONCE...")

    models = train_random_forest(train_rows)

    if models is None:
        print("Could not train Random Forest.")
        return

    print("Random Forest trained.")
    print("Testing on unseen chronological samples...\n")

    results = []

    # Each test prediction uses only data available before that test point.
    # The model itself is fixed after training for this FAST validation.
    for index, actual in enumerate(test_rows):
        history = rows[:split + index]

        trend_cpu = trend_predict([r["cpu"] for r in history])
        trend_memory = trend_predict([r["memory"] for r in history])
        trend_risk = calculate_risk(trend_cpu, trend_memory)

        rf_result = rf_predict(history, models)

        if rf_result is None:
            continue

        rf_cpu, rf_memory = rf_result
        rf_risk = calculate_risk(rf_cpu, rf_memory)

        results.append({
            "timestamp": actual["timestamp"],
            "actual_cpu": actual["cpu"],
            "actual_memory": actual["memory"],
            "actual_risk": actual["risk"],

            "trend_cpu": round(trend_cpu, 2),
            "trend_memory": round(trend_memory, 2),
            "trend_risk": round(trend_risk, 2),

            "rf_cpu": round(rf_cpu, 2),
            "rf_memory": round(rf_memory, 2),
            "rf_risk": round(rf_risk, 2),

            "trend_cpu_error": round(abs(trend_cpu - actual["cpu"]), 4),
            "trend_memory_error": round(abs(trend_memory - actual["memory"]), 4),
            "trend_risk_error": round(abs(trend_risk - actual["risk"]), 4),

            "rf_cpu_error": round(abs(rf_cpu - actual["cpu"]), 4),
            "rf_memory_error": round(abs(rf_memory - actual["memory"]), 4),
            "rf_risk_error": round(abs(rf_risk - actual["risk"]), 4)
        })

    if not results:
        print("No test results generated.")
        return

    summary = create_summary(results)
    save_results(results)
    create_graph(results)

    print("=" * 64)
    print("RESULTS")
    print("=" * 64)
    print(
        f"{'Model':<20}"
        f"{'CPU MAE':>12}"
        f"{'Memory MAE':>14}"
        f"{'Risk MAE':>12}"
    )
    print("-" * 64)

    for row in summary:
        print(
            f"{row['Model']:<20}"
            f"{row['CPU MAE']:>12.2f}"
            f"{row['Memory MAE']:>14.2f}"
            f"{row['Risk MAE']:>12.2f}"
        )

    trend_risk = summary[0]["Risk MAE"]
    rf_risk = summary[1]["Risk MAE"]

    if trend_risk:
        improvement = ((trend_risk - rf_risk) / trend_risk) * 100
    else:
        improvement = 0.0

    print("\nDerived Risk Prediction Score:")
    print(f"Trend Baseline : {summary[0]['Derived Risk Prediction Score']:.2f}%")
    print(f"Random Forest  : {summary[1]['Derived Risk Prediction Score']:.2f}%")
    print(f"\nRF risk-error change: {improvement:+.2f}%")

    if improvement > 0:
        print("Winner: Random Forest")
    elif improvement < 0:
        print("Winner: Trend Baseline")
    else:
        print("Result: Tie")

    print("\nCreated:")
    print(f"  {BACKTEST_FILE}")
    print(f"  {SUMMARY_FILE}")
    print(f"  {PLOT_FILE}")

    print("\nNote: Risk MAE is the primary error metric.")
    print("The derived risk score is NOT conventional classification accuracy.")
    print("=" * 64)


if __name__ == "__main__":
    main()
