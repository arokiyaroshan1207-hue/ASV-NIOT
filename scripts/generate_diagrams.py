"""Generate publication-grade Architecture, Circuit Schematic, and Mechanical Layout diagrams."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT_DIR = Path(__file__).resolve().parent.parent / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def draw_box(ax, x, y, w, h, title, subtitle="", fc="#EFF6FF", ec="#1D4ED8", lw=1.8, title_color="#0F172A", fs=9.5):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x + w / 2, y + h * 0.63, title, ha="center", va="center",
                fontsize=fs, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center",
                fontsize=fs - 1.7, color="#334155", zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=fs, fontweight="bold", color=title_color, zorder=4)


def draw_arrow(ax, x1, y1, x2, y2, color="#334155", label="", lw=1.6, style="<->", rad=0.0, label_offset=(0, 0)):
    arrow = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style, mutation_scale=13,
        linewidth=lw, color=color,
        connectionstyle=f"arc3,rad={rad}", zorder=2
    )
    ax.add_patch(arrow)
    if label:
        mx = (x1 + x2) / 2 + label_offset[0]
        my = (y1 + y2) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=7.8,
                color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.88), zorder=5)


def generate_system_architecture():
    fig, ax = plt.subplots(figsize=(14, 8.5), dpi=220)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.5)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    # Title banner
    ax.text(7.0, 8.15, "MAATAS Cooperative Multi-ASV System Architecture",
            ha="center", va="center", fontsize=15, fontweight="bold", color="#0F172A")
    ax.text(7.0, 7.82, "NIOT NSCOT 2026 | Team NSCP/2026/REG/0056 | VISTAS, Chennai",
            ha="center", va="center", fontsize=10, color="#475569")

    # ASV Boundary
    asv_frame = FancyBboxPatch((0.4, 1.45), 9.6, 6.05, boxstyle="round,pad=0.05,rounding_size=0.1",
                               facecolor="#F8FAFC", edgecolor="#64748B", linewidth=1.6, linestyle="--", zorder=1)
    ax.add_patch(asv_frame)
    ax.text(0.65, 7.28, "Each Autonomous Surface Vehicle (ASV-1 / ASV-2 / ASV-3)",
            ha="left", va="center", fontsize=10.5, fontweight="bold", color="#1E293B")

    # Top Sensors
    draw_box(ax, 0.75, 5.95, 2.5, 0.95, "GPS Receiver", "GNSS Positioning + Mast", fc="#ECFEFF", ec="#0891B2")
    draw_box(ax, 3.65, 5.95, 2.5, 0.95, "9-DOF IMU", "Accel + Gyro + Heading", fc="#ECFEFF", ec="#0891B2")
    draw_box(ax, 6.75, 5.95, 2.85, 0.95, "PNI RM3100 Magnetometer", "~13 nT Resolution (Bow Isolated)", fc="#ECFDF5", ec="#059669")

    # Core Compute
    draw_box(ax, 1.3, 4.05, 3.3, 1.15, "Pixhawk Flight Controller", "ArduPilot Rover Firmware\nWaypoint Nav & Heading Control", fc="#EEF2FF", ec="#4338CA")
    draw_box(ax, 5.3, 4.05, 3.5, 1.15, "Raspberry Pi 5 Companion", "Mission Logic, RM3100 DSP,\nFail-Safes & Cooperative Planner", fc="#FFF7ED", ec="#C2410C")

    # Propulsion & Power
    draw_box(ax, 0.85, 2.7, 1.9, 0.75, "ESC (Left)", "30-40 A Marine PWM", fc="#F1F5F9", ec="#475569")
    draw_box(ax, 3.05, 2.7, 1.9, 0.75, "ESC (Right)", "30-40 A Marine PWM", fc="#F1F5F9", ec="#475569")
    draw_box(ax, 0.85, 1.7, 1.9, 0.72, "BLDC Thruster L", "59-78 N (3-Blade)", fc="#E2E8F0", ec="#334155")
    draw_box(ax, 3.05, 1.7, 1.9, 0.72, "BLDC Thruster R", "59-78 N (3-Blade)", fc="#E2E8F0", ec="#334155")

    draw_box(ax, 5.45, 1.85, 2.1, 0.95, "6S Li-Po Battery", "22.2 V | 20 Ah | 444 Wh", fc="#FEF3C7", ec="#D97706")
    draw_box(ax, 7.8, 1.85, 1.85, 0.95, "DC-DC Regulators", "5.1 V / 5 A & 3.3 V Rails", fc="#FEF9C3", ec="#CA8A04")

    # LoRa & External Fleet
    draw_box(ax, 7.35, 3.15, 2.35, 0.65, "LoRa Transceiver", "Long-Range RF Telemetry", fc="#FAF5FF", ec="#7E22CE")

    fleet_frame = FancyBboxPatch((10.45, 2.45), 3.15, 4.1, boxstyle="round,pad=0.05,rounding_size=0.1",
                                 facecolor="#F5F3FF", edgecolor="#7E22CE", linewidth=1.6, zorder=1)
    ax.add_patch(fleet_frame)
    ax.text(12.02, 6.28, "Cooperative Network", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#581C87")
    draw_box(ax, 10.75, 4.75, 2.55, 1.15, "Ground Control\nStation (GCS)", "Target Confirmation & Telemetry", fc="#FFFFFF", ec="#7E22CE")
    draw_box(ax, 10.75, 2.85, 2.55, 1.35, "Peer ASVs (x2)", "Dynamic Zone Reassignment &\nMulti-ASV Re-Verification", fc="#FFFFFF", ec="#7E22CE")

    # Connections
    draw_arrow(ax, 2.0, 5.95, 2.5, 5.2, color="#0891B2", label="UART", style="->")
    draw_arrow(ax, 4.9, 5.95, 3.6, 5.2, color="#0891B2", label="I2C/SPI", style="->")
    draw_arrow(ax, 8.15, 5.95, 7.3, 5.2, color="#059669", label="SPI0", style="->")
    draw_arrow(ax, 4.6, 4.62, 5.3, 4.62, color="#4338CA", label="MAVLink", style="<->", label_offset=(0, 0.25))
    draw_arrow(ax, 2.3, 4.05, 1.8, 3.45, color="#334155", label="PWM", style="->")
    draw_arrow(ax, 3.4, 4.05, 4.0, 3.45, color="#334155", label="PWM", style="->")
    draw_arrow(ax, 1.8, 2.7, 1.8, 2.42, color="#334155", style="->")
    draw_arrow(ax, 4.0, 2.7, 4.0, 2.42, color="#334155", style="->")
    draw_arrow(ax, 7.55, 2.32, 7.8, 2.32, color="#D97706", style="->")
    draw_arrow(ax, 5.45, 2.32, 4.95, 2.95, color="#D97706", label="22.2V", style="->", label_offset=(-0.2, -0.15))
    draw_arrow(ax, 8.72, 2.8, 6.7, 4.05, color="#CA8A04", label="5V/3.3V", style="->", rad=-0.22, label_offset=(-0.85, -0.32))
    draw_arrow(ax, 7.75, 4.05, 8.3, 3.8, color="#7E22CE", label="SPI/UART", style="<->", label_offset=(0.55, 0.05))
    draw_arrow(ax, 9.7, 3.48, 10.75, 5.25, color="#7E22CE", label="LoRa RF", style="<->")
    draw_arrow(ax, 9.7, 3.48, 10.75, 3.48, color="#7E22CE", label="LoRa RF", style="<->")

    # Mission sequence bar at bottom
    seq_steps = [
        "1. Deploy",
        "2. Transit to Zone",
        "3. Lawnmower Search",
        "4. Anomaly > Threshold?",
        "5. LoRa Alert",
        "6. Multi-ASV Verify",
        "7. Confirm / RTH"
    ]
    sx = 0.45
    sw = 1.72
    for i, st in enumerate(seq_steps):
        draw_box(ax, sx, 0.35, sw, 0.72, st, fc="#E0F2FE" if i != 3 else "#FEF3C7",
                 ec="#0284C7" if i != 3 else "#D97706", fs=8.3)
        if i < len(seq_steps) - 1:
            draw_arrow(ax, sx + sw, 0.71, sx + sw + 0.18, 0.71, color="#0284C7", style="->")
        sx += sw + 0.18

    plt.tight_layout()
    fig.savefig(OUT_DIR / "system_architecture.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def generate_circuit_schematic():
    fig, ax = plt.subplots(figsize=(15, 9.5), dpi=220)
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 9.5)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(7.5, 9.15, "MAATAS ASV Electrical Wiring & Power Distribution Schematic",
            ha="center", va="center", fontsize=15, fontweight="bold", color="#0F172A")
    ax.text(7.5, 8.80, "6S 22.2V Propulsion Bus + Regulated 5.1V/3.3V Logic Rails + EMI-Isolated Bow Magnetometer",
            ha="center", va="center", fontsize=10, color="#475569")

    # EMI Isolation Zones
    hc_zone = FancyBboxPatch((0.35, 0.45), 6.5, 4.15, boxstyle="round,pad=0.05",
                             facecolor="#FEF2F2", edgecolor="#DC2626", linewidth=1.4, linestyle="--", zorder=1)
    ax.add_patch(hc_zone)
    ax.text(0.55, 4.38, "HIGH-CURRENT PROPULSION ZONE (Stern / Aft Bay)",
            ha="left", va="center", fontsize=9.5, fontweight="bold", color="#991B1B")

    iso_zone = FancyBboxPatch((10.6, 4.95), 4.05, 3.45, boxstyle="round,pad=0.05",
                              facecolor="#ECFDF5", edgecolor="#059669", linewidth=1.5, linestyle="--", zorder=1)
    ax.add_patch(iso_zone)
    ax.text(10.8, 8.18, "LOW-NOISE SENSOR ZONE (Bow Boom >0.8 m)",
            ha="left", va="center", fontsize=9.2, fontweight="bold", color="#065F46")

    # Power blocks
    draw_box(ax, 0.65, 6.95, 2.35, 1.1, "6S Li-Po Battery", "22.2 V | 20 Ah | 444 Wh\nXT90 Connector", fc="#FEF3C7", ec="#B45309")
    draw_box(ax, 3.65, 6.95, 2.4, 1.1, "60A Fuse + E-Stop", "Marine Kill Switch\nEmergency Power Cutoff", fc="#FEE2E2", ec="#DC2626")
    draw_box(ax, 6.75, 6.95, 2.9, 1.1, "PDB + Power Module", "VBAT & Current Sense\nADC -> Pixhawk POWER1", fc="#FFF7ED", ec="#EA580C")

    # Regulators
    draw_box(ax, 4.1, 5.15, 2.55, 1.05, "Buck Regulator", "22.2 V -> 5.1 V (5 A)\nFeeds RPi 5 & Pixhawk", fc="#FEF9C3", ec="#CA8A04")
    draw_box(ax, 7.25, 5.15, 2.4, 1.05, "3.3 V LDO Rail", "Low-Noise Regulated\nFeeds RM3100 & LoRa", fc="#FEF9C3", ec="#CA8A04")

    # Propulsion
    draw_box(ax, 0.75, 2.75, 2.5, 1.05, "Marine ESC (Left)", "30-40 A Bidirectional\nVBAT + PWM MAIN OUT 1", fc="#F1F5F9", ec="#334155")
    draw_box(ax, 3.85, 2.75, 2.5, 1.05, "Marine ESC (Right)", "30-40 A Bidirectional\nVBAT + PWM MAIN OUT 3", fc="#F1F5F9", ec="#334155")
    draw_box(ax, 0.75, 0.85, 2.5, 1.05, "BLDC Thruster (Port)", "3-Phase U/V/W\nMCR >= 55 N", fc="#E2E8F0", ec="#1E293B")
    draw_box(ax, 3.85, 0.85, 2.5, 1.05, "BLDC Thruster (Stbd)", "3-Phase U/V/W\nMCR >= 55 N", fc="#E2E8F0", ec="#1E293B")

    # Controllers
    draw_box(ax, 7.35, 2.7, 3.1, 1.45, "Pixhawk Flight Controller", "ArduPilot Rover | 9-DOF IMU\nPOWER1 | TELEM2 | GPS1 | MAIN 1,3", fc="#EEF2FF", ec="#4338CA")
    draw_box(ax, 11.1, 2.7, 3.35, 1.45, "Raspberry Pi 5", "GPIO14/15 (UART MAVLink)\nSPI0 (RM3100) | SPI1/UART (LoRa)", fc="#EFF6FF", ec="#1D4ED8")

    # Sensors & Comms
    draw_box(ax, 7.55, 0.8, 2.7, 1.05, "GPS + Ext Compass", "UART + I2C Mast\n-> Pixhawk GPS1", fc="#ECFEFF", ec="#0891B2")
    draw_box(ax, 11.0, 6.75, 3.2, 1.05, "PNI RM3100 Magnetometer", "3.3V | SPI0 (MOSI/MISO/SCLK/CS0)\nGPIO25 DRDY | Shielded Cable", fc="#D1FAE5", ec="#059669")
    draw_box(ax, 11.0, 5.25, 3.2, 1.05, "LoRa Radio Module", "3.3V | SX1278/SX1262\nSPI1/UART + SMA Whip Antenna", fc="#FAF5FF", ec="#7E22CE")

    # Wiring Arrows
    draw_arrow(ax, 3.0, 7.5, 3.65, 7.5, color="#DC2626", label="22.2V", style="->", lw=2.5)
    draw_arrow(ax, 6.05, 7.5, 6.75, 7.5, color="#DC2626", label="22.2V", style="->", lw=2.5)
    # VBAT to ESCs (routed cleanly left of regulators)
    draw_arrow(ax, 6.75, 7.1, 1.8, 3.8, color="#DC2626", label="22.2V VBAT", style="->", lw=2.0, rad=0.20, label_offset=(-0.95, 0.15))
    draw_arrow(ax, 6.85, 6.95, 4.4, 3.8, color="#DC2626", label="22.2V VBAT", style="->", lw=2.0, rad=0.35, label_offset=(-1.75, -0.45))
    # ESCs to Motors
    draw_arrow(ax, 2.0, 2.75, 2.0, 1.9, color="#B91C1C", label="U/V/W", style="->", lw=2.2)
    draw_arrow(ax, 5.1, 2.75, 5.1, 1.9, color="#B91C1C", label="U/V/W", style="->", lw=2.2)
    # Power to Regulators & Logic
    draw_arrow(ax, 7.2, 6.95, 5.4, 6.2, color="#EA580C", label="22.2V", style="->", lw=2.0)
    draw_arrow(ax, 6.65, 5.65, 7.25, 5.65, color="#CA8A04", label="5V", style="->", lw=1.8)
    draw_arrow(ax, 5.4, 5.15, 8.4, 4.15, color="#CA8A04", label="5.0V", style="->", lw=1.8)
    draw_arrow(ax, 6.65, 5.3, 12.1, 4.15, color="#CA8A04", label="5.1V 5A", style="->", lw=1.8, rad=-0.12)
    draw_arrow(ax, 9.65, 5.75, 11.0, 7.25, color="#059669", label="3.3V", style="->", lw=1.6)
    draw_arrow(ax, 9.65, 5.55, 11.0, 5.75, color="#7E22CE", label="3.3V", style="->", lw=1.6)

    # Signal lines
    draw_arrow(ax, 7.35, 3.65, 3.25, 3.55, color="#4338CA", label="PWM CH1", style="->", lw=1.7, rad=0.12, label_offset=(0.15, 0.35))
    draw_arrow(ax, 7.35, 3.15, 6.35, 3.15, color="#4338CA", label="PWM CH3", style="->", lw=1.7, label_offset=(0.0, -0.22))
    draw_arrow(ax, 8.9, 1.85, 8.9, 2.7, color="#0891B2", label="UART+I2C", style="<->", lw=1.7)
    draw_arrow(ax, 10.45, 3.42, 11.1, 3.42, color="#1D4ED8", label="MAVLink\n921600", style="<->", lw=1.9, label_offset=(0, 0.38))
    draw_arrow(ax, 13.4, 4.15, 13.4, 6.75, color="#059669", label="SPI0 + DRDY", style="<->", lw=1.8, rad=-0.22, label_offset=(0.65, 0))
    draw_arrow(ax, 12.2, 4.15, 12.2, 5.25, color="#7E22CE", label="SPI1/UART", style="<->", lw=1.8)

    # Legend
    ax.text(10.7, 1.35, "WIRE / BUS LEGEND:\n"
                        "• Red Thick: 22.2 V High-Current Propulsion Bus\n"
                        "• Gold/Amber: Regulated 5.1 V / 3.3 V Logic Rails\n"
                        "• Blue/Indigo: MAVLink UART & 50 Hz ESC PWM\n"
                        "• Green/Purple: Shielded SPI (RM3100) & LoRa RF",
            ha="left", va="center", fontsize=8.8, color="#1E293B",
            bbox=dict(boxstyle="round,pad=0.45", fc="#F8FAFC", ec="#94A3B8"))

    plt.tight_layout()
    fig.savefig(OUT_DIR / "circuit_schematic.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def generate_mechanical_layout():
    fig = plt.figure(figsize=(14, 8.5), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    fig.suptitle("MAATAS Catamaran Hull Structural & Mechanical Layout (PDR Fig. 2)",
                 fontsize=14.5, fontweight="bold", color="#0F172A", y=0.97)

    # Top View (Plan)
    ax1 = fig.add_axes([0.07, 0.50, 0.55, 0.38])
    ax1.set_xlim(-0.2, 1.55)
    ax1.set_ylim(-0.15, 0.95)
    ax1.set_aspect("equal")
    ax1.set_title("TOP VIEW (PLAN) — 1.20 m x 0.75 m", fontsize=10.5, fontweight="bold")
    ax1.grid(True, linestyle=":", alpha=0.4)

    # Pontoons (Port & Starboard, 1.20 m x 0.16 m)
    for y0 in [0.0, 0.59]:
        poly = patches.Polygon([
            (0.0, y0), (1.02, y0), (1.20, y0 + 0.08), (1.02, y0 + 0.16), (0.0, y0 + 0.16)
        ], closed=True, facecolor="#E2E8F0", edgecolor="#1E293B", lw=1.8)
        ax1.add_patch(poly)
    # Crossbars & Deck
    for xb in [0.22, 0.85]:
        ax1.add_patch(patches.Rectangle((xb, 0.08), 0.06, 0.59, fc="#94A3B8", ec="#334155", lw=1.2))
    ax1.add_patch(patches.Rectangle((0.32, 0.19), 0.48, 0.37, fc="#DBEAFE", ec="#1D4ED8", lw=1.6))
    ax1.text(0.56, 0.375, "Waterproof Bay\nPixhawk + RPi 5\n6S Li-Po + LoRa", ha="center", va="center", fontsize=7.5, fontweight="bold")
    # Bow magnetometer boom
    ax1.plot([0.80, 1.32], [0.375, 0.375], color="#059669", lw=3)
    ax1.add_patch(patches.Circle((1.34, 0.375), 0.04, fc="#10B981", ec="#065F46", lw=1.4))
    ax1.text(1.34, 0.47, "PNI RM3100\n(Bow Boom)", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#065F46")
    # Twin Thrusters at stern
    for yt in [0.08, 0.67]:
        ax1.add_patch(patches.Rectangle((-0.07, yt - 0.035), 0.07, 0.07, fc="#334155", ec="#0F172A"))
    ax1.text(0.03, 0.375, "Twin BLDC\nThrusters\n(Stern)", ha="left", va="center", fontsize=7.5, fontweight="bold")
    ax1.annotate("", xy=(0, -0.08), xytext=(1.20, -0.08), arrowprops=dict(arrowstyle="<->", color="#DC2626", lw=1.3))
    ax1.text(0.60, -0.11, "Overall Length: 1.20 m", ha="center", va="top", fontsize=8.5, color="#DC2626", fontweight="bold")

    # Side View (Elevation)
    ax2 = fig.add_axes([0.07, 0.08, 0.55, 0.33])
    ax2.set_xlim(-0.2, 1.55)
    ax2.set_ylim(-0.05, 0.50)
    ax2.set_aspect("equal")
    ax2.set_title("SIDE VIEW (ELEVATION) — Overall Height 0.35 m", fontsize=10.5, fontweight="bold")
    ax2.grid(True, linestyle=":", alpha=0.4)
    ax2.axhline(0.10, color="#0284C7", linestyle="--", lw=1.4, label="Waterline")
    ax2.add_patch(patches.Polygon([(0.0, 0.0), (1.05, 0.0), (1.20, 0.14), (1.12, 0.18), (0.0, 0.18)],
                                  closed=True, fc="#E2E8F0", ec="#1E293B", lw=1.8))
    ax2.add_patch(patches.Rectangle((0.32, 0.18), 0.48, 0.17, fc="#DBEAFE", ec="#1D4ED8", lw=1.6))
    ax2.plot([0.45, 0.45], [0.35, 0.45], color="#0891B2", lw=2)
    ax2.add_patch(patches.Circle((0.45, 0.46), 0.02, fc="#0891B2", ec="#0E7490"))
    ax2.text(0.49, 0.45, "GPS Mast", fontsize=7.5, color="#0E7490", fontweight="bold")
    ax2.plot([0.70, 0.70], [0.35, 0.47], color="#7E22CE", lw=1.8)
    ax2.text(0.73, 0.45, "LoRa Ant.", fontsize=7.5, color="#7E22CE", fontweight="bold")
    ax2.add_patch(patches.Rectangle((-0.07, 0.02), 0.07, 0.08, fc="#334155", ec="#0F172A"))
    ax2.text(1.22, 0.11, "Waterline\n(Draft ~0.10 m)", fontsize=7.5, color="#0284C7", fontweight="bold")

    # Front View (Cross Section)
    ax3 = fig.add_axes([0.66, 0.25, 0.30, 0.52])
    ax3.set_xlim(-0.1, 0.85)
    ax3.set_ylim(-0.05, 0.55)
    ax3.set_aspect("equal")
    ax3.set_title("FRONT VIEW — Beam 0.75 m", fontsize=10.5, fontweight="bold")
    ax3.grid(True, linestyle=":", alpha=0.4)
    ax3.axhline(0.10, color="#0284C7", linestyle="--", lw=1.4)
    ax3.add_patch(patches.Rectangle((0.0, 0.0), 0.16, 0.18, fc="#E2E8F0", ec="#1E293B", lw=1.8))
    ax3.add_patch(patches.Rectangle((0.59, 0.0), 0.16, 0.18, fc="#E2E8F0", ec="#1E293B", lw=1.8))
    ax3.add_patch(patches.Rectangle((0.04, 0.18), 0.67, 0.04, fc="#94A3B8", ec="#334155", lw=1.3))
    ax3.add_patch(patches.Rectangle((0.18, 0.22), 0.39, 0.13, fc="#DBEAFE", ec="#1D4ED8", lw=1.6))
    ax3.text(0.08, 0.09, "0.16 m\nx\n0.18 m", ha="center", va="center", fontsize=7.5, fontweight="bold")
    ax3.text(0.67, 0.09, "0.16 m\nx\n0.18 m", ha="center", va="center", fontsize=7.5, fontweight="bold")
    ax3.text(0.375, 0.285, "Electronics\nEnclosure", ha="center", va="center", fontsize=7.8, fontweight="bold")
    ax3.annotate("", xy=(0.0, 0.45), xytext=(0.75, 0.45), arrowprops=dict(arrowstyle="<->", color="#DC2626", lw=1.3))
    ax3.text(0.375, 0.47, "Overall Beam: 0.75 m", ha="center", va="bottom", fontsize=8.5, color="#DC2626", fontweight="bold")

    fig.savefig(OUT_DIR / "catamaran_mechanical_layout.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    generate_system_architecture()
    generate_circuit_schematic()
    generate_mechanical_layout()
    print("Generated diagrams successfully in:", OUT_DIR)
