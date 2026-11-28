"""Regenerates paper Figures 3 and 4 from the aggregate outputs in results/.
Run from the repository root: python code/figures/make_paper_figures.py (writes to figures/)."""
import os; os.makedirs("figures", exist_ok=True)
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"serif","font.serif":["Nimbus Roman","Times New Roman","DejaVu Serif"],
    "font.size":10,"axes.titlesize":10,"axes.labelsize":10,"xtick.labelsize":9.5,"ytick.labelsize":9.5,
    "legend.fontsize":9,"pdf.fonttype":42,"axes.spines.top":False,"axes.spines.right":False})
TEAL,ORANGE,GRAY="#176B78","#C8553D","#7A7A7A"
E=pd.read_csv("results/primary/all_estimates_for_figures.csv")
W=4.75
# Fig 3: primary contrasts
lab={"lectura2":"Reading 1–3 times","lectura3":"Reading 4–6 times","lectura4":"Reading every day","libros":"≥10 visible books"}
fig,ax=plt.subplots(figsize=(W,2.6))
terms=list(lab)
for k,(mod,col,mk,off,name) in enumerate([("M1 ponderado",GRAY,"o",0.15,"M1 (without preschool vocabulary)"),("M2 ponderado",TEAL,"s",-0.15,"M2 (primary)")]):
    d=E[E.modelo==mod].set_index("termino").loc[terms]
    y=np.arange(len(terms))[::-1]+off
    ax.errorbar(d.b,y,xerr=[d.b-d.li,d.ls-d.b],fmt=mk,color=col,mfc=col if k else "white",ms=6,capsize=3,lw=1.4,label=name)
ax.axvline(0,ls="--",color="black",lw=.8)
ax.set_yticks(np.arange(len(terms))[::-1]);ax.set_yticklabels([lab[t] for t in terms])
ax.set_xlabel("Adjusted difference in 2024 TVIP points (95% CI)")
ax.legend(loc="lower center",bbox_to_anchor=(0.45,1.0),ncol=2,frameon=False);ax.set_xlim(-0.6,4.6)
fig.tight_layout();fig.savefig("figures/fig_primary.pdf",bbox_inches="tight",pad_inches=0.03)
# Fig 4: daily reading and books across 11 specifications
order=[("M1 ponderado","S1 Survey M1","sv"),("M2 ponderado","S2 Survey M2 (primary)","pr"),
 ("M2 sin ponderar HC3","S3 Unweighted, linked sample","uw"),("M2 sin ponderar mismo dominio","S4 Unweighted, primary domain","uw"),
 ("Puntaje bruto ponderado","S5 Raw 2024 score†","sv"),("Ajuste TVIP 2017 ponderado","S6 + 2017 vocabulary","sv"),
 ("M2 splines naturales","S7 Natural splines","sv"),("M2 submuestra WAIS","S8 Caregiver subset","sv"),
 ("M2 mas WAIS 2010","S9 + caregiver vocabulary","sv"),("IPW seleccion bootstrap","S10 Selection IPW","uw"),
 ("M2 imputacion categorica HC3","S11 Covariate imputation","uw")]
fig,axs=plt.subplots(1,2,figsize=(W,3.2),sharey=True,gridspec_kw={"wspace":0.08})
for ax,term,title in [(axs[0],"lectura4","Daily vs never"),(axs[1],"libros","≥10 books vs not")]:
    for i,(m,name,kind) in enumerate(order):
        r=E[(E.modelo==m)&(E.termino==term)].iloc[0];y=len(order)-1-i
        col={"sv":TEAL,"pr":ORANGE,"uw":GRAY}[kind];mk={"sv":"o","pr":"D","uw":"s"}[kind]
        ax.errorbar(r.b,y,xerr=[[r.b-r.li],[r.ls-r.b]],fmt=mk,color=col,ms=5,capsize=2.5,lw=1.3)
        ax.text(4.55,y,f"{int(r.n):,}",va="center",ha="right",fontsize=7.5,color="#444") if term=="libros" else None
    prim=E[(E.modelo=="M2 ponderado")&(E.termino==term)].b.iloc[0]
    ax.axvline(0,ls="--",color="black",lw=.8);ax.axvline(prim,ls=":",color=ORANGE,lw=.9)
    ax.set_title(title);ax.set_xlim(-0.6,4.6);ax.set_xticks([0,1,2,3,4])
axs[0].set_yticks(range(len(order)));axs[0].set_yticklabels([o[1] for o in order][::-1],fontsize=8.5)
fig.supxlabel("Difference in 2024 TVIP points (nominal 95% CI); right column: n",fontsize=9.5,y=-0.03)
from matplotlib.lines import Line2D
h=[Line2D([],[],marker="D",color=ORANGE,ls="",label="Primary"),Line2D([],[],marker="o",color=TEAL,ls="",label="Survey-weighted"),Line2D([],[],marker="s",color=GRAY,ls="",label="Unweighted / IPW")]
fig.legend(handles=h,loc="upper center",ncol=3,frameon=False,bbox_to_anchor=(0.55,1.0))
fig.subplots_adjust(top=0.86);fig.savefig("figures/fig_sensitivity.pdf",bbox_inches="tight",pad_inches=0.03)
# Fig 5: LORO by region
R=pd.read_csv("results/exploratory/loro_by_region.csv")
fig,ax=plt.subplots(figsize=(W,2.35))
x=np.arange(len(R))
ax.vlines(x,R.RMSE_full,R.RMSE_mean,color="#BBBBBB",lw=1.5)
ax.plot(x,R.RMSE_mean,"o",color=GRAY,ms=6,label="Training-fold mean")
ax.plot(x,R.RMSE_basic,"^",color=TEAL,mfc="white",ms=5.5,label="Ridge, basic")
ax.plot(x,R.RMSE_full,"s",color=TEAL,ms=5.5,label="Ridge, all variables")
ax.set_xticks(x);ax.set_xticklabels(R.region.astype(str))
ax.set_xlabel("Held-out region (2012 code)");ax.set_ylabel("Out-of-region RMSE")
ax.legend(ncol=3,loc="upper center",frameon=False,bbox_to_anchor=(0.5,1.17));ax.set_ylim(11,18.8)
fig.tight_layout();fig.savefig("figures/fig_loro.pdf",bbox_inches="tight",pad_inches=0.03)
print("ok")
