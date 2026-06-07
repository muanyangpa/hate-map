"""1~4일차: K-MHaS 전량 적재 + 정제 (Polars)"""
import polars as pl
from pathlib import Path

BASE = Path(__file__).resolve().parent
RAW = BASE / "data" / "K-MHaS" / "data"
OUT = BASE / "data"

LABELS_KR = {0:"출신차별",1:"외모차별",2:"정치성향차별",3:"혐오욕설",
             4:"연령차별",5:"성차별",6:"인종차별",7:"종교차별",8:"비혐오"}

# 1) 3개 split 전량 적재 → 하나로 결합
frames = []
for split in ["train","valid","test"]:
    df = pl.read_csv(RAW/f"kmhas_{split}.txt", separator="\t",
                     has_header=True, quote_char='"')
    df = df.with_columns(pl.lit(split).alias("split"))
    frames.append(df)
raw = pl.concat(frames)
print(f"[적재] 원본 총 {raw.height:,}건 (train/valid/test 결합)")

# 2) 정제: 결측·공백·중복 제거, 라벨 파싱
clean = (raw
    .with_columns([
        pl.col("document").str.strip_chars().alias("document"),
        pl.col("label").cast(pl.Utf8),
    ])
    .filter(pl.col("document").is_not_null() & (pl.col("document").str.len_chars() > 0))
)
before_dedup = clean.height
clean = clean.unique(subset=["document","label"], keep="first")
print(f"[정제] 결측 제거 후 {before_dedup:,}건 → 중복 제거 후 {clean.height:,}건 "
      f"(중복 {before_dedup-clean.height:,}건)")

# 라벨 리스트 파싱 + 한국어 범주명 + 다중라벨 개수 + 혐오여부
clean = clean.with_columns([
    pl.col("label").str.split(",").list.eval(pl.element().cast(pl.Int64)).alias("label_ids"),
])
clean = clean.with_columns([
    pl.col("label_ids").list.len().alias("n_labels"),
    pl.col("label_ids").list.contains(8).alias("is_not_hate"),
])
clean = clean.with_columns([
    pl.col("label_ids").list.eval(
        pl.element().replace_strict(LABELS_KR, default="기타")
    ).alias("categories_kr"),
    (~pl.col("is_not_hate")).alias("is_hate"),
])

clean.write_parquet(OUT/"kmhas_clean.parquet")
print(f"[저장] {OUT/'kmhas_clean.parquet'}")
print("\n[샘플]")
print(clean.select(["document","label","categories_kr","n_labels","is_hate"]).head(5))
