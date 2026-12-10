"""Render a 1280x720 3D simulation video (.mp4 + preview .gif) of the MAATAS Cooperative Multi-ASV mission."""

import json
from pathlib import Path
import sys

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
SIM_DIR = ROOT / "simulation"
SIM_DIR.mkdir(parents=True, exist_ok=True)


def catamaran_3d_patches(cx: float, cy: float, heading: float, color: str, scale: float = 28.0):
    """Build 3D catamaran hull polygons (twin pontoons + bridge deck) oriented at heading."""
    c, s = np.cos(heading), np.sin(heading)

    def rot(lx, ly, lz):
        return (cx + lx * c - ly * s, cy + lx * s + ly * c, lz)

    L = 1.20 * scale
    B = 0.75 * scale
    pw = 0.20 * scale
    ph = 0.18 * scale * 0.45

    polys = []
    # Port and Starboard pontoons
    for y_off in [-B * 0.38, B * 0.38]:
        x0, x1 = -L * 0.5, L * 0.5
        y0, y1 = y_off - pw * 0.5, y_off + pw * 0.5
        z0, z1 = 0.0, ph
        # Top face + side faces
        polys.append([rot(x0, y0, z1), rot(x1, y0, z1), rot(x1, y1, z1), rot(x0, y1, z1)])
        polys.append([rot(x0, y0, z0), rot(x1, y0, z0), rot(x1, y0, z1), rot(x0, y0, z1)])
        polys.append([rot(x0, y1, z0), rot(x1, y1, z0), rot(x1, y1, z1), rot(x0, y1, z1)])
    # Bridge deck
    dx0, dx1 = -L * 0.25, L * 0.22
    dy0, dy1 = -B * 0.35, B * 0.35
    dz = ph * 1.45
    polys.append([rot(dx0, dy0, dz), rot(dx1, dy0, dz), rot(dx1, dy1, dz), rot(dx0, dy1, dz)])

    pc = Poly3DCollection(polys, facecolors=color, edgecolors="#0F172A", linewidths=0.7, alpha=0.95, zorder=10)
    return pc


def render_3d_simulation(
    fps: int = 24,
    num_frames: int = 360,
    width: int = 1280,
    height: int = 720,
) -> None:
    df = pd.read_csv(RESULTS_DIR / "mission_telemetry.csv")
    packets = json.loads((RESULTS_DIR / "lora_packets.json").read_text(encoding="utf-8"))
    summary = json.loads((RESULTS_DIR / "mission_summary.json").read_text(encoding="utf-8"))

    tx, ty = summary["target_true_xy_m"]
    times = np.sort(df["time_s"].unique())
    frame_indices = np.linspace(0, len(times) - 1, num_frames).astype(int)
    selected_times = times[frame_indices]

    mp4_path = SIM_DIR / "maatas_3d_simulation.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(mp4_path), fourcc, fps, (width, height))

    asv_colors = {"ASV-1": "#2563EB", "ASV-2": "#059669", "ASV-3": "#9333EA"}
    # Precompute water mesh grid
    wx = np.linspace(0, 1000, 26)
    wy = np.linspace(0, 1000, 26)
    WX, WY = np.meshgrid(wx, wy)
    # Seabed dipole field intensity contours at z = -14
    R2 = (WX - tx) ** 2 + (WY - ty) ** 2
    MAG_Z = 50.0 / ((1.0 + R2 / (32.0 ** 2)) ** 1.5)

    gif_frames = []
    dpi = 100
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi)

    for fi, t_cur in enumerate(selected_times):
        fig.clf()
        fig.patch.set_facecolor("#0F172A")

        # Left 3D Scene
        ax3d = fig.add_axes([0.01, 0.04, 0.67, 0.90], projection="3d")
        ax3d.set_facecolor("#0F172A")
        ax3d.xaxis.pane.fill = False
        ax3d.yaxis.pane.fill = False
        ax3d.zaxis.pane.set_facecolor((0.06, 0.12, 0.22, 0.6))
        ax3d.grid(True, color="#1E293B", linestyle=":", linewidth=0.6)

        # Animated subtle surface wave plane at z = 0
        WZ = 0.6 * np.sin(0.025 * WX + fi * 0.18) * np.cos(0.025 * WY + fi * 0.12)
        ax3d.plot_surface(WX, WY, WZ, color="#0284C7", alpha=0.18, rstride=2, cstride=2, linewidth=0.2, edgecolors="#38BDF8")

        # Seabed plane at z = -14 with magnetic anomaly heatmap
        ax3d.plot_surface(WX, WY, np.full_like(WX, -14.0), facecolors=plt.cm.inferno(np.clip(MAG_Z / 50.0, 0, 1)),
                          alpha=0.55, rstride=1, cstride=1, shade=False)

        # Zone divider lines on surface
        for zx in [333.3, 666.7]:
            ax3d.plot([zx, zx], [0, 1000], [0.2, 0.2], color="#64748B", ls="--", lw=1.0, alpha=0.7)

        # Submerged Target Beacon + pulsing vertical dipole column
        pulse = 1.0 + 0.25 * np.sin(fi * 0.35)
        ax3d.scatter([tx], [ty], [-13.2], color="#EF4444", s=160 * pulse, marker="*", zorder=12)
        ax3d.plot([tx, tx], [ty, ty], [-13.5, 0.0], color="#F87171", ls=":", lw=1.6, alpha=0.8)

        # Trajectories and 3D ASV Catamarans
        cur_slice = df[df["time_s"] == t_cur]
        hist_slice = df[df["time_s"] <= t_cur]

        for aid, col in asv_colors.items():
            ah = hist_slice[hist_slice["asv_id"] == aid]
            ax3d.plot(ah["x_m"], ah["y_m"], np.full(len(ah), 0.3), color=col, lw=1.8, alpha=0.85)
            row = cur_slice[cur_slice["asv_id"] == aid].iloc[0]
            pc = catamaran_3d_patches(float(row["x_m"]), float(row["y_m"]), float(row["heading_rad"]), col, scale=32.0)
            ax3d.add_collection3d(pc)
            ax3d.text(float(row["x_m"]), float(row["y_m"]), 4.5, aid, color="white", fontsize=8, fontweight="bold", ha="center")

        # Active LoRa RF Transmission Arcs (within +-45 s of event)
        active_pkts = [p for p in packets if abs(p["timestamp_s"] - t_cur) <= 45.0]
        for p in active_pkts[-2:]:
            sx, sy = p["x_m"], p["y_m"]
            beam_col = "#10B981" if p["packet_type"] == "TARGET_CONFIRMED" else ("#F59E0B" if p["packet_type"] == "CANDIDATE_ANOMALY" else "#EF4444")
            for _, r2 in cur_slice.iterrows():
                if r2["asv_id"] != p["sender_id"]:
                    ax3d.plot([sx, float(r2["x_m"])], [sy, float(r2["y_m"])], [3.5, 3.5], color=beam_col, ls="--", lw=1.6, alpha=0.9)

        ax3d.set_xlim(0, 1000)
        ax3d.set_ylim(0, 1000)
        ax3d.set_zlim(-15, 16)
        ax3d.set_xlabel("East X (m)", color="#94A3B8", fontsize=8.5)
        ax3d.set_ylabel("North Y (m)", color="#94A3B8", fontsize=8.5)
        ax3d.set_zlabel("Depth / Elev (m)", color="#94A3B8", fontsize=8.5)
        ax3d.tick_params(colors="#94A3B8", labelsize=7.5)
        ax3d.view_init(elev=28 + 4 * np.sin(fi * 0.02), azim=-60 + 32 * (fi / num_frames))
        ax3d.set_title(f"MAATAS 3D Cooperative Multi-ASV Simulation   |   t = {t_cur:6.0f} s",
                       color="#F8FAFC", fontsize=12, fontweight="bold", pad=6)

        # Right Top HUD: Live RM3100 Magnetometer Plot
        ax_mag = fig.add_axes([0.71, 0.56, 0.27, 0.34])
        ax_mag.set_facecolor("#1E293B")
        for aid, col in asv_colors.items():
            ah = hist_slice[hist_slice["asv_id"] == aid]
            ax_mag.plot(ah["time_s"], ah["anomaly_nt"], color=col, lw=1.4, label=aid)
        ax_mag.axhline(22.0, color="#F59E0B", ls="--", lw=1.2, label="Threshold (22 nT)")
        ax_mag.set_xlim(0, max(times[-1], 100))
        ax_mag.set_ylim(0, 42)
        ax_mag.set_title("PNI RM3100 Anomaly Stream (nT)", color="#F8FAFC", fontsize=10, fontweight="bold")
        ax_mag.set_xlabel("Time (s)", color="#CBD5E1", fontsize=8)
        ax_mag.set_ylabel("|dB| (nT)", color="#CBD5E1", fontsize=8)
        ax_mag.tick_params(colors="#CBD5E1", labelsize=7.5)
        ax_mag.grid(True, color="#334155", alpha=0.5)
        ax_mag.legend(loc="upper left", fontsize=7.2, facecolor="#0F172A", edgecolor="#475569", labelcolor="white")

        # Right Bottom HUD: Fleet Status & LoRa Event Log
        ax_hud = fig.add_axes([0.71, 0.06, 0.27, 0.43])
        ax_hud.set_facecolor("#1E293B")
        ax_hud.set_xticks([])
        ax_hud.set_yticks([])
        for sp in ax_hud.spines.values():
            sp.set_edgecolor("#334155")

        lines = [
            "FLEET TELEMETRY (6S Li-Po + LoRa)",
            "-" * 40,
        ]
        for _, r2 in cur_slice.sort_values("asv_id").iterrows():
            lines.append(
                f"{r2['asv_id']} | {r2['state'][:14]:14s} | {r2['battery_v']:.2f}V | {r2['anomaly_nt']:4.1f}nT"
            )
        lines.append("")
        lines.append("RECENT LORA EVENTS:")
        lines.append("-" * 40)
        past_pkts = [p for p in packets if p["timestamp_s"] <= t_cur]
        if not past_pkts:
            lines.append("  Scanning assigned zones...")
        else:
            for p in past_pkts[-4:]:
                lines.append(f"  [{p['timestamp_s']:4.0f}s] {p['sender_id']}: {p['packet_type']}")
                lines.append(f"         @ ({p['x_m']:.0f}, {p['y_m']:.0f})m | {p['anomaly_nt']:.1f} nT")

        if any(p["packet_type"] == "TARGET_CONFIRMED" for p in past_pkts):
            lines.append("")
            lines.append(f"STATUS: TARGET CONFIRMED (Err {summary['localization_error_m']:.1f} m)")

        ax_hud.text(0.04, 0.95, "\n".join(lines), transform=ax_hud.transAxes, va="top", ha="left",
                    color="#E2E8F0", fontsize=7.8, family="monospace")

        fig.canvas.draw()
        buf = np.asarray(fig.canvas.buffer_rgba())
        rgb = buf[:, :, :3].copy()
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        writer.write(bgr)

        if fi % 6 == 0:
            gif_frames.append(Image.fromarray(rgb).resize((640, 360), Image.Resampling.LANCZOS))
        if fi == int(num_frames * 0.94):
            Image.fromarray(rgb).save(SIM_DIR / "maatas_3d_keyframe.png")

    writer.release()
    plt.close(fig)

    if gif_frames:
        gif_frames[0].save(
            SIM_DIR / "maatas_3d_preview.gif",
            save_all=True,
            append_images=gif_frames[1:],
            duration=140,
            loop=0,
        )
    print(f"Rendered 3D video: {mp4_path} ({mp4_path.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    render_3d_simulation()
