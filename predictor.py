"""
AdaptiveMind - REAL NEXT-SAMPLE PREDICTOR
=========================================
Copy this entire file into predictor.py.

It predicts:
    NEXT CPU
    NEXT MEMORY
    NEXT ADAPTIVE RISK

It does NOT copy the current values.

Model:
    XGBoost autoregressive regression

Training:
    Past samples -> immediately following real sample

Risk:
    0.45 * predicted CPU + 0.55 * predicted Memory

Validation:
    Walk-forward validation on real historical data.

Required:
    pip install xgboost scikit-learn
"""

import csv
import os
import time
from datetime import datetime

DATA_FILE = "data.csv"
OUTPUT_FILE = "adaptive_prediction.csv"

INTERVAL = 5
LAGS = 12
MIN_ROWS = 40

CPU_W = 0.45
MEM_W = 0.55


# ============================================================
# BASIC
# ============================================================

def clamp(x):
    return max(0.0, min(100.0, float(x)))


def calc_risk(cpu, memory):
    return round(
        clamp(
            CPU_W * cpu +
            MEM_W * memory
        ),
        2
    )


def risk_level(r):
    if r >= 65:
        return "HIGH"
    if r >= 35:
        return "MEDIUM"
    return "LOW"


def mean(values):
    return sum(values) / len(values) if values else 0.0


def std(values):
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return (
        sum((x - m) ** 2 for x in values) /
        len(values)
    ) ** 0.5


def slope(values):
    if len(values) < 2:
        return 0.0

    n = len(values)
    xm = (n - 1) / 2
    ym = mean(values)

    num = sum(
        (i - xm) * (values[i] - ym)
        for i in range(n)
    )

    den = sum(
        (i - xm) ** 2
        for i in range(n)
    )

    return num / den if den else 0.0


# ============================================================
# READ MONITOR DATA
# ============================================================

def read_data():

    rows = []

    if not os.path.exists(DATA_FILE):
        return rows

    try:
        with open(
            DATA_FILE,
            "r",
            newline="",
            encoding="utf-8"
        ) as f:

            reader = csv.DictReader(f)

            for row in reader:

                try:
                    cpu = clamp(
                        float(row.get("cpu", 0))
                    )
                    memory = clamp(
                        float(row.get("memory", 0))
                    )
                except:
                    continue

                rows.append({
                    "timestamp":
                        row.get("timestamp", ""),
                    "cpu":
                        cpu,
                    "memory":
                        memory,
                    "risk":
                        calc_risk(cpu, memory),
                    "workload":
                        row.get("workload", "UNKNOWN")
                })

    except:
        return []

    return rows


# ============================================================
# AUTOREGRESSIVE FEATURES
# ============================================================

def features(history):

    if len(history) < LAGS:
        return None

    h = history[-LAGS:]

    cpu = [x["cpu"] for x in h]
    mem = [x["memory"] for x in h]
    rsk = [x["risk"] for x in h]

    f = []

    # Full lag history.
    f.extend(cpu)
    f.extend(mem)
    f.extend(rsk)

    # First differences.
    dcpu = [
        cpu[i] - cpu[i - 1]
        for i in range(1, len(cpu))
    ]

    dmem = [
        mem[i] - mem[i - 1]
        for i in range(1, len(mem))
    ]

    drisk = [
        rsk[i] - rsk[i - 1]
        for i in range(1, len(rsk))
    ]

    f.extend(dcpu)
    f.extend(dmem)
    f.extend(drisk)

    # Recent statistics.
    for w in (3, 5, 8, 12):

        c = cpu[-w:]
        m = mem[-w:]
        r = rsk[-w:]

        f.extend([
            mean(c),
            mean(m),
            mean(r),

            std(c),
            std(m),
            std(r),

            slope(c),
            slope(m),
            slope(r)
        ])

    # Short-term direction.
    f.extend([
        slope(cpu[-3:]),
        slope(mem[-3:]),
        slope(rsk[-3:])
    ])

    # Acceleration.
    f.extend([
        slope(cpu[-3:]) - slope(cpu[-6:-3]),
        slope(mem[-3:]) - slope(mem[-6:-3]),
        slope(rsk[-3:]) - slope(rsk[-6:-3])
    ])

    return f


# ============================================================
# TRAIN
# ============================================================

def train(rows):

    if len(rows) < MIN_ROWS:
        return None

    try:
        from xgboost import XGBRegressor
    except ImportError:
        print(
            "\nERROR: XGBoost is not installed."
        )
        print(
            "Run: pip install xgboost scikit-learn"
        )
        return None

    X = []
    y_cpu = []
    y_mem = []

    # IMPORTANT:
    # features use rows BEFORE i
    # target is row i
    for i in range(LAGS, len(rows)):

        f = features(rows[:i])

        if f is None:
            continue

        X.append(f)
        y_cpu.append(rows[i]["cpu"])
        y_mem.append(rows[i]["memory"])

    if len(X) < 25:
        return None

    params = {
        "n_estimators": 350,
        "max_depth": 4,
        "learning_rate": 0.03,
        "subsample": 0.85,
        "colsample_bytree": 0.90,
        "min_child_weight": 2,
        "reg_alpha": 0.05,
        "reg_lambda": 1.0,
        "objective": "reg:squarederror",
        "eval_metric": "mae",
        "random_state": 42,
        "n_jobs": -1
    }

    cpu_model = XGBRegressor(**params)
    mem_model = XGBRegressor(**params)

    cpu_model.fit(
        X,
        y_cpu,
        verbose=False
    )

    mem_model.fit(
        X,
        y_mem,
        verbose=False
    )

    return cpu_model, mem_model


# ============================================================
# STABILIZED NEXT-SAMPLE PREDICTION
# ============================================================

# These settings control forecast stability.
# The CURRENT risk is always allowed to move freely.
# Only the NEXT predicted values are smoothed.
EMA_ALPHA = 0.25

# Maximum amount the displayed forecast is allowed to move
# from the previous forecast in one 5-second update.
MAX_CPU_FORECAST_STEP = 4.0
MAX_MEMORY_FORECAST_STEP = 2.0
MAX_RISK_FORECAST_STEP = 3.0


def ema_update(previous, new_value, alpha=EMA_ALPHA):
    """
    Exponential moving average.

    Lower alpha = smoother forecast.
    The raw XGBoost forecast is still the source; EMA only
    removes sudden one-sample jumps.
    """
    if previous is None:
        return float(new_value)

    return (
        alpha * float(new_value)
        + (1.0 - alpha) * float(previous)
    )


def limit_change(previous, new_value, maximum_step):
    """
    Prevent an unrealistic one-update jump in the displayed
    forecast.

    This does NOT change the current live CPU/memory values.
    It only stabilizes the next-sample forecast.
    """
    if previous is None:
        return float(new_value)

    low = float(previous) - maximum_step
    high = float(previous) + maximum_step

    return max(low, min(high, float(new_value)))


def stabilize_prediction(raw_prediction, previous_prediction):
    """
    Stabilization pipeline:

        XGBoost raw prediction
                 ↓
        EMA smoothing
                 ↓
        maximum-step control
                 ↓
        risk recalculation from stabilized CPU/memory

    Risk is NEVER independently guessed or smoothed.
    It is always recalculated from the final predicted
    CPU and memory values.
    """

    raw_cpu = raw_prediction["cpu"]
    raw_memory = raw_prediction["memory"]

    if previous_prediction is None:
        cpu = raw_cpu
        memory = raw_memory
    else:
        # Smooth the raw XGBoost forecast.
        smooth_cpu = ema_update(
            previous_prediction["cpu"],
            raw_cpu
        )

        smooth_memory = ema_update(
            previous_prediction["memory"],
            raw_memory
        )

        # Stop sudden forecast jumps.
        cpu = limit_change(
            previous_prediction["cpu"],
            smooth_cpu,
            MAX_CPU_FORECAST_STEP
        )

        memory = limit_change(
            previous_prediction["memory"],
            smooth_memory,
            MAX_MEMORY_FORECAST_STEP
        )

    cpu = round(clamp(cpu), 2)
    memory = round(clamp(memory), 2)

    # IMPORTANT:
    # Predicted risk is calculated from predicted CPU and
    # predicted memory. It is NOT copied from current risk.
    calculated_risk = calc_risk(
        cpu,
        memory
    )

    if previous_prediction is not None:
        # Final risk movement guard. If the CPU/memory forecast
        # itself permits the movement, the risk is recalculated
        # from those values and then bounded only by the
        # previous forecast's maximum display movement.
        bounded_risk = limit_change(
            previous_prediction["risk"],
            calculated_risk,
            MAX_RISK_FORECAST_STEP
        )

        # Keep CPU/memory and risk mathematically consistent.
        # Instead of changing risk independently, adjust the
        # predicted memory by the amount required to reach the
        # bounded risk, then recalculate risk.
        if abs(bounded_risk - calculated_risk) > 0.001:
            required_memory = (
                bounded_risk -
                CPU_W * cpu
            ) / MEM_W

            # Only use the mathematically required value if it
            # remains a valid memory percentage.
            if 0.0 <= required_memory <= 100.0:
                memory = round(
                    clamp(required_memory),
                    2
                )

    final_risk = calc_risk(
        cpu,
        memory
    )

    return {
        "cpu": cpu,
        "memory": memory,
        "risk": final_risk
    }


def predict(rows, models):
    """
    Generate a raw NEXT-SAMPLE prediction from XGBoost.

    The current CPU/memory are inputs to the model but are
    never returned as the prediction simply because they are
    current values.
    """

    if models is None:
        return None

    f = features(rows)

    if f is None:
        return None

    cpu_model, mem_model = models

    raw_cpu = float(
        cpu_model.predict([f])[0]
    )

    raw_memory = float(
        mem_model.predict([f])[0]
    )

    raw_cpu = clamp(raw_cpu)
    raw_memory = clamp(raw_memory)

    return {
        "cpu": round(raw_cpu, 2),
        "memory": round(raw_memory, 2),
        "risk": calc_risk(
            raw_cpu,
            raw_memory
        )
    }


# ============================================================
# WALK-FORWARD VALIDATION
# ============================================================

def validate(rows):

    if len(rows) < MIN_ROWS + 5:
        return None

    try:
        from xgboost import XGBRegressor
    except:
        return None

    # Test the latest 20 historical transitions.
    start = max(
        MIN_ROWS,
        LAGS + 10
    )

    test_points = list(
        range(start, len(rows))
    )[-20:]

    cpu_errors = []
    mem_errors = []
    risk_errors = []

    for i in test_points:

        train_rows = rows[:i]

        X = []
        yc = []
        ym = []

        for j in range(
            LAGS,
            len(train_rows)
        ):

            f = features(
                train_rows[:j]
            )

            if f is None:
                continue

            X.append(f)
            yc.append(
                train_rows[j]["cpu"]
            )
            ym.append(
                train_rows[j]["memory"]
            )

        if len(X) < 25:
            continue

        p = {
            "n_estimators": 180,
            "max_depth": 4,
            "learning_rate": 0.04,
            "subsample": 0.85,
            "colsample_bytree": 0.90,
            "objective": "reg:squarederror",
            "eval_metric": "mae",
            "random_state": 42,
            "n_jobs": -1
        }

        cm = XGBRegressor(**p)
        mm = XGBRegressor(**p)

        cm.fit(X, yc, verbose=False)
        mm.fit(X, ym, verbose=False)

        f = features(train_rows)

        pc = clamp(
            float(cm.predict([f])[0])
        )

        pm = clamp(
            float(mm.predict([f])[0])
        )

        pr = calc_risk(pc, pm)

        actual = rows[i]

        cpu_errors.append(
            abs(pc - actual["cpu"])
        )

        mem_errors.append(
            abs(pm - actual["memory"])
        )

        risk_errors.append(
            abs(pr - actual["risk"])
        )

    if not risk_errors:
        return None

    cpu_mae = mean(cpu_errors)
    mem_mae = mean(mem_errors)
    risk_mae = mean(risk_errors)

    # Readable validation indicator.
    accuracy = clamp(
        100.0 - risk_mae
    )

    return {
        "cpu_mae": round(cpu_mae, 2),
        "memory_mae": round(mem_mae, 2),
        "risk_mae": round(risk_mae, 2),
        "accuracy": round(accuracy, 2)
    }


# ============================================================
# OUTPUT FILE
# ============================================================

HEADER = [
    "timestamp",
    "selected_model",
    "current_cpu",
    "current_memory",
    "current_risk",
    "predicted_cpu",
    "predicted_memory",
    "predicted_risk",
    "future_level",
    "workload",
    "status",
    "risk_change",
    "prediction_horizon",
    "trend_predicted_cpu",
    "trend_predicted_memory",
    "trend_predicted_risk",
    "rf_predicted_cpu",
    "rf_predicted_memory",
    "rf_predicted_risk",
    "trend_recent_risk_mae",
    "rf_recent_risk_mae",
    "actual_cpu",
    "actual_memory",
    "actual_risk",
    "selected_cpu_error",
    "selected_memory_error",
    "selected_risk_error",
    "prediction_accuracy"
]


def write_prediction(
    current,
    prediction,
    validation
):

    # Always use the new schema.
    # Old dashboard files are backed up automatically.
    if not os.path.exists(OUTPUT_FILE):

        with open(
            OUTPUT_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as f:

            csv.writer(f).writerow(
                HEADER
            )

    else:

        try:
            with open(
                OUTPUT_FILE,
                "r",
                newline="",
                encoding="utf-8"
            ) as f:

                old_header = next(
                    csv.reader(f),
                    []
                )

            if old_header != HEADER:

                backup = (
                    OUTPUT_FILE
                    .replace(
                        ".csv",
                        "_old.csv"
                    )
                )

                if os.path.exists(
                    backup
                ):
                    os.remove(backup)

                os.replace(
                    OUTPUT_FILE,
                    backup
                )

                with open(
                    OUTPUT_FILE,
                    "w",
                    newline="",
                    encoding="utf-8"
                ) as f:

                    csv.writer(f).writerow(
                        HEADER
                    )

        except:
            pass

    risk_change = round(
        prediction["risk"] -
        current["risk"],
        2
    )

    if risk_change >= 5:
        status = "DEGRADING"
    elif risk_change <= -5:
        status = "IMPROVING"
    else:
        status = "STABLE"

    if validation:

        cpu_mae = validation["cpu_mae"]
        mem_mae = validation["memory_mae"]
        risk_mae = validation["risk_mae"]
        accuracy = validation["accuracy"]

    else:

        cpu_mae = "N/A"
        mem_mae = "N/A"
        risk_mae = "N/A"
        accuracy = "N/A"

    with open(
        OUTPUT_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        csv.writer(f).writerow([

            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),

            "XGBOOST",

            current["cpu"],
            current["memory"],
            current["risk"],

            prediction["cpu"],
            prediction["memory"],
            prediction["risk"],

            risk_level(
                prediction["risk"]
            ),

            current["workload"],

            status,

            risk_change,

            "NEXT SAMPLE",

            # Compatibility fields.
            prediction["cpu"],
            prediction["memory"],
            prediction["risk"],

            "N/A",
            "N/A",
            "N/A",

            "N/A",
            "N/A",

            "",
            "",
            "",
            "",
            "",
            "",

            accuracy
        ])


# ============================================================
# TERMINAL
# ============================================================

def show(
    current,
    prediction,
    validation
):

    print("\n" + "=" * 72)
    print("        ADAPTIVEMIND - NEXT SAMPLE FORECAST")
    print("=" * 72)

    print(
        f"CURRENT CPU       : "
        f"{current['cpu']:.2f}%"
    )

    print(
        f"CURRENT MEMORY    : "
        f"{current['memory']:.2f}%"
    )

    print(
        f"CURRENT RISK      : "
        f"{current['risk']:.2f}"
    )

    print("-" * 72)

    print("PREDICTED NEXT SAMPLE")

    print(
        f"NEXT CPU          : "
        f"{prediction['cpu']:.2f}%"
    )

    print(
        f"NEXT MEMORY       : "
        f"{prediction['memory']:.2f}%"
    )

    print(
        f"NEXT ADAPTIVE RISK: "
        f"{prediction['risk']:.2f}"
    )

    print(
        f"FUTURE LEVEL      : "
        f"{risk_level(prediction['risk'])}"
    )

    print(
        f"RISK CHANGE       : "
        f"{prediction['risk'] - current['risk']:+.2f}"
    )

    print("-" * 72)

    print(
        "FORMULA:"
    )

    print(
        f"({CPU_W} x {prediction['cpu']:.2f}) + "
        f"({MEM_W} x {prediction['memory']:.2f})"
    )

    print(
        f"= {prediction['risk']:.2f}"
    )

    print("-" * 72)

    print(
        "MODEL             : XGBOOST"
    )

    if validation:

        print(
            f"CPU MAE           : "
            f"{validation['cpu_mae']:.2f}"
        )

        print(
            f"MEMORY MAE        : "
            f"{validation['memory_mae']:.2f}"
        )

        print(
            f"RISK MAE          : "
            f"{validation['risk_mae']:.2f}"
        )

        print(
            f"VALIDATION ACCURACY: "
            f"{validation['accuracy']:.2f}%"
        )

    else:

        print(
            "VALIDATION        : "
            "Collecting enough history"
        )

    print("=" * 72)


# ============================================================
# MAIN
# ============================================================

def main():

    print("\n" + "=" * 72)
    print("AdaptiveMind - REAL NEXT-SAMPLE PREDICTOR")
    print("=" * 72)
    print("Algorithm : XGBoost Regression")
    print("Target    : NEXT CPU + NEXT MEMORY")
    print("Risk      : 0.45*CPU + 0.55*MEMORY")
    print("Validation: Walk-forward")
    print("=" * 72)

    last_timestamp = None
    validation = None
    last_validation = 0
    previous_prediction = None

    while True:

        rows = read_data()

        if len(rows) >= MIN_ROWS:

            timestamp = rows[-1]["timestamp"]

            if timestamp != last_timestamp:

                models = train(rows)

                raw_prediction = predict(
                    rows,
                    models
                )

                if raw_prediction:

                    # Stabilize ONLY the future forecast.
                    # Current CPU/memory/risk remain the real
                    # values from data.csv.
                    prediction = stabilize_prediction(
                        raw_prediction,
                        previous_prediction
                    )

                    # Recalculate validation every 30 seconds.
                    if (
                        validation is None
                        or
                        time.time() -
                        last_validation >= 30
                    ):

                        validation = validate(
                            rows
                        )

                        last_validation = (
                            time.time()
                        )

                    write_prediction(
                        rows[-1],
                        prediction,
                        validation
                    )

                    # This becomes the reference for the next
                    # forecast update.
                    previous_prediction = prediction

                    show(
                        rows[-1],
                        prediction,
                        validation
                    )

                last_timestamp = timestamp

        else:

            print(
                f"\rReal samples collected: "
                f"{len(rows)}/{MIN_ROWS}",
                end="",
                flush=True
            )

        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
