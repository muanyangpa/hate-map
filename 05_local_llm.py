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
# 3B 소형 모델은 "한국어로만" 지시를 끝까지 못 지켜 라틴·한자 등이 섞임 → 비한글 문자열 제거 후처리
NON_KO = re.compile(r"[A-Za-z一-鿿぀-ヿЀ-ӿ؀-ۿ]+")
def strip_non_korean(text: str) -> str:
    text = NON_KO.sub("", text)                 # 라틴/한자/가나/키릴/아랍 문자열 제거
    text = re.sub(r'["“”]\s*["“”]', "", text)   # 내용이 사라져 빈 따옴표쌍이 된 경우 정리
    text = re.sub(r"[ \t]{2,}", " ", text)       # 연속 공백 축소
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def ollama(prompt: str) -> str:
    key = hashlib.md5((MODEL+prompt).encode()).hexdigest()
    if key in cache:                      # 캐시 히트 → 재추론 안 함
        return cache[key]
    r = subprocess.run(["ollama","run",MODEL,prompt],
                       capture_output=True, text=True, timeout=300)
    out = strip_non_korean(ANSI.sub("", r.stdout).strip())  # 제어문자·비한글 제거 후 저장
    cache[key] = out
    json.dump(cache, open(CACHE,"w"), ensure_ascii=False)
    return out

samples = json.load(open(OUT/"llm_input_samples.json"))
results = {}
for cat, docs in samples.items():
    joined = "\n".join(f"- {d}" for d in docs)
    prompt = (
        "너는 한국어 분석가다. 답변은 100% 한국어로만 작성한다.\n"
        "영어 단어(예: people, women), 한자(예: 婚, 男), 일본어 등 외국 문자를 한 글자도 쓰지 마라.\n"
        "고유명사도 한글로만 표기하고, 답을 마치기 전에 비한글 문자가 있으면 모두 한글로 고쳐 다시 써라.\n\n"
        f"다음은 '{cat}' 범주로 분류된 한국어 온라인 댓글 표본이다.\n{joined}\n\n"
        "아래 형식으로 각 항목을 한 줄씩, 분석 목적의 중립적 어조로 요약하라. 혐오 표현을 새로 생성하지 말 것.\n"
        "① 주요 표적 집단:\n② 반복되는 표현·프레임:\n③ 핵심 쟁점:"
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
