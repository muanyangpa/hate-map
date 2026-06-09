"""8~14일차 보강: 임베딩 군집화로 범주 내 하위 쟁점 자동 분할
계획서에서 약속한 'sentence-transformers 임베딩 + 군집화'를 구현한다.
범주별 대표 댓글을 ko-sroberta로 임베딩하고 KMeans로 하위 군집을 나눠,
각 군집의 변별 키워드·대표 문장과 2D 좌표(시각화용)를 산출한다.
※ ko-sroberta 모델은 첫 실행 시 자동 다운로드(~400MB).
"""
import polars as pl, numpy as np, re
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import PCA
from sentence_transformers import SentenceTransformer
from common import DATA, OUT, CATS, dump_json

df = pl.read_parquet(DATA / "kmhas_clean.parquet")

STOP = set("그 저 이 것 수 등 더 좀 또 잘 다 안 못 너 나 우리 너희 거 게 걸 줄 때 데 분 분들 "
           "ㅋ ㅋㅋ ㅎ ㅎㅎ ㅠ ㅠㅠ ㅜ 정말 진짜 너무 그냥 근데 그리고 그런 이런 저런 하는 했다 "
           "한다 합니다 입니다 같다 같은 보다 보면 위해 통해 대한 부터 까지 에서 에게 으로 하고 라고 라는".split())
TOKEN = re.compile(r"[가-힣]{2,}")
def toks(t): return " ".join(w for w in TOKEN.findall(t) if w not in STOP)

N, K, SEED = 400, 4, 42                      # 범주당 최대 표본, 하위 군집 수, 시드
print("[모델] ko-sroberta 로드(첫 실행 시 다운로드)…")
model = SentenceTransformer("jhgan/ko-sroberta-multitask")

result = {}
for cat in CATS:
    docs = df.filter(pl.col("categories_kr").list.contains(cat))["document"].to_list()
    if len(docs) > N:
        idx = np.random.default_rng(SEED).choice(len(docs), N, replace=False)
        docs = [docs[i] for i in idx]
    emb = model.encode(docs, normalize_embeddings=True, show_progress_bar=False)
    k = min(K, len(docs))
    labels = KMeans(n_clusters=k, random_state=SEED, n_init=10).fit(emb).labels_
    centers = np.vstack([emb[labels == c].mean(0) for c in range(k)])
    xy = PCA(n_components=2, random_state=SEED).fit_transform(emb)

    # 군집별 변별 키워드: 각 군집을 한 문서로 보고 TF-IDF
    cl_text = [" ".join(toks(docs[i]) for i in range(len(docs)) if labels[i] == c) for c in range(k)]
    vec = TfidfVectorizer(max_features=2000)
    M = vec.fit_transform(cl_text); terms = np.array(vec.get_feature_names_out())

    clusters = []
    for c in range(k):
        members = [i for i in range(len(docs)) if labels[i] == c]
        order = sorted(members, key=lambda i: -float(emb[i] @ centers[c]))   # 중심에 가까운 순
        row = M[c].toarray().ravel()
        topkw = terms[row.argsort()[::-1][:6]].tolist() if row.any() else []
        clusters.append({"id": c, "size": len(members), "keywords": topkw,
                         "examples": [docs[i] for i in order[:3]]})
    result[cat] = {
        "k": k,
        "clusters": sorted(clusters, key=lambda x: -x["size"]),
        "points": {"x": [round(float(v), 3) for v in xy[:, 0]],
                   "y": [round(float(v), 3) for v in xy[:, 1]],
                   "cluster": [int(l) for l in labels]},
    }
    print(f"[{cat}] {len(docs)}건 → {k}개 하위 군집  "
          + " / ".join(f"c{cl['id']}({cl['size']})" for cl in result[cat]["clusters"]))

dump_json(result, OUT / "subtopics.json", indent=1)
print(f"\n[저장] {OUT/'subtopics.json'}")
