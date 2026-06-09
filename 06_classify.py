"""8~14일차 보강: 다중라벨 분류 베이스라인 + 정량 평가
공식 train/valid/test 분할을 그대로 사용해, 댓글 텍스트로 8개 혐오 범주(다중 라벨)를
예측하는 경량 베이스라인(TF-IDF 문자 n-gram + OneVsRest 로지스틱회귀)을 학습·평가한다.
라벨이 부여된 데이터의 '집계'를 넘어, 표현만으로 범주를 얼마나 맞히는지 F1로 정량 검증한다.
"""
import polars as pl, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.metrics import classification_report, f1_score
from common import DATA, OUT, LABELS_KR, dump_json

df = pl.read_parquet(DATA / "kmhas_clean.parquet")
CAT_IDS = list(range(8))                       # 0~7 = 8개 혐오 범주 (8=비혐오는 전부 0)
NAMES = [LABELS_KR[i] for i in CAT_IDS]


def split_xy(name):
    sub = df.filter(pl.col("split") == name)
    X = sub["document"].to_list()
    Y = np.zeros((len(X), 8), dtype=int)
    for r, ids in enumerate(sub["label_ids"].to_list()):
        for c in ids:
            if c < 8:
                Y[r, c] = 1
    return X, Y


Xtr, Ytr = split_xy("train")
Xte, Yte = split_xy("test")
print(f"[데이터] train {len(Xtr):,} / test {len(Xte):,} (8개 범주 다중라벨)")

# 한국어는 형태소 분석 없이도 문자 n-gram(2~4)이 견고한 베이스라인을 준다.
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4),
                      min_df=5, max_features=100000, sublinear_tf=True)
Xtr_v = vec.fit_transform(Xtr)
Xte_v = vec.transform(Xte)
print(f"[특징] TF-IDF 문자 2~4-gram, 어휘 {len(vec.vocabulary_):,}개")

# 클래스 불균형(인종차별 등 소수 범주) 보정을 위해 balanced 가중치 사용
clf = OneVsRestClassifier(
    LogisticRegression(max_iter=1000, class_weight="balanced", C=4.0), n_jobs=-1)
clf.fit(Xtr_v, Ytr)
pred = clf.predict(Xte_v)

rep = classification_report(Yte, pred, target_names=NAMES, output_dict=True, zero_division=0)
micro = f1_score(Yte, pred, average="micro", zero_division=0)
macro = f1_score(Yte, pred, average="macro", zero_division=0)

# 분포(=support) 내림차순으로 정렬해 출력
order = sorted(NAMES, key=lambda nm: -rep[nm]["support"])
print("\n=== 범주별 분류 성능 (test 평가) ===")
print(f"{'범주':>8}  {'정밀도':>6} {'재현율':>6} {'F1':>6}  {'support':>7}")
per_cat = {}
for nm in order:
    m = rep[nm]
    per_cat[nm] = {"precision": round(m["precision"], 3), "recall": round(m["recall"], 3),
                   "f1": round(m["f1-score"], 3), "support": int(m["support"])}
    print(f"{nm:>8}  {m['precision']:6.3f} {m['recall']:6.3f} {m['f1-score']:6.3f}  {int(m['support']):>7,}")
print(f"\nmicro-F1 {micro:.3f} · macro-F1 {macro:.3f}")

dump_json({
    "model": "TF-IDF(char 2-4) + OneVsRest LogisticRegression(class_weight=balanced)",
    "n_train": len(Xtr), "n_test": len(Xte),
    "per_category": per_cat,
    "micro_f1": round(micro, 3), "macro_f1": round(macro, 3),
}, OUT / "classification_report.json", indent=1)
print(f"\n[저장] {OUT/'classification_report.json'}")
