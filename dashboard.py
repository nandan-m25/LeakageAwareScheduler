# ============================================================
# ADAPTIVEMIND
# Intelligent Real-Time Resource & Risk Monitoring
# ============================================================

import csv
import os
import time
import subprocess
import sys
import tkinter as tk
from tkinter import ttk
from datetime import datetime

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# CONFIGURATION
# ============================================================

DATA_FILE = "data.csv"
REFRESH_TIME = 3000
MAX_SAMPLES = 30
AI_DECISION_FILE = "ai_decision.csv"
AI_BRIDGE_FILE = "ai_bridge.py"
PREDICTION_FILE = "prediction.csv"


# ============================================================
# COLORS
# ============================================================

BG = "#081B29"
PANEL = "#0E2A3D"
PANEL_2 = "#12364D"

TEXT = "#F4F8FB"
MUTED = "#9DB4C4"

CYAN = "#45E6FF"
GREEN = "#38E68A"
YELLOW = "#FFD447"
RED = "#FF5C70"
ORANGE = "#FF9F43"

GRID = "#477083"


# ============================================================
# GLOBAL DATA
# ============================================================

timestamps = []
cpu_values = []
memory_values = []
risk_values = []

current_cpu = 0
current_memory = 0
current_risk = 0

current_workload = "UNKNOWN"
current_process = "UNKNOWN"

current_level = "UNKNOWN"
current_decision = "WAITING"
current_priority = "WAITING"
current_action = "WAITING"

current_ai_policy = "WAITING"
current_ai_confidence = 0.0
current_ai_reason = "Waiting for AI decision..."

current_predicted_risk = 0.0
current_predicted_cpu = 0.0
current_predicted_memory = 0.0
current_prediction_status = "WAITING"
current_risk_change = 0.0

previous_average_risk = None


# ============================================================
# RISK CALCULATION
# ============================================================

def calculate_risk(cpu, memory):
    """
    Adaptive risk calculation.

    CPU    = 45%
    Memory = 55%
    """

    risk = (cpu * 0.45) + (memory * 0.55)

    return round(max(0, min(100, risk)), 2)


# ============================================================
# RISK LEVEL
# ============================================================

def get_risk_level(risk):

    if risk >= 65:
        return "HIGH"

    elif risk >= 35:
        return "MEDIUM"

    else:
        return "LOW"


# ============================================================
# SCHEDULER DECISION
# ============================================================

def get_scheduler_decision(risk):

    if risk >= 65:
        return "DEFER"

    return "ALLOW"


# ============================================================
# PRIORITY
# ============================================================

def get_priority(risk):

    if risk >= 65:
        return "LOW PRIORITY"

    elif risk >= 35:
        return "NORMAL PRIORITY"

    else:
        return "HIGH PRIORITY"


# ============================================================
# RECOMMENDED ACTION
# ============================================================

def get_action(risk):

    if risk >= 65:
        return "DEFER / PROTECT"

    elif risk >= 35:
        return "NORMAL PRIORITY"

    else:
        return "ALLOW / HIGH PRIORITY"


# ============================================================
# TREND
# ============================================================

def get_trend(values):

    if len(values) < 4:
        return "STABLE"

    recent = values[-4:]

    first = recent[0]
    last = recent[-1]

    difference = last - first

    if difference > 3:
        return "INCREASING"

    elif difference < -3:
        return "DECREASING"

    return "STABLE"


# ============================================================
# READ DATA.CSV
# ============================================================

def read_data():

    global timestamps
    global cpu_values
    global memory_values
    global risk_values

    global current_cpu
    global current_memory
    global current_risk

    global current_workload
    global current_process

    if not os.path.exists(DATA_FILE):

        return

    temp_timestamps = []
    temp_cpu = []
    temp_memory = []
    temp_risk = []

    latest_workload = "UNKNOWN"
    latest_process = "UNKNOWN"

    try:

        with open(
            DATA_FILE,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                try:

                    cpu = float(row.get("cpu", 0))
                    memory = float(row.get("memory", 0))

                except (ValueError, TypeError):

                    continue

                timestamp = row.get(
                    "timestamp",
                    datetime.now().strftime("%H:%M:%S")
                )

                workload = row.get(
                    "workload",
                    "UNKNOWN"
                )

                process = row.get(
                    "process",
                    "UNKNOWN"
                )

                risk = calculate_risk(
                    cpu,
                    memory
                )

                temp_timestamps.append(timestamp)
                temp_cpu.append(cpu)
                temp_memory.append(memory)
                temp_risk.append(risk)

                latest_workload = workload
                latest_process = process

    except Exception as error:

        print("Data reading error:", error)

        return

    if not temp_cpu:
        return

    timestamps = temp_timestamps[-MAX_SAMPLES:]
    cpu_values = temp_cpu[-MAX_SAMPLES:]
    memory_values = temp_memory[-MAX_SAMPLES:]
    risk_values = temp_risk[-MAX_SAMPLES:]

    current_cpu = cpu_values[-1]
    current_memory = memory_values[-1]
    current_risk = risk_values[-1]

    current_workload = latest_workload
    current_process = latest_process


# ============================================================
# ADAPTIVEMIND AI DECISION
# ============================================================

def refresh_ai_decision():
    """Run the AI bridge and return its latest decision."""

    if not os.path.exists(AI_BRIDGE_FILE):
        return None

    try:
        subprocess.run(
            [sys.executable, AI_BRIDGE_FILE],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False
        )
    except Exception:
        return None

    return load_ai_decision()


def load_prediction():
    """Read the latest future-risk prediction."""
    if not os.path.exists(PREDICTION_FILE):
        return None

    try:
        with open(PREDICTION_FILE, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            rows = list(reader)
        if not rows:
            return None
        return rows[-1]
    except Exception as error:
        print("Prediction reading error:", error)
        return None


def load_ai_decision():
    """Read the latest AI decision produced by ai_bridge.py."""

    if not os.path.exists(AI_DECISION_FILE):
        return None

    try:
        with open(
            AI_DECISION_FILE,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            reader = csv.DictReader(file)
            rows = list(reader)

        if not rows:
            return None

        return rows[-1]

    except Exception as error:
        print("AI decision reading error:", error)
        return None


# ============================================================
# UPDATE SCHEDULER INFORMATION
# ============================================================

def update_scheduler():

    global current_level
    global current_decision
    global current_priority
    global current_action
    global current_ai_policy
    global current_ai_confidence
    global current_ai_reason
    global current_predicted_risk
    global current_predicted_cpu
    global current_predicted_memory
    global current_prediction_status
    global current_risk_change

    current_level = get_risk_level(
        current_risk
    )

    current_decision = get_scheduler_decision(
        current_risk
    )

    current_priority = get_priority(
        current_risk
    )

    current_action = get_action(
        current_risk
    )

    # --------------------------------------------------------
    # AI POLICY OVERRIDE
    # --------------------------------------------------------

    ai_data = refresh_ai_decision()

    if ai_data:

        current_ai_policy = ai_data.get(
            "policy", "WAITING"
        ).upper()

        try:
            current_ai_confidence = float(
                ai_data.get("confidence", 0)
            )
        except (ValueError, TypeError):
            current_ai_confidence = 0.0

        current_ai_reason = ai_data.get(
            "reason",
            "AI decision generated from current system state."
        )

        # The ML/AI policy becomes the displayed scheduler choice.
        current_decision = current_ai_policy

        # ----------------------------------------------------
        # AI PRIORITY MAPPING
        # ----------------------------------------------------

        if current_ai_policy == "PRIORITY":

            current_priority = "HIGH PRIORITY"

        elif current_ai_policy == "ROUND ROBIN":

            current_priority = "NORMAL PRIORITY"

        elif current_ai_policy == "SJF":

            current_priority = "NORMAL PRIORITY"

        elif current_ai_policy == "FCFS":

            current_priority = "NORMAL PRIORITY"

        # ----------------------------------------------------
        # AI RECOMMENDED ACTION
        # ----------------------------------------------------

        current_action = (
            f"AI: {current_ai_policy} "
            f"({current_ai_confidence:.1f}%)"
        )

    prediction = load_prediction()
    if prediction:
        try:
            current_predicted_risk = float(prediction.get("predicted_risk", 0))
            current_predicted_cpu = float(prediction.get("predicted_cpu", 0))
            current_predicted_memory = float(prediction.get("predicted_memory", 0))
            current_risk_change = float(prediction.get("risk_change", 0))
        except (ValueError, TypeError):
            pass
        current_prediction_status = prediction.get("status", "WAITING").upper()


# ============================================================
# MAIN WINDOW
# ============================================================

root = tk.Tk()

root.title(
    "AdaptiveMind - Intelligent Resource Monitoring"
)

root.geometry("1450x900")

root.minsize(1100, 700)

root.configure(
    bg=BG
)


# ============================================================
# STYLE
# ============================================================

style = ttk.Style()

try:
    style.theme_use("clam")
except:
    pass

style.configure(
    "TFrame",
    background=BG
)

style.configure(
    "TLabel",
    background=BG,
    foreground=TEXT
)


# ============================================================
# HEADER
# ============================================================

header = tk.Frame(
    root,
    bg=BG,
    height=80
)

header.pack(
    fill="x",
    padx=30,
    pady=(20, 5)
)

header.pack_propagate(False)


title = tk.Label(
    header,
    text="ADAPTIVEMIND",
    font=("Segoe UI", 25, "bold"),
    fg=TEXT,
    bg=BG
)

title.pack(
    side="left",
    pady=15
)


subtitle = tk.Label(
    header,
    text="Intelligent Real-Time Resource & Risk Monitoring",
    font=("Segoe UI", 11),
    fg=MUTED,
    bg=BG
)

subtitle.pack(
    side="left",
    padx=25,
    pady=18
)


system_status = tk.Label(
    header,
    text="● SYSTEM ACTIVE",
    font=("Segoe UI", 11, "bold"),
    fg=GREEN,
    bg=BG
)

system_status.pack(
    side="right",
    pady=20
)


# ============================================================
# CARD AREA
# ============================================================

cards_frame = tk.Frame(
    root,
    bg=BG
)

cards_frame.pack(
    fill="x",
    padx=30,
    pady=10
)


def create_card(parent, title_text):

    card = tk.Frame(
        parent,
        bg=PANEL,
        highlightbackground="#28556D",
        highlightthickness=1
    )

    card.pack(
        side="left",
        fill="both",
        expand=True,
        padx=5
    )

    title_label = tk.Label(
        card,
        text=title_text,
        font=("Segoe UI", 9, "bold"),
        fg=MUTED,
        bg=PANEL
    )

    title_label.pack(
        anchor="w",
        padx=18,
        pady=(15, 3)
    )

    value_label = tk.Label(
        card,
        text="--",
        font=("Segoe UI", 21, "bold"),
        fg=TEXT,
        bg=PANEL
    )

    value_label.pack(
        anchor="w",
        padx=18,
        pady=(3, 18)
    )

    return value_label


risk_card = create_card(
    cards_frame,
    "CURRENT ADAPTIVE RISK"
)

cpu_card = create_card(
    cards_frame,
    "CPU UTILIZATION"
)

memory_card = create_card(
    cards_frame,
    "MEMORY UTILIZATION"
)

workload_card = create_card(
    cards_frame,
    "ACTIVE WORKLOAD"
)

action_card = create_card(
    cards_frame,
    "RECOMMENDED ACTION"
)


# ============================================================
# INFORMATION BAR
# ============================================================

info_frame = tk.Frame(
    root,
    bg=BG
)

info_frame.pack(
    fill="x",
    padx=30,
    pady=(5, 10)
)


def create_info(parent, title_text):

    frame = tk.Frame(
        parent,
        bg=PANEL_2,
        highlightbackground="#28556D",
        highlightthickness=1
    )

    frame.pack(
        side="left",
        fill="both",
        expand=True,
        padx=4
    )

    title = tk.Label(
        frame,
        text=title_text,
        font=("Segoe UI", 8, "bold"),
        fg=MUTED,
        bg=PANEL_2
    )

    title.pack(
        side="left",
        padx=12,
        pady=10
    )

    value = tk.Label(
        frame,
        text="--",
        font=("Segoe UI", 9, "bold"),
        fg=TEXT,
        bg=PANEL_2
    )

    value.pack(
        side="left",
        padx=4
    )

    return value


level_value = create_info(
    info_frame,
    "RISK LEVEL"
)

decision_value = create_info(
    info_frame,
    "SCHEDULER"
)

priority_value = create_info(
    info_frame,
    "PRIORITY"
)

trend_value = create_info(
    info_frame,
    "TREND"
)

process_value = create_info(
    info_frame,
    "ACTIVE PROCESS"
)

ai_value = create_info(
    info_frame,
    "AI CONFIDENCE"
)


# ============================================================
# FUTURE PREDICTION PANEL
# ============================================================

prediction_frame = tk.Frame(
    root,
    bg=PANEL,
    highlightbackground="#28556D",
    highlightthickness=1
)

prediction_frame.pack(
    fill="x",
    padx=30,
    pady=(0, 10)
)

prediction_title = tk.Label(
    prediction_frame,
    text="🔮 FUTURE RISK PREDICTION",
    font=("Segoe UI", 13, "bold"),
    fg=TEXT,
    bg=PANEL
)
prediction_title.pack(anchor="w", padx=18, pady=(10, 4))

prediction_values_frame = tk.Frame(prediction_frame, bg=PANEL)
prediction_values_frame.pack(fill="x", padx=10, pady=(0, 10))

def create_prediction_item(parent, label):
    frame = tk.Frame(parent, bg=PANEL_2, highlightbackground="#28556D", highlightthickness=1)
    frame.pack(side="left", fill="both", expand=True, padx=4)
    tk.Label(frame, text=label, font=("Segoe UI", 8, "bold"), fg=MUTED, bg=PANEL_2).pack(pady=(7, 1))
    value = tk.Label(frame, text="--", font=("Segoe UI", 12, "bold"), fg=TEXT, bg=PANEL_2)
    value.pack(pady=(1, 7))
    return value

predicted_risk_value = create_prediction_item(prediction_values_frame, "PREDICTED RISK")
predicted_cpu_value = create_prediction_item(prediction_values_frame, "FUTURE CPU")
predicted_memory_value = create_prediction_item(prediction_values_frame, "FUTURE MEMORY")
prediction_status_value = create_prediction_item(prediction_values_frame, "PREDICTION STATUS")
risk_change_value = create_prediction_item(prediction_values_frame, "RISK CHANGE")


# ============================================================
# GRAPH SECTION
# ============================================================

graph_frame = tk.Frame(
    root,
    bg=PANEL,
    highlightbackground="#28556D",
    highlightthickness=1
)

graph_frame.pack(
    fill="both",
    expand=True,
    padx=30,
    pady=(5, 20)
)


graph_title = tk.Label(
    graph_frame,
    text="REAL-TIME SYSTEM RESOURCE ANALYSIS",
    font=("Segoe UI", 15, "bold"),
    fg=TEXT,
    bg=PANEL
)

graph_title.pack(
    pady=(15, 0)
)


# ============================================================
# MATPLOTLIB FIGURE
# ============================================================

fig = plt.Figure(
    figsize=(12, 5.8),
    dpi=100
)

ax = fig.add_subplot(111)

fig.patch.set_facecolor(PANEL)

ax.set_facecolor(PANEL_2)


canvas = FigureCanvasTkAgg(
    fig,
    master=graph_frame
)

canvas.get_tk_widget().pack(
    fill="both",
    expand=True,
    padx=15,
    pady=10
)


# ============================================================
# GRAPH UPDATE
# ============================================================

def update_graph():

    ax.clear()

    ax.set_facecolor(PANEL_2)

    ax.set_title(
        f"REAL-TIME ADAPTIVE RISK   •   "
        f"{current_risk:.1f}/100   •   "
        f"{current_level}   •   AI: {current_ai_policy}",
        color=TEXT,
        fontsize=13,
        fontweight="bold",
        pad=15
    )

    if not risk_values:

        ax.text(
            0.5,
            0.5,
            "Waiting for monitoring data...",
            transform=ax.transAxes,
            ha="center",
            va="center",
            color=MUTED,
            fontsize=14
        )

        ax.set_xticks([])
        ax.set_yticks([])

        canvas.draw()

        return

    x = list(
        range(len(risk_values))
    )

    # --------------------------------------------------------
    # RISK ZONES
    # --------------------------------------------------------

    ax.axhspan(
        0,
        35,
        alpha=0.15
    )

    ax.axhspan(
        35,
        65,
        alpha=0.15
    )

    ax.axhspan(
        65,
        100,
        alpha=0.15
    )

    # --------------------------------------------------------
    # THRESHOLD LINES
    # --------------------------------------------------------

    ax.axhline(
        35,
        linestyle="--",
        linewidth=1.5,
        alpha=0.8
    )

    ax.axhline(
        65,
        linestyle="--",
        linewidth=1.5,
        alpha=0.8
    )

    # --------------------------------------------------------
    # CPU
    # --------------------------------------------------------

    ax.plot(
        x,
        cpu_values,
        marker="o",
        markersize=3,
        linewidth=2,
        label="CPU"
    )

    # --------------------------------------------------------
    # MEMORY
    # --------------------------------------------------------

    ax.plot(
        x,
        memory_values,
        marker="o",
        markersize=3,
        linewidth=2,
        label="Memory"
    )

    # --------------------------------------------------------
    # ADAPTIVE RISK
    # --------------------------------------------------------

    ax.plot(
        x,
        risk_values,
        marker="o",
        markersize=4,
        linewidth=3,
        label="Adaptive Risk"
    )

    # --------------------------------------------------------
    # HIGH / MEDIUM / LOW LABELS
    # --------------------------------------------------------

    ax.text(
        0.98,
        0.90,
        "HIGH",
        transform=ax.transAxes,
        ha="right",
        va="center",
        color=RED,
        fontsize=10,
        fontweight="bold"
    )

    ax.text(
        0.98,
        0.50,
        "MEDIUM",
        transform=ax.transAxes,
        ha="right",
        va="center",
        color=YELLOW,
        fontsize=10,
        fontweight="bold"
    )

    ax.text(
        0.98,
        0.15,
        "LOW",
        transform=ax.transAxes,
        ha="right",
        va="center",
        color=GREEN,
        fontsize=10,
        fontweight="bold"
    )

    # --------------------------------------------------------
    # AXES
    # --------------------------------------------------------

    ax.set_ylim(
        0,
        100
    )

    ax.set_ylabel(
        "Utilization / Risk Score (%)",
        color=TEXT,
        fontsize=10
    )

    ax.set_xlabel(
        "Recent Monitoring Samples",
        color=TEXT,
        fontsize=10
    )

    ax.tick_params(
        colors=TEXT
    )

    for spine in ax.spines.values():

        spine.set_color(
            GRID
        )

    ax.grid(
        True,
        alpha=0.25
    )

    legend = ax.legend(
        loc="upper left",
        frameon=True
    )

    legend.get_frame().set_facecolor(
        PANEL
    )

    legend.get_frame().set_alpha(
        0.8
    )

    for text in legend.get_texts():

        text.set_color(
            TEXT
        )

    fig.tight_layout()

    canvas.draw()


# ============================================================
# UPDATE DASHBOARD
# ============================================================

def update_dashboard():

    global previous_average_risk

    # --------------------------------------------------------
    # READ DATA
    # --------------------------------------------------------

    read_data()

    # --------------------------------------------------------
    # UPDATE SCHEDULER
    # --------------------------------------------------------

    update_scheduler()

    # --------------------------------------------------------
    # RISK CARD
    # --------------------------------------------------------

    risk_card.config(
        text=f"{current_risk:.1f}/100"
    )

    if current_level == "HIGH":

        risk_card.config(
            fg=RED
        )

    elif current_level == "MEDIUM":

        risk_card.config(
            fg=YELLOW
        )

    else:

        risk_card.config(
            fg=GREEN
        )

    # --------------------------------------------------------
    # CPU
    # --------------------------------------------------------

    cpu_card.config(
        text=f"{current_cpu:.1f}%"
    )

    # --------------------------------------------------------
    # MEMORY
    # --------------------------------------------------------

    memory_card.config(
        text=f"{current_memory:.1f}%"
    )

    # --------------------------------------------------------
    # WORKLOAD
    # --------------------------------------------------------

    workload_card.config(
        text=str(current_workload).upper()
    )

    # --------------------------------------------------------
    # ACTION
    # --------------------------------------------------------

    action_card.config(
        text=current_action
    )

    # --------------------------------------------------------
    # INFO BAR
    # --------------------------------------------------------

    level_value.config(
        text=current_level
    )

    decision_value.config(
        text=current_decision
    )

    priority_value.config(
        text=current_priority
    )

    process_value.config(
        text=current_process
    )

    ai_value.config(
        text=f"{current_ai_policy}  ({current_ai_confidence:.1f}%)"
    )

    trend = get_trend(
        risk_values
    )

    trend_value.config(
        text=trend
    )

    # --------------------------------------------------------
    # TREND COLOR
    # --------------------------------------------------------

    if trend == "INCREASING":

        trend_value.config(
            fg=RED
        )

    elif trend == "DECREASING":

        trend_value.config(
            fg=GREEN
        )

    else:

        trend_value.config(
            fg=YELLOW
        )

    # --------------------------------------------------------
    # FUTURE PREDICTION
    # --------------------------------------------------------

    predicted_risk_value.config(text=f"{current_predicted_risk:.1f}/100")
    predicted_cpu_value.config(text=f"{current_predicted_cpu:.1f}%")
    predicted_memory_value.config(text=f"{current_predicted_memory:.1f}%")
    prediction_status_value.config(text=current_prediction_status)
    risk_change_value.config(text=f"{current_risk_change:+.1f}")

    if current_prediction_status == "SWITCH SOON":
        prediction_status_value.config(fg=RED)
    elif current_prediction_status == "DEGRADING":
        prediction_status_value.config(fg=ORANGE)
    elif current_prediction_status == "IMPROVING":
        prediction_status_value.config(fg=GREEN)
    else:
        prediction_status_value.config(fg=YELLOW)

    # --------------------------------------------------------
    # GRAPH
    # --------------------------------------------------------

    update_graph()

    # --------------------------------------------------------
    # SCHEDULE NEXT UPDATE
    # --------------------------------------------------------

    root.after(
        REFRESH_TIME,
        update_dashboard
    )


# ============================================================
# START DASHBOARD
# ============================================================

print(
    "============================================"
)

print(
    "   AdaptiveMind Dashboard Started"
)

print(
    "============================================"
)

print(
    f"Reading data from: {DATA_FILE}"
)

print(
    f"Refresh interval: {REFRESH_TIME} ms"
)

print(
    "AI integration: ENABLED"
)

print(
    "Press Ctrl+C in terminal to stop."
)

print()


# First update
update_dashboard()


# ============================================================
# RUN
# ============================================================

try:

    root.mainloop()

except KeyboardInterrupt:

    print(
        "\n=== AdaptiveMind Dashboard Stopped ==="
    )

finally:

    try:
        plt.close("all")
    except:
        pass