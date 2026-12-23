"""Regenerate the three manuscript figures from the accompanying records."""
import json
import os
from fractions import Fraction
from pathlib import Path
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
    "font.serif": ["cmr10"],
    "axes.formatter.use_mathtext": True,
    "axes.unicode_minus": False,
    "mathtext.fontset": "cm",
    "font.size": 8.5,
    "axes.titlesize": 9.0,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
    "axes.linewidth": 0.75,
    "grid.linewidth": 0.4,
    "grid.alpha": 0.35,
})

# Load all data strictly from archived JSON certificates
ulp = json.load(open(os.path.join(REPO_ROOT, "certificates/unified_support_lp_ax.json")))
gr_cert = json.load(open(os.path.join(REPO_ROOT, "certificates/gr_clique_bounds_C148.json")))
min_anat = json.load(open(os.path.join(REPO_ROOT, "certificates/minimizer_anatomy_n75.json")))
incl_min = json.load(open(os.path.join(REPO_ROOT, "certificates/inclusion_minimal_prop_cores_10boards.json")))
examples = json.load(open(os.path.join(REPO_ROOT, "certificates/local_examples.json")))
min_anat["F74_1"]["8"] = {"d": len(examples["F74_1"]["R"])}

# Verify exact-search completion flags for r=2..11 before plotting as exact
for r_ex in range(2,12):
    rec = gr_cert["series"][str(r_ex)]
    assert rec.get("exact") is True, f"gr_clique_bounds_C148.json r={r_ex} is not marked exact!"

# The original ten tested subsets have separate forcing certificates.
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

# T148 has exact rational witnesses. Reconstruct the plotted support-LP
# objectives from their insertion weights, through the first saturation.
thomas = Path(REPO_ROOT, "thomas")
t_local = json.loads((thomas / "local.json").read_text())
t_core = json.loads((thomas / "core.json").read_text())
t_lp = json.loads((thomas / "thomas_lp.json").read_text())
t_size = len((thomas / "T148.txt").read_text().splitlines())
t_first = min(map(int, t_local["geometry"]["blockers"]))
t_values = {r: Fraction(0) for r in range(2, t_first)}
for r, cert in t_lp.items():
    if r.isdigit():
        t_values[int(r)] = Fraction(sum(w for _, w in cert["Y"]), cert["D"])
t_sat = min(r for r, value in t_values.items() if value == r + 2*75 - t_size)
ulp["T148"] = {
    "N": t_size, "r_sat": t_sat,
    "by_r": {str(r): {"k_LP_ax": float(value)} for r, value in t_values.items()},
}
min_anat["T148"] = t_local["12"]["best"]
incl_min["boards"]["T148"] = {
    "c_pref": t_core["c_pref"], "minimal_core_size": len(t_core["prefix"]["points"]),
}
forcing_ub["T148"] = t_core["forcing"]["size"]


def save(fig,stem):
    for suffix in (".pdf",".png"):
        fig.savefig(os.path.join(FIG_DIR,stem+suffix),dpi=220)
    plt.close(fig)


def series_plot(ax, x, y, marker, ink, title, size=4):
    # Keep every data point above crossing lines, including ties.
    ax.plot(x, y, lw=.9, color=ink, zorder=2)
    ax.plot(x, y, ls="none", marker=marker, ms=size, mec="white",
            mew=.4, color=ink, label=title, zorder=3)


colors = ["#174b7a","#b44321","#16765f","#7845a5"]
names = [r"$C_{148}$",r"$F_{74{,}0}$",r"$F_{74{,}1}$",r"$T_{148}$"]
keys = ["C148","F74_0","F74_1","T148"]
markers = "os^D"

# Stop at first saturation. Separate the seven larger boards vertically.
fig,(a,b)=plt.subplots(1,2,figsize=(6.1,2.77),gridspec_kw={"width_ratios":[1,1.08]})
fig.subplots_adjust(left=.085,right=.97,bottom=.18,top=.88,wspace=.37)
a.grid(axis="x", color="#dde3e8", lw=.4, zorder=0)
for key,title,ink,dx,m in zip(keys,names,colors,[-.27,-.09,.09,.27],markers):
    row = ulp[key]
    r = np.arange(2,row["r_sat"]+1)
    excess = [row["by_r"][str(i)]["k_LP_ax"]-i for i in r]
    series_plot(a, r+dx, excess, m, ink, title)
a.axhline(1,ls="--",lw=.8,color="#777777",zorder=1)
a.axhline(2,ls=":",lw=.8,color="#333333",zorder=1)
a.set(xticks=range(2,8),xlabel=r"Budget $r$",ylabel=r"LP excess over $r$",
      title=r"(a) Excess on $G_{75}$",ylim=(-2.22,2.35))
a.legend(loc="lower right",frameon=False,handlelength=1.3)
large=["D90","P90","D92","P92","D94","D96","D98"]
for j,key in enumerate(large):
    row=ulp[key]
    for r in range(2,row["r_sat"]+1):
        gap=r+row["Delta"]-row["by_r"][str(r)]["k_LP_ax"]
        b.text(r,j,"0" if r==row["r_sat"] else f"{gap:.1f}",ha="center",va="center",
               fontsize=8.5,color="white" if r==row["r_sat"] else "#163c55",
               bbox=dict(boxstyle="circle,pad=0.15",fc=colors[2],ec="none") if r==row["r_sat"] else None)
    if j%2==0:
        b.axhspan(j-.5,j+.5,fc="#eaf0f4",zorder=-1)
b.set(xticks=range(2,10),yticks=range(7),yticklabels=[rf"$\mathsf{{{k[0]}}}_{{{k[1:]}}}$" for k in large],
      xlim=(1.45,9.55),ylim=(6.5,-.5),xlabel=r"Budget $r$",title=r"(b) Gap to $r+\Delta$")
b.tick_params(length=0)
for sp in b.spines.values():
    sp.set_visible(False)
save(fig,"fig1_lp_saturation")

fig,(a,b)=plt.subplots(1,2,figsize=(6.1,3.15))
fig.subplots_adjust(left=.08,right=.985,bottom=.29,top=.89,wspace=.35)
ks=np.arange(1,9)
a.grid(axis="x", color="#dde3e8", lw=.4, zorder=0)
for key,name,ink,dx,m in zip(keys,names,colors,[-.27,-.09,.09,.27],markers):
    series_plot(a, ks+dx, [min_anat[key][str(k)]["d"] for k in ks], m, ink, name)
a.plot(ks,ks,":",color="#555555",lw=.9,label=r"$d=k$")
a.set(xticks=ks,xlabel=r"Insertions $k$",ylabel=r"Minimum deletions",title=r"(a) Exact costs on $G_{75}$",ylim=(0,14))
a.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.195),frameon=False,
         handlelength=1.1,handletextpad=.45,columnspacing=1.1)
rs=np.arange(2,12)
joint=[max(k for k in ks if min_anat["C148"][str(k)]["d"]<=r) for r in rs]
series_plot(b, rs-.18, joint, "o", colors[0], "Joint", size=4.5)
b.plot(rs,rs+ulp["C148"]["Delta"],"--",lw=1,color="#333333",label="Row bound")
series=gr_cert["series"]
series_plot(b, rs+.18, [series[str(r)]["omega_lb"] for r in rs], "s", colors[1], "Clique")
for r,x,y in [(9,5.25,92),(10,6.1,315)]:
    value=series[str(r)]["omega_lb"]
    b.annotate(str(value),xy=(r+.18,value),xytext=(x,y),fontsize=8.5,
               arrowprops=dict(arrowstyle="-",lw=.55))
omega=series["11"]["omega_lb"]
for y,ink in [(omega,colors[1]),(joint[-1],colors[0]),(11+ulp["C148"]["Delta"],"black")]:
    b.text(11.48,y,str(y),va="center",color=ink,fontsize=8.5)
b.set(yscale="log",xticks=rs,xlim=(1.5,12.85),ylim=(.75,750),title=r"(b) Bounds on $C_{148}$",xlabel=r"Budget $r$",ylabel="Set size (log scale)")
b.legend(ncol=2,loc="upper center",bbox_to_anchor=(.5,-.195),frameon=False,columnspacing=1.1,handlelength=1.4)
for ax in (a,b):
    ax.grid(axis="y")
save(fig,"fig2_dmin_and_clique_gap")

fig,ax2=plt.subplots(figsize=(6.1,2.3))
fig.subplots_adjust(left=.10,right=.99,top=.96,bottom=.25)
board_specs = list(zip(keys,names)) + [(k,rf"$\mathsf{{{k[0]}}}_{{{k[1:]}}}$") for k in large]
xb = np.arange(len(board_specs), dtype=float)
fc_pct   = [100.0 * forcing_ub[k] / ulp[k]["N"] for k, _ in board_specs]
min_pct  = [100.0 * incl_min["boards"][k]["minimal_core_size"] / ulp[k]["N"] for k, _ in board_specs]
pref_pct = [100.0 * incl_min["boards"][k]["c_pref"] / ulp[k]["N"] for k, _ in board_specs]

ax2.set_axisbelow(True)
ax2.grid(True, axis="y")
for i in range(len(board_specs)):
    ax2.plot([xb[i], xb[i]], [min_pct[i], pref_pct[i]], color="#cfd8dc", linewidth=1.3, zorder=2)

# Small horizontal offsets (-0.14 for U(S), +0.14 for c_inc) + hollow triangle so nearby values (e.g. F74_0 65 vs 64, P90 90 vs 92) remain distinct
ax2.scatter(xb,        pref_pct, color="#c62828", marker="s", s=26, zorder=4, label=r"Prefix $c_{\mathrm{pref}}/N$")
ax2.scatter(xb + 0.14, min_pct,  facecolors="none", edgecolors="#2e7d32", marker="^", s=34, linewidths=1.3, zorder=5, label=r"Pruned core $c_{\mathrm{inc}}/N$")
ax2.scatter(xb - 0.14, fc_pct,   color="#1f5aa6", marker="o", s=26, zorder=4, label=r"Tested subset $U/N$")

ax2.set_xticks(xb)
ax2.set_xticklabels([lbl for _, lbl in board_specs], fontsize=9)
ax2.set_ylabel(r"Fraction of $N$ (%)")

ax2.set_ylim(38, 98)
ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False,
           framealpha=0.95, edgecolor="#cccccc", columnspacing=0.8)

save(fig,"fig3_forcing_cliff_and_scaling")
