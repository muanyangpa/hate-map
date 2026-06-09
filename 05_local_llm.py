"""5~7일차: 로컬 LLM(Ollama) 범주별 쟁점 요약 + 임베딩 군집화
※ 본인 M1 Mac에서 실행. 사전: `ollama pull qwen2.5:3b` (또는 gemma2:2b)
   결과는 캐싱하여 재실행 비용 제거."""
import json, urllib.request, hashlib, re
from common import OUT, load_json, dump_json

MODEL = "qwen2.5:3b"          # 8GB M1 권장 소형 모델
CACHE = OUT/"llm_cache.json"
cache = load_json(CACHE) if CACHE.exists() else {}

# 3B 소형 모델은 "한국어로만" 지시를 끝까지 못 지켜 라틴·한자 등이 섞임 → 비한글 문자열 제거 후처리
NON_KO = re.compile(r"[A-Za-z一-鿿぀-ヿЀ-ӿ؀-ۿ]+")
def strip_non_korean(text: str) -> str:
    text = NON_KO.sub("", text)                 # 라틴/한자/가나/키릴/아랍 문자열 제거
    text = re.sub(r'["“”]\s*["“”]', "", text)   # 내용이 사라져 빈 따옴표쌍이 된 경우 정리
    text = re.sub(r"[ \t]{2,}", " ", text)       # 연속 공백 축소
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

SECTIONS = ["표적집단", "반복프레임", "핵심쟁점", "해석"]
# 3B 모델은 형식을 제멋대로 낸다(대괄호 태그 / `라벨:` 콜론 / 라벨 없는 줄).
# 아래 별칭으로 마커를 찾고, 마커가 전혀 없으면 첫 N줄을 위치 기준으로 매핑한다.
ALIASES = {
    "표적집단": ["표적집단", "주요 표적 집단", "표적 집단"],
    "반복프레임": ["반복프레임", "반복되는 표현·프레임", "반복되는 표현", "반복 프레임"],
    "핵심쟁점": ["핵심쟁점", "핵심 쟁점"],
    "해석": ["해석", "종합 해석", "해설"],
}

def _find_marker(text: str, key: str):
    """`[라벨]` 또는 `라벨:` 형태의 첫 마커 위치(start, end)를 반환."""
    for a in ALIASES[key]:
        for pat in (rf"\[\s*{re.escape(a)}\s*\]", rf"{re.escape(a)}\s*[:：]"):
            m = re.search(pat, text)
            if m:
                return m.start(), m.end()
    return None

def _strip_labels(line: str) -> str:
    """라벨이 접두·접미로 붙은 줄에서 라벨 표기를 제거."""
    for aliases in ALIASES.values():
        for a in aliases:
            line = re.sub(rf"\[?\s*{re.escape(a)}\s*\]?\s*[:：]?", "", line)
    return line.strip(" -·\t")

def parse_sections(text: str) -> dict:
    out = {k: "" for k in SECTIONS}
    markers = []
    for k in SECTIONS:
        mk = _find_marker(text, k)
        if mk:
            markers.append((mk[0], mk[1], k))
    if markers:                              # 마커가 하나라도 있으면 마커 기준 분할
        markers.sort()
        for i, (_, e, k) in enumerate(markers):
            end = markers[i + 1][0] if i + 1 < len(markers) else len(text)
            # 모델이 `[표적집단]: ...`처럼 대괄호 뒤 콜론을 또 붙인 경우 앞쪽 콜론·하이픈 정리
            v = re.sub(r"^[\s:：\-]+", "", text[e:end].strip())
            if v.startswith("(") and v.endswith(")"):   # 자리표시자 괄호를 그대로 흉내낸 경우
                v = v[1:-1].strip()
            out[k] = v
        # 해석이 `[표적집단]` 등 태그를 그대로 박은 경우 실제 항목 값으로 치환
        for k in ("표적집단", "반복프레임", "핵심쟁점"):
            if out.get("해석"):
                out["해석"] = out["해석"].replace(f"[{k}]", out.get(k, ""))
        return out
    lines = [ln for ln in (l.strip() for l in text.splitlines()) if ln]
    if len(lines) >= len(SECTIONS):          # 마커가 없으면 첫 N줄을 순서대로
        cleaned = [_strip_labels(ln) for ln in lines[:len(SECTIONS)]]
        if all(cleaned):
            return dict(zip(SECTIONS, cleaned))
    return out

def valid(res: dict) -> bool:
    """모든 항목이 채워졌고, 해석에 자리표시 태그(`[표적집단]` 등)가 그대로 박히지 않았는지."""
    if not all(res.values()):
        return False
    return not any(f"[{k}]" in res.get("해석", "") for k in SECTIONS)


def ollama(prompt: str, temperature: float = 0) -> str:
    key = hashlib.md5((MODEL+str(temperature)+prompt).encode()).hexdigest()
    if key in cache:                      # 캐시 히트 → 재추론 안 함
        return cache[key]
    # HTTP API(/api/generate): `ollama run`과 달리 터미널 줄바꿈·제어문자가 섞이지 않아
    # [태그]가 단어 중간에서 깨지지 않는다.
    req = urllib.request.Request("http://localhost:11434/api/generate",
        data=json.dumps({"model": MODEL, "prompt": prompt, "stream": False,
                         "options": {"temperature": temperature}}).encode(),
        headers={"Content-Type": "application/json"})
    resp = json.load(urllib.request.urlopen(req, timeout=300))
    out = strip_non_korean(resp["response"].strip())        # 비한글 제거 후 저장
    cache[key] = out
    dump_json(cache, CACHE)
    return out

samples = load_json(OUT/"llm_input_samples.json")
results = {}
for cat, docs in samples.items():
    joined = "\n".join(f"- {d}" for d in docs)
    prompt = (
        "너는 한국어 분석가다. 답변은 100% 한국어로만 작성한다.\n"
        "영어 단어, 한자, 일본어 등 외국 문자를 한 글자도 쓰지 마라. 고유명사도 한글로만 표기한다.\n\n"
        f"다음은 '{cat}' 범주로 분류된 한국어 온라인 댓글 표본이다.\n{joined}\n\n"
        "분석 목적의 중립적 어조로, 표본에 드러난 내용을 아래 네 항목으로 요약하라. 혐오 표현을 새로 생성하지 말 것.\n"
        "각 항목은 반드시 대괄호 태그로 시작하고, 정확히 네 항목을 출력한다. "
        "빈 항목 없이 모두 내용을 채우고, 다른 머리말·설명을 덧붙이지 마라.\n"
        "앞 세 항목은 키워드 위주로 짧게 쓰고, [해석]은 앞 세 항목이 종합적으로 "
        "어떤 집단이 어떤 표현·맥락으로 혐오의 대상이 되는지를 2~3문장 자연어로 풀어 설명한다.\n"
        "[표적집단] (주요 표적 집단)\n"
        "[반복프레임] (반복되는 표현·프레임)\n"
        "[핵심쟁점] (핵심 쟁점)\n"
        "[해석] (앞 세 항목을 종합한 2~3문장 자연어 해석)"
    )
    res = parse_sections(ollama(prompt))
    for temp in (0.4, 0.8):                  # 빈 항목/깨진 해석이 남으면 temperature를 올려 재시도
        if valid(res):
            break
        res = parse_sections(ollama(prompt, temp))
    results[cat] = res
    print(f"[{cat}] 요약 완료" + ("" if valid(res) else "  (검증 실패)"))

dump_json(results, OUT/"llm_issue_summary.json", indent=1)

# (선택) 임베딩 군집화 — sentence-transformers 사용
# from sentence_transformers import SentenceTransformer
# import numpy as np; from sklearn.cluster import KMeans
# model = SentenceTransformer("jhgan/ko-sroberta-multitask")
# ... 범주 내 대표 샘플 임베딩 → KMeans(k=3) → 군집별 대표 문장 추출
print("\n[완료] outputs/llm_issue_summary.json")
print("※ 모든 요약 결과는 표본 수작업 대조로 타당성 검증(2.3-(1) 검증 절차)")
