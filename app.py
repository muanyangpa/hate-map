"""혐오의 지도 — Streamlit 대시보드 (8~10일차)
전수 집계 결과(outputs/)를 읽어 인터랙티브로 시각화한다. 원본 재집계는 하지 않는다.
실행: streamlit run app.py
"""
import math
import polars as pl
import streamlit as st
import plotly.graph_objects as go
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from wordcloud import WordCloud
from common import OUT, FONT, RED, DARK, setup_korean_font, load_json

setup_korean_font()

PLOTLY_CFG = {"displayModeBar": False, "scrollZoom": False}  # 줌/줌인/줌아웃 등 모드바 제거


def show(fig):
    """모드바·드래그·스크롤 줌을 끄고, 다크 카드에 맞춰 차트를 렌더링한다(색은 유지)."""
    fig.update_layout(template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font_color="#e8e8ea")
    fig.update_xaxes(fixedrange=True).update_yaxes(fixedrange=True)
    st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CFG)


st.set_page_config(page_title="Hate Map", page_icon="🗺️", layout="wide")

st.markdown("""
<style>
/* 카드: 둥근 모서리 + 어두운 배경 + 옅은 테두리 */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #16181f;
    border: 1px solid #262934 !important;
    border-radius: 14px;
    padding: 6px 10px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.35);
}
/* metric 카드 내부 강조 */
[data-testid="stMetricValue"] { font-weight: 700; }
/* 탭 바를 알약형 네비처럼 */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px; background-color: #16181f;
    padding: 6px; border-radius: 12px; border: 1px solid #262934;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 9px; padding: 4px 16px; color: #b8bac2;
}
.stTabs [aria-selected="true"] { background-color: #c0392b; color: #fff; }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load():
    cd = pl.read_csv(OUT / "category_distribution.csv")
    nl = pl.read_csv(OUT / "nlabels_distribution.csv")
    co = pl.read_csv(OUT / "cooccurrence.csv")
    mat = load_json(OUT / "cooccurrence_matrix.json")
    kw = load_json(OUT / "distinctive_keywords.json")
    wc = load_json(OUT / "wordcloud.json")
    summ = load_json(OUT / "llm_issue_summary.json") if (OUT / "llm_issue_summary.json").exists() else {}
    clf = load_json(OUT / "classification_report.json") if (OUT / "classification_report.json").exists() else {}
    sub = load_json(OUT / "subtopics.json") if (OUT / "subtopics.json").exists() else {}
    return cd, nl, co, mat, kw, wc, summ, clf, sub


cd, nl, co, mat, kw, wc, summ, clf, sub = load()
cats = cd["categories_kr"].to_list()          # 분포 내림차순 정렬된 범주
total_docs = int(nl["건수"].sum())
multi = int(nl.filter(pl.col("n_labels") >= 2)["건수"].sum())

st.title("Hate Map")
st.caption("어떤 사회 집단이, 어떤 표현·맥락으로 혐오의 대상이 되는가"
           " [ K-MHaS 한국어 뉴스 댓글 전수 집계 + 로컬 LLM 요약 ]")

c1, c2, c3 = st.columns(3)
with c1.container(border=True):
    st.metric("전체 댓글", f"{total_docs:,}건")
with c2.container(border=True):
    st.metric("라벨 부여 합계", f"{int(cd['건수'].sum()):,}건")
with c3.container(border=True):
    st.metric("다중 라벨 비율", f"{multi/total_docs*100:.1f}%")

# 위젯이 있는 영역은 @st.fragment로 감싼다. 위젯 조작 시 전체 리런이 아닌
# 해당 조각만 리런되므로 활성 탭이 첫 탭으로 리셋되지 않는다.
@st.fragment
def network_view():
    cset = mat["cats"]
    with st.container(border=True):
        st.subheader("범주 동시출현 네트워크")
        thr = st.slider("최소 동시출현 건수(엣지 표시 기준)", 100, 2200, 300, 100)
        fig3, ax = plt.subplots(figsize=(6.5, 6.5)); ax.axis("off")
        fig3.patch.set_alpha(0); ax.patch.set_alpha(0)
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
            ax.text(x * 1.18, y * 1.18, c, ha="center", va="center", fontsize=10,
                    fontweight="bold", color="#e8e8ea")
        ax.set_xlim(-1.5, 1.5); ax.set_ylim(-1.5, 1.5)
        st.pyplot(fig3); plt.close(fig3)


@st.fragment
def keyword_view():
    with st.container(border=True):
        st.subheader("범주별 변별 키워드 (TF-IDF — 해당 범주에서만 두드러지는 단어)")
        sel = st.selectbox("범주 선택", cats, key="kw")
        pairs = kw[sel][:15]
        words = [w for w, _ in pairs][::-1]; scores = [s for _, s in pairs][::-1]
        fig = go.Figure(go.Bar(x=scores, y=words, orientation="h", marker_color=RED))
        fig.update_layout(height=480, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="TF-IDF 점수")
        show(fig)
        st.caption("연구·교육 목적 분석 결과로, 차별 완화·모더레이션 관점에서만 사용한다.")


@st.fragment
def wordcloud_view():
    with st.container(border=True):
        st.subheader("범주별 키워드 워드클라우드")
        sel = st.selectbox("범주 선택", cats, key="wc")
        cloud = WordCloud(font_path=FONT, background_color="white", width=900, height=450,
                          colormap="Reds", prefer_horizontal=0.95).generate_from_frequencies(wc[sel])
        figw, ax = plt.subplots(figsize=(9, 4.5)); ax.imshow(cloud); ax.axis("off")
        st.pyplot(figw); plt.close(figw)


@st.fragment
def subtopic_view():
    with st.container(border=True):
        st.subheader("범주 내 하위 쟁점 (ko-sroberta 임베딩 + KMeans 군집)")
        if not sub:
            st.warning("outputs/subtopics.json 이 없습니다. `python 07_subtopics.py` 실행 후 새로고침하세요.")
            return
        sel = st.selectbox("범주 선택", list(sub.keys()), key="sub")
        item = sub[sel]; pts = item["points"]
        palette = ["#c0392b", "#2980b9", "#27ae60", "#f39c12", "#8e44ad"]
        fig = go.Figure()
        for c in range(item["k"]):
            xs = [pts["x"][i] for i in range(len(pts["x"])) if pts["cluster"][i] == c]
            ys = [pts["y"][i] for i in range(len(pts["y"])) if pts["cluster"][i] == c]
            fig.add_scatter(x=xs, y=ys, mode="markers", name=f"군집 {c}",
                            marker=dict(size=6, color=palette[c % len(palette)], opacity=0.6))
        fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10),
                          legend=dict(orientation="h", y=1.1),
                          xaxis_title="임베딩 2D-1", yaxis_title="임베딩 2D-2")
        show(fig)
        for cl in item["clusters"]:
            st.markdown(f"**군집 {cl['id']} · {cl['size']}건** — 키워드: {', '.join(cl['keywords']) or '—'}")
            for ex in cl["examples"]:
                st.markdown(f"> {ex}")
        st.caption("범주 내부를 의미 임베딩으로 군집화해, 단일 라벨로는 드러나지 않는 하위 쟁점을 자동 분할한 "
                   "결과다. 표본은 연구·교육 목적으로만 인용한다.")


@st.fragment
def classify_view():
    with st.container(border=True):
        st.subheader("다중라벨 분류 베이스라인 성능 (TF-IDF + 로지스틱회귀)")
        if not clf:
            st.warning("outputs/classification_report.json 이 없습니다. `python 06_classify.py` 실행 후 새로고침하세요.")
            return
        m1, m2, m3 = st.columns(3)
        m1.metric("micro-F1", f"{clf['micro_f1']:.3f}")
        m2.metric("macro-F1", f"{clf['macro_f1']:.3f}")
        m3.metric("test 평가 건수", f"{clf['n_test']:,}건")
        pc = clf["per_category"]
        names = list(pc.keys())                      # support 내림차순(저장 순서)
        fig = go.Figure()
        fig.add_bar(x=names, y=[pc[c]["f1"] for c in names], marker_color=RED, name="F1")
        fig.add_bar(x=names, y=[pc[c]["precision"] for c in names], marker_color="#7f8c8d", name="정밀도")
        fig.add_bar(x=names, y=[pc[c]["recall"] for c in names], marker_color=DARK, name="재현율")
        fig.update_layout(height=420, barmode="group", margin=dict(l=10, r=10, t=10, b=10),
                          yaxis_title="점수", legend=dict(orientation="h", y=1.08))
        show(fig)
        st.caption(f"공식 train({clf['n_train']:,})/test 분할로 학습·평가. 데이터가 많은 범주는 F1이 높고, "
                   "소수 범주(인종차별 등)는 클래스 불균형으로 F1이 낮다 — 라벨만으로는 보이지 않는 "
                   "‘표현으로 범주를 맞히는 난이도’를 정량화한 결과다.")


@st.fragment
def llm_view():
    with st.container(border=True):
        st.subheader("로컬 LLM(Qwen2.5 3B) 범주별 쟁점 요약")
        if not summ:
            st.warning("outputs/llm_issue_summary.json 이 없습니다. `python 05_local_llm.py` 실행 후 새로고침하세요.")
            return
        sel = st.selectbox("범주 선택", list(summ.keys()), key="llm")
        item = summ[sel]
        if isinstance(item, dict):   # 구조화 재생성 후: 해석(리드) + 3항목(근거)
            interp = (item.get("해석", "") or "").strip()
            if interp:
                st.markdown(f"> {interp.replace(chr(10), chr(10) + '> ')}")
            st.markdown("**근거**")
            for key, title in [("표적집단", "표적 집단"),
                               ("반복프레임", "반복 표현·프레임"),
                               ("핵심쟁점", "핵심 쟁점")]:
                body = (item.get(key, "") or "").strip() or "—"
                st.markdown(f"- **{title}** — {body}")
        else:                        # 레거시 단일 문자열(05_local_llm.py 재실행 전)
            st.markdown(f"> {item.strip().replace(chr(10), chr(10) + '> ')}")
        st.caption("자연어 해석 + 표적 집단·반복 표현·프레임·핵심 쟁점 근거. 표본 수작업 대조로 타당성 검증.")


tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
    ["개요", "범주 동시출현", "변별 키워드", "워드클라우드", "LLM 심층요약", "분류 성능", "하위 쟁점"])

# ── 개요 ──────────────────────────────────────────────
with tab1:
    with st.container(border=True):
        st.subheader("범주별 혐오 표현 분포 (전수 108,851건)")
        fig = go.Figure(go.Bar(
            x=cd["건수"].to_list()[::-1], y=cats[::-1], orientation="h",
            marker_color=RED, text=[f"{v:,}" for v in cd["건수"].to_list()[::-1]],
            textposition="outside"))
        fig.update_layout(height=420, margin=dict(l=10, r=40, t=10, b=10),
                          xaxis_title="라벨 부여 건수")
        show(fig)

    with st.container(border=True):
        st.subheader("댓글당 라벨 개수 분포")
        fig2 = go.Figure(go.Bar(
            x=[f"{n}개" for n in nl["n_labels"].to_list()], y=nl["건수"].to_list(),
            marker_color=DARK, text=[f"{v:,}" for v in nl["건수"].to_list()],
            textposition="outside"))
        fig2.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                           yaxis_title="댓글 수")
        show(fig2)
        st.info("단일 라벨이 대부분이지만, 라벨 하나로는 드러나지 않는 범주 간 중첩이 실제로 존재한다.")

# ── 동시출현 ──────────────────────────────────────────
with tab2:
    cset = mat["cats"]; M = mat["matrix"]
    z = [[M[a][b] for b in cset] for a in cset]
    with st.container(border=True):
        st.subheader("범주 동시출현 히트맵")
        fig = go.Figure(go.Heatmap(z=z, x=cset, y=cset, colorscale="Reds",
                                   text=[[f"{v:,}" if v else "" for v in row] for row in z],
                                   texttemplate="%{text}", hovertemplate="%{y} + %{x}: %{z}건<extra></extra>"))
        fig.update_layout(height=520, margin=dict(l=10, r=10, t=10, b=10))
        show(fig)

    network_view()

    with st.container(border=True):
        st.subheader("동시출현 상위 쌍")
        st.dataframe(co.head(10), use_container_width=True)

# ── 변별 키워드 ───────────────────────────────────────
with tab3:
    keyword_view()

# ── 워드클라우드 ──────────────────────────────────────
with tab4:
    wordcloud_view()

# ── LLM 심층요약 ──────────────────────────────────────
with tab5:
    llm_view()

# ── 분류 성능 ─────────────────────────────────────────
with tab6:
    classify_view()

# ── 하위 쟁점(군집) ───────────────────────────────────
with tab7:
    subtopic_view()

st.divider()
st.caption("⚠️ 연구·교육 및 혐오 표현 모더레이션 목적의 분석 결과물. "
           "데이터(2018~2020 연예뉴스 댓글) 범위 내로 해석을 한정한다. 출처: adlnlp/K-MHaS (COLING 2022).")
