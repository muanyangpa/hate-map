"""5~7일차: 전수 집계 (DuckDB + Polars)"""
import polars as pl, duckdb, json
from pathlib import Path
from itertools import combinations
from collections import Counter

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT  = BASE / "outputs"
df = pl.read_parquet(DATA/"kmhas_clean.parquet")
CATS = ["정치성향차별","혐오욕설","외모차별","연령차별","성차별","출신차별","인종차별","종교차별"]

con = duckdb.connect()
con.execute(f"CREATE VIEW c AS SELECT * FROM read_parquet('{DATA}/kmhas_clean.parquet')")

# 1) 혐오 vs 비혐오
hate = con.execute("SELECT is_hate, COUNT(*) n FROM c GROUP BY 1 ORDER BY 2 DESC").pl()
tot = df.height
print("=== 혐오/비혐오 비율 ===")
for r in hate.iter_rows(named=True):
    lab = "혐오" if r["is_hate"] else "비혐오"
    print(f"  {lab}: {r['n']:,}건 ({r['n']/tot*100:.1f}%)")

# 2) 범주별 분포 (다중라벨 explode → 전수 카운트)
cat_dist = (df.explode("categories_kr")
    .filter(pl.col("categories_kr")!="비혐오")
    .group_by("categories_kr").len().rename({"len":"건수"})
    .sort("건수", descending=True))
print("\n=== 범주별 분포 (혐오 라벨 부여 횟수, 다중라벨 중복 포함) ===")
for r in cat_dist.iter_rows(named=True):
    print(f"  {r['categories_kr']:>8}: {r['건수']:>7,}건")
cat_dist.write_csv(OUT/"category_distribution.csv")

# 3) 댓글당 라벨 개수 분포
nlab = df.group_by("n_labels").len().rename({"len":"건수"}).sort("n_labels")
print("\n=== 댓글당 라벨 개수 분포 ===")
for r in nlab.iter_rows(named=True):
    print(f"  {r['n_labels']}개: {r['건수']:>7,}건 ({r['건수']/tot*100:.1f}%)")
nlab.write_csv(OUT/"nlabels_distribution.csv")

# 4) 범주 동시출현 행렬 (혐오 댓글만, 비혐오 제외)
hate_rows = df.filter(pl.col("is_hate"))["categories_kr"].to_list()
co = Counter()
for cats in hate_rows:
    cats = [c for c in cats if c != "비혐오"]
    for a, b in combinations(sorted(set(cats)), 2):
        co[(a,b)] += 1
co_rows = sorted([(a,b,n) for (a,b),n in co.items()], key=lambda x:-x[2])
print("\n=== 범주 동시출현 상위 10쌍 ===")
for a,b,n in co_rows[:10]:
    print(f"  {a} + {b}: {n:,}건")
pl.DataFrame(co_rows, schema=["cat_a","cat_b","건수"], orient="row").write_csv(OUT/"cooccurrence.csv")

# 동시출현 매트릭스(JSON, 시각화용)
matrix = {c:{d:0 for d in CATS} for c in CATS}
for (a,b),n in co.items():
    matrix[a][b]=n; matrix[b][a]=n
json.dump({"cats":CATS,"matrix":matrix}, open(OUT/"cooccurrence_matrix.json","w"), ensure_ascii=False)

print("\n[저장 완료] outputs/*.csv, cooccurrence_matrix.json")
