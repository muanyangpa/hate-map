"""5~7일차: 로컬 LLM(Ollama) 범주별 쟁점 요약 + 임베딩 군집화
※ 본인 M1 Mac에서 실행. 사전: `ollama pull qwen2.5:3b` (또는 gemma2:2b)
   결과는 캐싱하여 재실행 비용 제거."""
import json, subprocess, hashlib, re
from pathlib import Path

OUT = Path(__file__).resolve().parent / "outputs"
MODEL = "qwen2.5:3b"          # 8GB M1 권장 소형 모델
CACHE = OUT/"llm_cache.json"
cache = json.load(open(CACHE)) if CACHE.exists() else {}

# `ollama run`이 스트리밍하며 내보내는 터미널 제어문자(ANSI escape, 예: \x1b[K) 제거
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")

def ollama(prompt: str) -> str:
    key = hashlib.md5((MODEL+prompt).encode()).hexdigest()
    if key in cache:                      # 캐시 히트 → 재추론 안 함
        return cache[key]
    r = subprocess.run(["ollama","run",MODEL,prompt],
                       capture_output=True, text=True, timeout=300)
    out = ANSI.sub("", r.stdout).strip()  # 제어문자 제거 후 저장
    cache[key] = out
    json.dump(cache, open(CACHE,"w"), ensure_ascii=False)
    return out

samples = json.load(open(OUT/"llm_input_samples.json"))
results = {}
for cat, docs in samples.items():
    joined = "\n".join(f"- {d}" for d in docs)
    prompt = (
        "반드시 한국어로만 답하라. 영어·중국어·아랍어 등 다른 언어를 절대 섞지 말 것.\n\n"
        f"다음은 '{cat}' 범주로 분류된 한국어 온라인 댓글 표본이다.\n{joined}\n\n"
        "이 표본에서 드러나는 ①주요 표적 집단 ②반복되는 표현·프레임 ③핵심 쟁점을 "
        "각 한 줄로, 분석 목적의 중립적 어조로 요약하라. 혐오 표현을 새로 생성하지 말 것."
    )
    results[cat] = ollama(prompt)
    print(f"[{cat}] 요약 완료")

json.dump(results, open(OUT/"llm_issue_summary.json","w"), ensure_ascii=False, indent=1)

# (선택) 임베딩 군집화 — sentence-transformers 사용
# from sentence_transformers import SentenceTransformer
# import numpy as np; from sklearn.cluster import KMeans
# model = SentenceTransformer("jhgan/ko-sroberta-multitask")
# ... 범주 내 대표 샘플 임베딩 → KMeans(k=3) → 군집별 대표 문장 추출
print("\n[완료] outputs/llm_issue_summary.json")
print("※ 모든 요약 결과는 표본 수작업 대조로 타당성 검증(2.3-(1) 검증 절차)")
