#!/usr/bin/env python3
"""Generate publication-quality figures for the manuscript strictly from archived
JSON certificates (zero hardcoded result arrays) with TrueType (Type 42) fonts,
sized near final text width (7.0 in) so all labels render at >= 7 pt."""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(REPO_ROOT, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman", "Times"],
    "mathtext.fontset": "cm",
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "legend.fontsize": 7.3,
    "axes.linewidth": 0.75,
    "grid.linewidth": 0.4,
    "grid.alpha": 0.35,
})

# Load all data strictly from archived JSON certificates
ulp = json.load(open(os.path.join(REPO_ROOT, "certificates/unified_support_lp_ax.json")))
gr_cert = json.load(open(os.path.join(REPO_ROOT, "certificates/gr_clique_bounds_C148.json")))
min_anat = json.load(open(os.path.join(REPO_ROOT, "certificates/minimizer_anatomy_n75.json")))
lns_pol = json.load(open(os.path.join(REPO_ROOT, "certificates/lns_and_polishing_summary.json")))
incl_min = json.load(open(os.path.join(REPO_ROOT, "certificates/inclusion_minimal_prop_cores_10boards.json")))
p4_perc = json.load(open(os.path.join(REPO_ROOT, "phase4/percolation_thresholds.json")))
s12 = json.load(open(os.path.join(REPO_ROOT, "phase7/step1_2a_results.json")))

# Read F74_1 k=8 certified lower bound strictly from the archived UNSAT certificate
f1_k8_cert = json.load(open(os.path.join(REPO_ROOT, "phase2/dmin_F74_1_emb_0_0_k8_r12.json")))
assert f1_k8_cert["result"] == "UNSAT" and f1_k8_cert["target_k"] == 8, "Invalid F74_1 k=8 UNSAT certificate"
f1_k8_lb = int(f1_k8_cert["r"]) + 1

# Verify exact-search completion flags for r=2..8 and r=11 before plotting as exact
for r_ex in [2, 3, 4, 5, 6, 7, 8, 11]:
    rec = gr_cert["series"][str(r_ex)]
    assert rec.get("exact") is True, f"gr_clique_bounds_C148.json r={r_ex} is not marked exact!"

# Load all 10 strong forcing upper bounds directly from archived forcing certificates
FORCING_FILES = {
    "C148":  "phase4/forcing_set_C148_size67.json",
    "F74_0": "phase4/forcing_set_F74_0_emb_0_0_size65.json",
    "F74_1": "phase4/forcing_set_F74_1_emb_0_0_size65.json",
    "D90":   "phase7/forcing_set_n90_k168_direct_size87.json",
    "P90":   "phase7/forcing_set_n90_k172_pad89_size90.json",
    "D92":   "phase7/forcing_set_n92_k172_direct_size91.json",
    "P92":   "certificates/forcing_set_P92_size92.json",
    "D94":   "phase7/forcing_set_n94_k180_direct_size92.json",
    "D96":   "phase7/forcing_set_n96_k184_direct_size96.json",
    "D98":   "phase7/forcing_set_n98_k188_direct_size92.json",
}
forcing_ub = {}
for lbl, rel in FORCING_FILES.items():
    fj = json.load(open(os.path.join(REPO_ROOT, rel)))
    pts = fj.get("C_points") or fj.get("anchor_points") or fj.get("C_pts") or fj.get("forcing_set") or fj.get("points") or fj.get("C")
    forcing_ub[lbl] = len(pts)

# =============================================================================
# Figure 1: Support-Restricted LP Excess (n=75) & Gap-to-Ceiling (n=90--98)
# =============================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.65), gridspec_kw={"wspace": 0.30})

rs_a = np.array(list(range(2, 11)), dtype=float)
# Small horizontal offsets (-0.08, 0, +0.08) + hollow/filled markers so post-saturation overlaps stay visible
styles_75 = [
    ("C148",  r"$C_{148}$",   "#1f5aa6", "o", "-",  -0.08, "full"),
    ("F74_0", r"$F_{74,0}$",  "#c62828", "s", "--",  0.00, "none"),
    ("F74_1", r"$F_{74,1}$",  "#2e7d32", "^", ":",  +0.08, "full"),
]
for key, name, col, mk, ls, dx, fs in styles_75:
    by_r = ulp[key]["by_r"]
    r_sat = ulp[key]["r_sat"]
    ys = [by_r[str(int(r))]["k_LP_ax"] - r for r in rs_a]
    ax1.plot(rs_a + dx, ys, label=rf"{name} ($r_{{\mathrm{{sat}}}}={r_sat}$)",
             color=col, marker=mk, fillstyle=fs, markeredgewidth=1.0,
             linestyle=ls, markersize=4.3, linewidth=1.35)

delta_75 = ulp["C148"]["Delta"]
ax1.axhline(0.0, color="#555555", linestyle="-.", linewidth=0.85, label=r"Rigidity ($k_{\mathrm{LP}}^{\mathrm{ax}}=r$)")
ax1.axhline(1.0, color="#8d6e63", linestyle="--", linewidth=0.85, label=r"Augm. ($k_{\mathrm{LP}}^{\mathrm{ax}}=r+1$)")
ax1.axhline(float(delta_75), color="#000000", linestyle=":", linewidth=0.85, label=rf"Ceiling ($\Delta={delta_75}$)")
ax1.set_xlabel(r"Deletion budget $r$")
ax1.set_ylabel(r"LP excess $k_{\mathrm{LP}}^{\mathrm{ax}}(S,r) - r$")
ax1.set_title(rf"(a) Support-LP excess on $G_{{75}}$ ($\Delta={delta_75}$)")
ax1.set_xticks(range(2, 11))
ax1.set_ylim(-2.15, 2.35)
ax1.grid(True)
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=True,
           framealpha=0.95, edgecolor="#cccccc", columnspacing=0.9, handlelength=1.8)

rs_b = np.array(list(range(2, 11)), dtype=float)
styles_90 = [
    ("D90", r"$\mathsf{D}_{90}$", "#1f5aa6", "o", "-",  -0.12, "full"),
    ("P90", r"$\mathsf{P}_{90}$", "#00838f", "s", "--", -0.08, "none"),
    ("D92", r"$\mathsf{D}_{92}$", "#c62828", "^", "-.", -0.04, "full"),
    ("P92", r"$\mathsf{P}_{92}$", "#6a1b9a", "D", ":",   0.00, "none"),
    ("D94", r"$\mathsf{D}_{94}$", "#ef6c00", "v", "-",  +0.04, "full"),
    ("D96", r"$\mathsf{D}_{96}$", "#2e7d32", "P", "--", +0.08, "none"),
    ("D98", r"$\mathsf{D}_{98}$", "#4e342e", "X", "-.", +0.12, "full"),
]
for key, name, col, mk, ls, dx, fs in styles_90:
    by_r = ulp[key]["by_r"]
    Delta = ulp[key]["Delta"]
    r_sat = ulp[key]["r_sat"]
    ys = [(r + Delta) - by_r[str(int(r))]["k_LP_ax"] for r in rs_b]
    ax2.plot(rs_b + dx, ys, label=rf"{name} ($\Delta={Delta}, r_{{\mathrm{{sat}}}}={r_sat}$)",
             color=col, marker=mk, fillstyle=fs, markeredgewidth=0.95,
             linestyle=ls, markersize=4.0, linewidth=1.25, alpha=0.92)

ax2.axhline(0.0, color="#000000", linestyle=":", linewidth=0.85)
ax2.set_xlabel(r"Deletion budget $r$")
ax2.set_ylabel(r"Gap $(r+\Delta) - k_{\mathrm{LP}}^{\mathrm{ax}}(S,r)$")
ax2.set_title("(b) Convergence to ceiling ($n = 90$\u2013$98$)")
ax2.set_xticks(range(2, 11))
ax2.set_ylim(-0.6, 13.8)
ax2.grid(True)
ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=True,
           framealpha=0.95, edgecolor="#cccccc", columnspacing=0.7, handlelength=1.6)

fig.savefig(os.path.join(FIG_DIR, "fig1_lp_saturation.pdf"), bbox_inches="tight", pad_inches=0.04)
fig.savefig(os.path.join(FIG_DIR, "fig1_lp_saturation.png"), dpi=220, bbox_inches="tight", pad_inches=0.04)
plt.close(fig)

# =============================================================================
# Figure 2: Exact d_min(S, k) Curve & Certified omega(G_r(C_148)) vs k_max
# =============================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.65), gridspec_kw={"wspace": 0.30})

ks_18 = np.array(list(range(1, 9)), dtype=float)
d_c148 = [min_anat["C148"][str(k)]["d"] for k in range(1, 9)]
d_f0   = [min_anat["F74_0"][str(k)]["d"] for k in range(1, 9)]
ks_17  = np.array(list(range(1, 8)), dtype=float)
d_f1   = [min_anat["F74_1"][str(k)]["d"] for k in range(1, 8)]

ax1.plot(ks_18, ks_18, color="#777777", linestyle=":", linewidth=1.0, label=r"Boundary $d=k$")
ax1.plot(ks_18 - 0.09, d_c148, color="#1f5aa6", marker="o", linestyle="-",  markersize=4.4, linewidth=1.4, label=r"$C_{148}$ (exact $k \leq 8$)")
ax1.plot(ks_18,        d_f0,   color="#c62828", marker="s", linestyle="--", markersize=4.2, linewidth=1.35, label=r"$F_{74,0}$ (exact $k \leq 8$)")
ax1.plot(ks_17 + 0.09, d_f1,   color="#2e7d32", marker="^", linestyle="-.", markersize=4.5, linewidth=1.35, label=r"$F_{74,1}$ (exact $k \leq 7$)")
ax1.scatter([8.09], [f1_k8_lb], facecolors="none", edgecolors="#2e7d32", marker="^", s=42, linewidths=1.4, zorder=6,
            label=rf"$F_{{74,1}}$ LB ($\geq {f1_k8_lb}$)")
ax1.annotate("", xy=(8.09, f1_k8_lb + 1.0), xytext=(8.09, f1_k8_lb + 0.2),
             arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=1.2))
ax1.text(7.72, f1_k8_lb + 0.45, rf"$\geq {f1_k8_lb}$", color="#2e7d32", fontsize=7.8, ha="right", va="center", fontweight="bold")

ax1.set_xlabel(r"Added points $k$")
ax1.set_ylabel(r"Minimum deletion cost $d_{\min}(S,k)$")
ax1.set_title(r"(a) Exact deletion cost $d_{\min}(S,k)$ on $G_{75}$")
ax1.set_xticks(range(1, 9))
ax1.set_ylim(0.5, 14.6)
ax1.grid(True)
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=True,
           framealpha=0.95, edgecolor="#cccccc", columnspacing=0.8, handlelength=1.6)

# Panel (b): omega(G_r(C148)) vs exact k_max(C148, r) strictly from certificates
rs_gr = list(range(2, 12))
kmax_c148 = [max((k for k in range(1, 9) if min_anat["C148"][str(k)]["d"] <= r), default=0) for r in rs_gr]
ax2.plot(rs_gr, kmax_c148, color="#1f5aa6", marker="o", linestyle="-", markersize=4.4, linewidth=1.4, label=r"Exact $k_{\max}(C_{148},r)$")

rs_exact_lo = [r for r in range(2, 9)]
om_exact_lo = [gr_cert["series"][str(r)]["omega_lb"] for r in rs_exact_lo]
ax2.plot(rs_exact_lo, om_exact_lo, color="#c62828", marker="s", linestyle="-", markersize=4.2, linewidth=1.4,
         label=r"Exact $\omega(G_r)$ ($r \leq 8$, $r=11$)")

for r_int in [9, 10]:
    lo = gr_cert["series"][str(r_int)]["omega_lb"]
    hi = gr_cert["series"][str(r_int)]["chi_ub"]
    lbl = r"Certified $[\omega_{\mathrm{LB}}, \chi_{\mathrm{UB}}]$ ($r=9,10$)" if r_int == 9 else None
    ax2.plot([r_int, r_int], [lo, hi], color="#ef6c00", linewidth=2.6, solid_capstyle="butt", zorder=5, label=lbl)
    ax2.scatter([r_int, r_int], [lo, hi], color="#ef6c00", marker="_", s=55, linewidths=1.8, zorder=6)
    y_txt = np.sqrt(lo * hi)
    ax2.text(r_int - 0.25, y_txt * 1.18, f"$[{lo},{hi}]$", color="#b84c00", fontsize=6.9, ha="right", va="bottom")

om_11 = gr_cert["series"]["11"]["omega_lb"]
kmax_11 = kmax_c148[-1]
ratio_11 = om_11 / kmax_11
ax2.scatter([11], [om_11], color="#c62828", marker="s", s=26, zorder=6)
ax2.text(10.85, om_11 * 1.15, f"{om_11}", color="#c62828", fontsize=7.3, ha="right", va="bottom", fontweight="bold")

# Place double-headed arrow at x=11.15 and ratio text cleanly to its LEFT inside the axes!
ax2.annotate("", xy=(11.15, om_11), xytext=(11.15, kmax_11),
             arrowprops=dict(arrowstyle="<->", color="#333333", lw=1.0))
ax2.text(10.92, np.sqrt(om_11 * kmax_11) * 0.92,
         rf"$\frac{{{om_11}}}{{{kmax_11}}} \approx {ratio_11:.1f}\times$",
         fontsize=7.6, va="center", ha="right", color="#222222",
         bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.85))

ax2.set_yscale("log")
ax2.set_xlabel(r"Deletion budget $r$")
ax2.set_ylabel(r"Set size (log scale)")
ax2.set_title(r"(b) Clique $\omega(G_r)$ vs. $k_{\max}$ on $C_{148}$")
ax2.set_xticks(rs_gr)
ax2.set_xlim(1.6, 11.75)
ax2.set_ylim(0.75, 780)
ax2.grid(True, which="both", alpha=0.3)
ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=1, frameon=True,
           framealpha=0.95, edgecolor="#cccccc", handlelength=1.7)

fig.savefig(os.path.join(FIG_DIR, "fig2_dmin_and_clique_gap.pdf"), bbox_inches="tight", pad_inches=0.04)
fig.savefig(os.path.join(FIG_DIR, "fig2_dmin_and_clique_gap.png"), dpi=220, bbox_inches="tight", pad_inches=0.04)
plt.close(fig)

# =============================================================================
# Figure 3: Logged C4-Orbit LNS Outcomes & Forcing/Propagation Scaling (All 10 Boards)
# =============================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.65), gridspec_kw={"wspace": 0.28})

keep_levels = ["26", "20", "18", "16", "13", "10"]
lns_by_k = lns_pol["c4_lns_padded_summary_by_keep"]
x_pos = np.arange(len(keep_levels))

def fmt_pct(val):
    return f"{val:.1f}%" if abs(val - round(val)) > 1e-6 else f"{int(round(val))}%"

x_lbls = [f"{k}/40\n({fmt_pct(lns_by_k[k]['frac_pct'])})" for k in keep_levels]

opt_cnt = np.array([lns_by_k[k]["optimal_trapped"] for k in keep_levels])
tl_cnt  = np.array([lns_by_k[k]["time_limit"] for k in keep_levels])
tw_cnt  = np.array([lns_by_k[k]["too_wide"] for k in keep_levels])

ax1.set_axisbelow(True)
ax1.grid(True, axis="y")
w = 0.56
lbl_opt = lbl_tl = lbl_tw = False
for idx in range(len(keep_levels)):
    bot = 0
    if opt_cnt[idx] > 0:
        ax1.bar(x_pos[idx], opt_cnt[idx], w, bottom=bot, color="#1f5aa6", edgecolor="#102a52", linewidth=0.65,
                label=(r"$\mathtt{OPTIMAL}=160$" if not lbl_opt else None))
        lbl_opt = True; bot += opt_cnt[idx]
    if tl_cnt[idx] > 0:
        ax1.bar(x_pos[idx], tl_cnt[idx], w, bottom=bot, color="#ef6c00", edgecolor="#8a3c00", linewidth=0.65,
                label=(r"Time-limit ($\mathtt{FEASIBLE}$)" if not lbl_tl else None))
        lbl_tl = True; bot += tl_cnt[idx]
    if tw_cnt[idx] > 0:
        ax1.bar(x_pos[idx], tw_cnt[idx], w, bottom=bot, color="#90a4ae", edgecolor="#455a64", linewidth=0.65,
                label=(r"$\mathtt{TOO\_WIDE}$ ($>350$)" if not lbl_tw else None))
        lbl_tw = True; bot += tw_cnt[idx]
    ax1.text(x_pos[idx], bot + 0.25, f"{int(bot)}", ha="center", va="bottom", fontsize=7.6, color="#333333")

total_lns_trials = int(sum(opt_cnt + tl_cnt + tw_cnt))
ax1.set_xticks(x_pos)
ax1.set_xticklabels(x_lbls)
ax1.set_xlabel(r"Retained $C_4$-orbits $k_{\mathrm{keep}}/40$")
ax1.set_ylabel("Number of trials")
ax1.set_title(f"(a) Logged $C_4$-orbit LNS ({total_lns_trials} trials)")
ax1.set_ylim(0, 10.8)
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2, frameon=True,
           framealpha=0.95, edgecolor="#cccccc", columnspacing=0.8)

# Panel (b): Unconnected markers for all 10 boards (zero hardcoded arrays!)
board_specs = [
    ("C148",  r"$C_{148}$",         p4_perc["C148"]["fc_prop_upper"]),
    ("F74_0", r"$F_{74,0}$",        p4_perc["F74_0_emb_0_0"]["fc_prop_upper"]),
    ("F74_1", r"$F_{74,1}$",        p4_perc["F74_1_emb_0_0"]["fc_prop_upper"]),
    ("D90",   r"$\mathsf{D}_{90}$", s12["n90_k168_direct"]["percolation_rowcol"]["prefix_ub"]),
    ("P90",   r"$\mathsf{P}_{90}$", s12["n90_k172_pad89"]["percolation_rowcol"]["prefix_ub"]),
    ("D92",   r"$\mathsf{D}_{92}$", s12["n92_k172_direct"]["percolation_rowcol"]["prefix_ub"]),
    ("P92",   r"$\mathsf{P}_{92}$", s12["n92_k174_pad91"]["percolation_rowcol"]["prefix_ub"]),
    ("D94",   r"$\mathsf{D}_{94}$", s12["n94_k180_direct"]["percolation_rowcol"]["prefix_ub"]),
    ("D96",   r"$\mathsf{D}_{96}$", s12["n96_k184_direct"]["percolation_rowcol"]["prefix_ub"]),
    ("D98",   r"$\mathsf{D}_{98}$", s12["n98_k188_direct"]["percolation_rowcol"]["prefix_ub"]),
]

xb = np.arange(len(board_specs), dtype=float)
fc_pct   = [100.0 * forcing_ub[k] / ulp[k]["N"] for k, _, _ in board_specs]
min_pct  = [100.0 * incl_min["boards"][k]["minimal_core_size"] / ulp[k]["N"] for k, _, _ in board_specs]
pref_pct = [100.0 * pref / ulp[k]["N"] for k, _, pref in board_specs]

ax2.set_axisbelow(True)
ax2.grid(True, axis="y")
for i in range(len(board_specs)):
    ax2.plot([xb[i], xb[i]], [min(fc_pct[i], min_pct[i]), pref_pct[i]], color="#cfd8dc", linewidth=1.3, zorder=2)

# Small horizontal offsets (-0.14 for U(S), +0.14 for c_inc) + hollow triangle so nearby values (e.g. F74_0 65 vs 64, P90 90 vs 92) remain distinct
ax2.scatter(xb,        pref_pct, color="#c62828", marker="s", s=26, zorder=4, label=r"Prefix core $c_{\mathrm{pref}}/N$")
ax2.scatter(xb + 0.14, min_pct,  facecolors="none", edgecolors="#2e7d32", marker="^", s=34, linewidths=1.3, zorder=5, label=r"Minimal core $c_{\mathrm{inc}}/N$")
ax2.scatter(xb - 0.14, fc_pct,   color="#1f5aa6", marker="o", s=26, zorder=4, label=r"Forcing UB $U(S)/N$")

ax2.set_xticks(xb)
ax2.set_xticklabels([lbl for _, lbl, _ in board_specs], rotation=35, ha="right", fontsize=7.6)
ax2.set_ylabel(r"Fraction of $N$ (%)")
ax2.set_title(r"(b) Forcing & propagation (10 boards)")
ax2.set_ylim(38, 98)
ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2, frameon=True,
           framealpha=0.95, edgecolor="#cccccc", columnspacing=0.8)

fig.savefig(os.path.join(FIG_DIR, "fig3_forcing_cliff_and_scaling.pdf"), bbox_inches="tight", pad_inches=0.04)
fig.savefig(os.path.join(FIG_DIR, "fig3_forcing_cliff_and_scaling.png"), dpi=220, bbox_inches="tight", pad_inches=0.04)
plt.close(fig)

print("Generated all 3 figures cleanly from JSON certificates with Type 42 fonts!")
