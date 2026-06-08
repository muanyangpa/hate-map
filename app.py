"""혐오의 지도 — Streamlit 대시보드 (8~10일차)
전수 집계 결과(outputs/)를 읽어 인터랙티브로 시각화한다. 원본 재집계는 하지 않는다.
실행: streamlit run app.py
"""
import json, math
from pathlib import Path
import polars as pl
import streamlit as st
import plotly.graph_objects as go
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from wordcloud import WordCloud

OUT = Path(__file__).resolve().parent / "outputs"
FONT = "/System/Library/Fonts/Supplemental/AppleGothic.ttf"
fm.fontManager.addfont(FONT)
plt.rcParams["font.family"] = fm.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
RED, DARK = "#c0392b", "#34495e"

st.set_page_config(page_title="혐오의 지도", page_icon="🗺️", layout="wide")


@st.cache_data
def load():
    cd = pl.read_csv(OUT / "category_distribution.csv")
    nl = pl.read_csv(OUT / "nlabels_distribution.csv")
    co = pl.read_csv(OUT / "cooccurrence.csv")
    mat = json.load(open(OUT / "cooccurrence_matrix.json"))
    kw = json.load(open(OUT / "distinctive_keywords.json"))
    wc = json.load(open(OUT / "wordcloud.json"))
    summ = json.load(open(OUT / "llm_issue_summary.json")) if (OUT / "llm_issue_summary.json").exists() else {}
    return cd, nl, co, mat, kw, wc, summ


cd, nl, co, mat, kw, wc, summ = load()
cats = cd["categories_kr"].to_list()          # 분포 내림차순 정렬된 범주
total_docs = int(nl["건수"].sum())
multi = int(nl.filter(pl.col("n_labels") >= 2)["건수"].sum())

st.title("🗺️ 혐오의 지도 (Hate Map)")
st.caption("K-MHaS 한국어 뉴스 댓글 전수 집계 + 로컬 LLM 요약 · "
           "“어떤 사회 집단이, 어떤 표현·맥락으로 혐오의 대상이 되는가”")

c1, c2, c3 = st.columns(3)
c1.metric("전체 댓글", f"{total_docs:,}건")
c2.metric("라벨 부여 합계", f"{int(cd['건수'].sum()):,}건")
c3.metric("다중 라벨 비율", f"{multi/total_docs*100:.1f}%")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["개요", "범주 동시출현", "변별 키워드", "워드클라우드", "LLM 심층요약"])

# ── 개요 ──────────────────────────────────────────────
with tab1:
    st.subheader("범주별 혐오 표현 분포 (전수 108,851건)")
    fig = go.Figure(go.Bar(
        x=cd["건수"].to_list()[::-1], y=cats[::-1], orientation="h",
        marker_color=RED, text=[f"{v:,}" for v in cd["건수"].to_list()[::-1]],
        textposition="outside"))
    fig.update_layout(height=420, margin=dict(l=10, r=40, t=10, b=10),
                      xaxis_title="라벨 부여 건수")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("댓글당 라벨 개수 분포")
    fig2 = go.Figure(go.Bar(
        x=[f"{n}개" for n in nl["n_labels"].to_list()], y=nl["건수"].to_list(),
        marker_color=DARK, text=[f"{v:,}" for v in nl["건수"].to_list()],
        textposition="outside"))
    fig2.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                       yaxis_title="댓글 수")
    st.plotly_chart(fig2, use_container_width=True)
    st.info("단일 라벨이 대부분이지만, 라벨 하나로는 드러나지 않는 범주 간 중첩이 실제로 존재한다.")

# ── 동시출현 ──────────────────────────────────────────
with tab2:
    cset = mat["cats"]; M = mat["matrix"]
    z = [[M[a][b] for b in cset] for a in cset]
    st.subheader("범주 동시출현 히트맵")
    fig = go.Figure(go.Heatmap(z=z, x=cset, y=cset, colorscale="Reds",
                               text=[[f"{v:,}" if v else "" for v in row] for row in z],
                               texttemplate="%{text}", hovertemplate="%{y} + %{x}: %{z}건<extra></extra>"))
    fig.update_layout(height=520, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("범주 동시출현 네트워크")
    thr = st.slider("최소 동시출현 건수(엣지 표시 기준)", 100, 2200, 300, 100)
    fig3, ax = plt.subplots(figsize=(6.5, 6.5)); ax.axis("off")
    ang = {c: 2 * math.pi * i / len(cset) for i, c in enumerate(cset)}
    pos = {c: (math.cos(a), math.sin(a)) for c, a in ang.items()}
    mx = co["건수"].max()
    for r in co.iter_rows(named=True):
        if r["건수"] < thr: continue
        x1, y1 = pos[r["cat_a"]]; x2, y2 = pos[r["cat_b"]]
        ax.plot([x1, x2], [y1, y2], color=RED, alpha=0.25 + 0.55 * r["건수"] / mx,
                linewidth=0.5 + 4 * r["건수"] / mx, zorder=1)
    tot = {c: 0 for c in cset}
    for r in co.iter_rows(named=True):
        tot[r["cat_a"]] += r["건수"]; tot[r["cat_b"]] += r["건수"]
    for c, (x, y) in pos.items():
        ax.scatter([x], [y], s=300 + tot[c] / 20, color=DARK, zorder=2)
        ax.text(x * 1.18, y * 1.18, c, ha="center", va="center", fontsize=10, fontweight="bold")
    ax.set_xlim(-1.5, 1.5); ax.set_ylim(-1.5, 1.5)
    st.pyplot(fig3); plt.close(fig3)

    st.subheader("동시출현 상위 쌍")
    st.dataframe(co.head(10), use_container_width=True)

# ── 변별 키워드 ───────────────────────────────────────
with tab3:
    st.subheader("범주별 변별 키워드 (TF-IDF — 해당 범주에서만 두드러지는 단어)")
    sel = st.selectbox("범주 선택", cats, key="kw")
    pairs = kw[sel][:15]
    words = [w for w, _ in pairs][::-1]; scores = [s for _, s in pairs][::-1]
    fig = go.Figure(go.Bar(x=scores, y=words, orientation="h", marker_color=RED))
    fig.update_layout(height=480, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="TF-IDF 점수")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("연구·교육 목적 분석 결과로, 차별 완화·모더레이션 관점에서만 사용한다.")

# ── 워드클라우드 ──────────────────────────────────────
with tab4:
    st.subheader("범주별 키워드 워드클라우드")
    sel = st.selectbox("범주 선택", cats, key="wc")
    cloud = WordCloud(font_path=FONT, background_color="white", width=900, height=450,
                      colormap="Reds", prefer_horizontal=0.95).generate_from_frequencies(wc[sel])
    figw, ax = plt.subplots(figsize=(9, 4.5)); ax.imshow(cloud); ax.axis("off")
    st.pyplot(figw); plt.close(figw)

# ── LLM 심층요약 ──────────────────────────────────────
with tab5:
    st.subheader("로컬 LLM(Qwen2.5 3B) 범주별 쟁점 요약")
    if not summ:
        st.warning("outputs/llm_issue_summary.json 이 없습니다. `python 05_local_llm.py` 실행 후 새로고침하세요.")
    else:
        sel = st.selectbox("범주 선택", list(summ.keys()), key="llm")
        st.markdown(f"> {summ[sel].strip().replace(chr(10), chr(10) + '> ')}")
        st.caption("주요 표적·반복 프레임·핵심 쟁점 요약. 표본 수작업 대조로 타당성 검증.")

st.divider()
st.caption("⚠️ 연구·교육 및 혐오 표현 모더레이션 목적의 분석 결과물. "
           "데이터(2018~2020 연예뉴스 댓글) 범위 내로 해석을 한정한다. 출처: adlnlp/K-MHaS (COLING 2022).")
