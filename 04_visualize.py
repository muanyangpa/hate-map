"""전수 집계 결과 시각화 (8일차 대시보드 기반 프로토타입)"""
import json, math
import polars as pl
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from wordcloud import WordCloud
from pathlib import Path

FONT="/System/Library/Fonts/Supplemental/AppleGothic.ttf"
fm.fontManager.addfont(FONT)
plt.rcParams["font.family"]=fm.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"]=False
OUT=Path(__file__).resolve().parent/"outputs"

# 1) 범주별 분포 막대
cd=pl.read_csv(OUT/"category_distribution.csv")
fig,ax=plt.subplots(figsize=(9,4.5))
bars=ax.barh(cd["categories_kr"][::-1], cd["건수"][::-1], color="#c0392b")
ax.set_title("범주별 혐오 표현 분포 (K-MHaS 전수 108,851건)", fontsize=13, fontweight="bold")
ax.set_xlabel("라벨 부여 건수")
for b,v in zip(bars, cd["건수"][::-1]):
    ax.text(b.get_width()+150, b.get_y()+b.get_height()/2, f"{v:,}", va="center", fontsize=9)
plt.tight_layout(); plt.savefig(OUT/"fig1_distribution.png", dpi=130); plt.close()

# 2) 동시출현 히트맵
m=json.load(open(OUT/"cooccurrence_matrix.json")); cats=m["cats"]; M=m["matrix"]
import numpy as np
arr=np.array([[M[a][b] for b in cats] for a in cats])
fig,ax=plt.subplots(figsize=(7,6))
im=ax.imshow(arr, cmap="Reds")
ax.set_xticks(range(len(cats))); ax.set_xticklabels(cats, rotation=45, ha="right", fontsize=9)
ax.set_yticks(range(len(cats))); ax.set_yticklabels(cats, fontsize=9)
for i in range(len(cats)):
    for j in range(len(cats)):
        if arr[i,j]>0:
            ax.text(j,i,f"{arr[i,j]:,}",ha="center",va="center",
                    fontsize=7,color="white" if arr[i,j]>arr.max()*0.5 else "black")
ax.set_title("범주 동시출현 히트맵", fontsize=13, fontweight="bold")
plt.colorbar(im, fraction=0.046); plt.tight_layout(); plt.savefig(OUT/"fig2_heatmap.png", dpi=130); plt.close()

# 3) 동시출현 네트워크
co=pl.read_csv(OUT/"cooccurrence.csv")
angles={c:2*math.pi*i/len(cats) for i,c in enumerate(cats)}
pos={c:(math.cos(a),math.sin(a)) for c,a in angles.items()}
fig,ax=plt.subplots(figsize=(7,7)); ax.axis("off")
mx=co["건수"].max()
for r in co.iter_rows(named=True):
    if r["건수"]<300: continue
    x1,y1=pos[r["cat_a"]]; x2,y2=pos[r["cat_b"]]
    ax.plot([x1,x2],[y1,y2], color="#c0392b", alpha=0.25+0.55*r["건수"]/mx,
            linewidth=0.5+4*r["건수"]/mx, zorder=1)
cat_tot={c:0 for c in cats}
for r in co.iter_rows(named=True):
    cat_tot[r["cat_a"]]+=r["건수"]; cat_tot[r["cat_b"]]+=r["건수"]
for c,(x,y) in pos.items():
    ax.scatter([x],[y], s=300+cat_tot[c]/20, color="#34495e", zorder=2)
    ax.text(x*1.18,y*1.18,c,ha="center",va="center",fontsize=10,fontweight="bold")
ax.set_xlim(-1.5,1.5); ax.set_ylim(-1.5,1.5)
ax.set_title("범주 동시출현 네트워크 (≥300건)", fontsize=13, fontweight="bold")
plt.tight_layout(); plt.savefig(OUT/"fig3_network.png", dpi=130); plt.close()

# 4) 워드클라우드 (대표 4범주)
wc=json.load(open(OUT/"wordcloud.json"))
pick=["정치성향차별","연령차별","출신차별","외모차별"]
fig,axes=plt.subplots(2,2,figsize=(11,7))
for ax,c in zip(axes.flat,pick):
    w=WordCloud(font_path=FONT,background_color="white",width=440,height=300,
                colormap="Reds",prefer_horizontal=0.95).generate_from_frequencies(wc[c])
    ax.imshow(w); ax.axis("off"); ax.set_title(c,fontsize=12,fontweight="bold")
plt.suptitle("범주별 키워드 워드클라우드", fontsize=14, fontweight="bold")
plt.tight_layout(); plt.savefig(OUT/"fig4_wordcloud.png", dpi=130); plt.close()

print("[시각화 4종 생성 완료] fig1~fig4 png")
