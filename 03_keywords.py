"""5~7일차: 범주별 키워드 빈도 + 변별 키워드(TF-IDF) + 대표 샘플 추출"""
import polars as pl, re, math
from collections import Counter
from common import DATA, OUT, CATS, dump_json

df = pl.read_parquet(DATA/"kmhas_clean.parquet")

STOP=set("그 저 이 것 수 등 더 좀 또 잘 다 안 못 너 나 우리 너희 거 게 걸 줄 때 데 분 분들 ㅋ ㅋㅋ ㅎ ㅎㅎ ㅠ ㅠㅠ ㅜ 정말 진짜 너무 그냥 근데 그리고 그런 이런 저런 하는 했다 한다 합니다 입니다 같다 같은 보다 보면 위해 통해 대한 부터 까지 에서 에게 으로 하고 라고 라는".split())

def toks(t):
    words = re.findall(r"[가-힣]{2,}", t)
    return [w for w in words if w not in STOP]

# 범주별 토큰 모으기 (혐오 범주만)
per_cat_tokens={c:Counter() for c in CATS}
for cats, doc in zip(df["categories_kr"].to_list(), df["document"].to_list()):
    cs=[c for c in cats if c in CATS]
    if not cs: continue
    tk=toks(doc)
    for c in cs:
        per_cat_tokens[c].update(tk)

# 변별 키워드: 한 범주에서 빈도 높고 다른 범주엔 적게 나오는 단어
allcounts={c:per_cat_tokens[c] for c in CATS}
N=len(CATS)
wordcloud_data={}
distinctive={}
for c in CATS:
    total=sum(allcounts[c].values()) or 1
    scores={}
    for w,f in allcounts[c].items():
        if f<5: continue
        df_w=sum(1 for d in CATS if allcounts[d].get(w,0)>0)
        idf=math.log(N/df_w)
        scores[w]=(f/total)*idf
    top=sorted(scores.items(), key=lambda x:-x[1])[:25]
    distinctive[c]=top
    # 워드클라우드용 raw 빈도 top40
    wordcloud_data[c]=dict(allcounts[c].most_common(40))

print("=== 범주별 변별 키워드 Top 8 (TF-IDF) ===")
for c in CATS:
    ws=", ".join(w for w,_ in distinctive[c][:8])
    print(f"  {c:>8}: {ws}")

dump_json(wordcloud_data, OUT/"wordcloud.json")
dump_json({c:[[w,round(s,4)] for w,s in v] for c,v in distinctive.items()},
          OUT/"distinctive_keywords.json", indent=1)

# 로컬 LLM 입력용 대표 샘플: 범주별 단일라벨 + 대표성 높은(길이 적당) 댓글 8개씩
samples={}
for c in CATS:
    sub=(df.filter(pl.col("categories_kr").list.contains(c))
           .with_columns(pl.col("document").str.len_chars().alias("L"))
           .filter((pl.col("L")>=10)&(pl.col("L")<=80))
           .sample(min(8, df.filter(pl.col("categories_kr").list.contains(c)).height), seed=42))
    samples[c]=sub["document"].to_list()
dump_json(samples, OUT/"llm_input_samples.json", indent=1)
print(f"\n[저장] wordcloud.json, distinctive_keywords.json, llm_input_samples.json")
print(f"[로컬 LLM 입력] 범주별 대표 샘플 {sum(len(v) for v in samples.values())}건 추출 완료")
