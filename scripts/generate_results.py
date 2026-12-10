"""Run hydrodynamic calculations & cooperative multi-ASV simulation and export all results."""

import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from maatas.config import ASVConfig, HydrodynamicConfig, MissionConfig
from maatas.hydrodynamics import evaluate_operating_point, generate_performance_table
from maatas.planner import calculate_swath_coverage_stats, partition_search_area
from maatas.simulation import run_cooperative_mission

RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def export_hydrodynamic_results() -> pd.DataFrame:
    hydro = HydrodynamicConfig()
    asv = ASVConfig()
    points = generate_performance_table(hydro, asv)
    df = pd.DataFrame([p.__dict__ for p in points])
    df.to_csv(RESULTS_DIR / "hydrodynamic_performance.csv", index=False)

    speeds = np.linspace(0.5, 2.2, 50)
    sweep = [evaluate_operating_point(float(s), hydro=hydro, asv=asv) for s in speeds]

    fig, axs = plt.subplots(2, 2, figsize=(13, 9), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle("MAATAS Hydrodynamic, Propulsion & Endurance Analysis (PDR Sec 5.8 & 6.1)",
                 fontsize=14, fontweight="bold", color="#0F172A")

    # 1. Drag & Per-Thruster Thrust
    ax = axs[0, 0]
    ax.plot(speeds, [p.drag_n for p in sweep], label="Total Hull Drag $F_D$ (N)", color="#1D4ED8", lw=2.3)
    ax.plot(speeds, [p.thrust_per_thruster_n for p in sweep], label="Thrust / Thruster (N)", color="#059669", lw=2.3)
    ax.axhline(asv.thruster_mcr_n, color="#D97706", ls="--", lw=1.5, label=f"Thruster MCR ({asv.thruster_mcr_n:.0f} N)")
    ax.scatter([p.speed_m_s for p in points], [p.drag_n for p in points], color="#1D4ED8", zorder=5)
    for p in points:
        ax.annotate(f"{p.drag_n:.1f} N", (p.speed_m_s, p.drag_n), textcoords="offset points", xytext=(-10, 7), fontsize=8)
    ax.set_title("Hydrodynamic Drag & Thruster Load vs Speed", fontweight="bold")
    ax.set_xlabel("Speed V (m/s)")
    ax.set_ylabel("Force (N)")
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=8.2)

    # 2. Froude & Reynolds
    ax = axs[0, 1]
    ax2 = ax.twinx()
    l1 = ax.plot(speeds, [p.froude_number for p in sweep], color="#7E22CE", lw=2.3, label="Froude Number (Fr)")
    l2 = ax2.plot(speeds, [p.reynolds_number / 1e6 for p in sweep], color="#0891B2", lw=2.3, ls="-.", label="Reynolds Number (x10^6)")
    ax.axvline(1.2, color="#DC2626", ls=":", lw=1.5, label="Design Cruise (1.2 m/s, Fr=0.35)")
    ax.set_title("Dimensionless Flow Regimes (L = 1.20 m)", fontweight="bold")
    ax.set_xlabel("Speed V (m/s)")
    ax.set_ylabel("Froude Number Fr", color="#7E22CE")
    ax2.set_ylabel("Reynolds Number (x 10^6)", color="#0891B2")
    ax.grid(True, alpha=0.35)
    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax.legend(lines, labels, loc="upper left", fontsize=8.2)

    # 3. Electrical Power Draw
    ax = axs[1, 0]
    ax.plot(speeds, [p.electrical_power_w for p in sweep], color="#DC2626", lw=2.3, label="Total Electrical Power (W)")
    ax.plot(speeds, [p.mechanical_power_w for p in sweep], color="#64748B", lw=1.8, ls="--", label="Hydrodynamic Mech Power (W)")
    ax.scatter([p.speed_m_s for p in points], [p.electrical_power_w for p in points], color="#DC2626", zorder=5)
    ax.set_title("Propulsion + Hotel Electrical Power vs Speed", fontweight="bold")
    ax.set_xlabel("Speed V (m/s)")
    ax.set_ylabel("Power (W)")
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=8.5)

    # 4. Endurance & Range (6S 444 Wh Li-Po)
    ax = axs[1, 1]
    ax_r = ax.twinx()
    l1 = ax.plot(speeds, [p.estimated_endurance_h for p in sweep], color="#059669", lw=2.3, label="Endurance (hours)")
    l2 = ax_r.plot(speeds, [p.estimated_range_km for p in sweep], color="#EA580C", lw=2.3, ls="--", label="Range (km)")
    ax.axvline(1.2, color="#1D4ED8", ls=":", lw=1.5)
    ax.set_title("Battery Endurance & Range (6S 22.2V 20Ah = 444 Wh)", fontweight="bold")
    ax.set_xlabel("Speed V (m/s)")
    ax.set_ylabel("Endurance (hours)", color="#059669")
    ax_r.set_ylabel("Range (km)", color="#EA580C")
    ax.grid(True, alpha=0.35)
    lines = l1 + l2
    ax.legend(lines, [l.get_label() for l in lines], loc="upper right", fontsize=8.2)

    plt.tight_layout()
    fig.savefig(RESULTS_DIR / "hydrodynamic_performance.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    return df


def export_mission_results() -> dict:
    out = run_cooperative_mission(target_x_m=495.0, target_y_m=285.0, max_duration_s=3000.0)
    df = out.telemetry_df
    df.to_csv(RESULTS_DIR / "mission_telemetry.csv", index=False)

    packet_dicts = [
        {
            "sender_id": p.sender_id,
            "packet_type": p.packet_type.value,
            "timestamp_s": p.timestamp_s,
            "x_m": p.x_m,
            "y_m": p.y_m,
            "anomaly_nt": p.anomaly_nt,
            "battery_v": p.battery_v,
            "candidate_id": p.candidate_id,
            "note": p.note,
        }
        for p in out.packet_log
    ]
    (RESULTS_DIR / "lora_packets.json").write_text(json.dumps(packet_dicts, indent=2), encoding="utf-8")

    coverage = calculate_swath_coverage_stats(MissionConfig())
    confirmed = out.confirmed_targets[0] if out.confirmed_targets else None
    summary = {
        "project": "MAATAS Cooperative Multi-ASV System (NIOT NSCOT 2026)",
        "team_id": "NSCP/2026/REG/0056",
        "search_area_m2": 1_000_000.0,
        "num_asvs": 3,
        "nominal_fleet_distance_m": round(coverage["total_fleet_distance_m"], 2),
        "nominal_full_coverage_time_min": round(coverage["nominal_mission_duration_min"], 2),
        "simulated_time_to_confirm_s": round(confirmed.timestamp_s, 2) if confirmed else None,
        "total_simulated_duration_s": round(out.total_mission_time_s, 2),
        "target_true_xy_m": list(out.target_true_xy),
        "target_confirmed_xy_m": [round(confirmed.x_m, 2), round(confirmed.y_m, 2)] if confirmed else None,
        "localization_error_m": round(out.localization_error_m, 2),
        "peak_confirmed_anomaly_nt": round(confirmed.anomaly_nt, 2) if confirmed else None,
        "false_positives_rejected": out.false_positives_rejected,
        "lora_packets_exchanged": len(out.packet_log),
        "per_asv_distance_m": {
            aid: round(float(df[df["asv_id"] == aid]["distance_m"].max()), 2)
            for aid in sorted(df["asv_id"].unique())
        },
        "final_battery_v": {
            aid: round(float(df[df["asv_id"] == aid]["battery_v"].iloc[-1]), 3)
            for aid in sorted(df["asv_id"].unique())
        },
    }
    (RESULTS_DIR / "mission_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Generate 2x2 Results Dashboard
    fig, axs = plt.subplots(2, 2, figsize=(14, 9.5), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle("MAATAS Cooperative Multi-ASV Search & Verification Results (1 km² Arena)",
                 fontsize=14, fontweight="bold", color="#0F172A")

    colors = {"ASV-1": "#2563EB", "ASV-2": "#059669", "ASV-3": "#9333EA"}
    zones = partition_search_area(MissionConfig())

    # 1. Cooperative Trajectories
    ax = axs[0, 0]
    for z in zones:
        ax.axvline(z.x_max, color="#CBD5E1", ls="--", lw=1.2)
        ax.text((z.x_min + z.x_max) / 2, 960, f"Zone {z.zone_id + 1}", ha="center", fontsize=8.5, color="#64748B")
    for aid, col in colors.items():
        sub = df[df["asv_id"] == aid]
        ax.plot(sub["x_m"], sub["y_m"], label=aid, color=col, lw=1.7, alpha=0.9)
    ax.scatter([out.target_true_xy[0]], [out.target_true_xy[1]], marker="*", s=220, color="#DC2626", zorder=6, label="Submerged Target (~50 nT)")
    if confirmed:
        ax.scatter([confirmed.x_m], [confirmed.y_m], marker="o", s=110, facecolors="none", edgecolors="#F59E0B", lw=2.2, zorder=7, label="Confirmed Estimate")
    for p in out.packet_log:
        if p.packet_type.value == "VERIFY_REJECTED":
            ax.scatter([p.x_m], [p.y_m], marker="x", s=90, color="#EF4444", zorder=7, label="False Positive Rejected")
            break
    ax.set_xlim(0, 1000)
    ax.set_ylim(0, 1000)
    ax.set_title("Cooperative Zone Lawnmower & Verification Tracks", fontweight="bold")
    ax.set_xlabel("East X (m)")
    ax.set_ylabel("North Y (m)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.8, loc="upper right")

    # 2. PNI RM3100 Magnetometer Signal
    ax = axs[0, 1]
    for aid, col in colors.items():
        sub = df[df["asv_id"] == aid]
        ax.plot(sub["time_s"], sub["anomaly_nt"], label=f"{aid} Filtered Anomaly", color=col, lw=1.4, alpha=0.9)
    ax.axhline(ASVConfig().anomaly_threshold_nt, color="#D97706", ls="--", lw=1.4, label="Detection Threshold (22 nT)")
    ax.set_title("PNI RM3100 Magnetic Anomaly vs Time (False-Positive vs Target)", fontweight="bold")
    ax.set_xlabel("Mission Time (s)")
    ax.set_ylabel("Filtered |dB| Anomaly (nT)")
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=8.0)

    # 3. Battery Voltage Telemetry
    ax = axs[1, 0]
    for aid, col in colors.items():
        sub = df[df["asv_id"] == aid]
        ax.plot(sub["time_s"], sub["battery_v"], label=f"{aid} 6S Li-Po (V)", color=col, lw=1.8)
    ax.axhline(ASVConfig().low_voltage_abort_v, color="#DC2626", ls="--", lw=1.4, label="Low-Voltage RTH Abort (21.0 V)")
    ax.set_title("6S Li-Po Bus Voltage Telemetry", fontweight="bold")
    ax.set_xlabel("Mission Time (s)")
    ax.set_ylabel("Battery Voltage (V)")
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=8.2)

    # 4. Differential Thrust PWM & KPI Summary
    ax = axs[1, 1]
    sub2 = df[df["asv_id"] == "ASV-2"].iloc[:350]
    ax.plot(sub2["time_s"], sub2["pwm_left"], label="ASV-2 Port ESC PWM (us)", color="#2563EB", lw=1.4)
    ax.plot(sub2["time_s"], sub2["pwm_right"], label="ASV-2 Stbd ESC PWM (us)", color="#10B981", lw=1.4, alpha=0.85)
    ax.axhline(1500, color="#64748B", ls=":", lw=1.2, label="Neutral (1500 us)")
    ax.set_title("Differential-Thrust ESC PWM & Mission KPIs", fontweight="bold")
    ax.set_xlabel("Mission Time (s) [First 350 s Window]")
    ax.set_ylabel("PWM Pulse Width (us)")
    ax.set_ylim(1050, 1950)
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=8.0, loc="lower right")

    kpi_text = (
        f"Mission Summary:\n"
        f"• True Target: ({out.target_true_xy[0]:.0f}, {out.target_true_xy[1]:.0f}) m\n"
        f"• Confirmed: ({summary['target_confirmed_xy_m'][0]}, {summary['target_confirmed_xy_m'][1]}) m\n"
        f"• Localization Error: {summary['localization_error_m']:.2f} m\n"
        f"• False Positives Rejected: {summary['false_positives_rejected']}\n"
        f"• Confirm Time: {summary['simulated_time_to_confirm_s']:.0f} s\n"
        f"• LoRa Packets: {summary['lora_packets_exchanged']}"
    )
    ax.text(0.03, 0.96, kpi_text, transform=ax.transAxes, va="top", ha="left", fontsize=8.3,
            bbox=dict(boxstyle="round,pad=0.4", fc="#F8FAFC", ec="#94A3B8", alpha=0.95))

    plt.tight_layout()
    fig.savefig(RESULTS_DIR / "cooperative_search_results.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    hydro_df = export_hydrodynamic_results()
    print("Hydrodynamic Table:\n", hydro_df[["speed_m_s", "operating_mode", "drag_n", "thrust_per_thruster_n", "froude_number", "estimated_endurance_h"]].to_string(index=False))
    summary = export_mission_results()
    print("\nMission Summary:\n", json.dumps(summary, indent=2))
