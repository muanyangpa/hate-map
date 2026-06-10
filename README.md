# 혐오의 지도 (Hate Map)

> 로컬 AI 기반 한국어 온라인 혐오·차별 표현 대규모 분석 및 시각화

K-MHaS 공개 데이터셋(한국어 뉴스 댓글, 8개 혐오 범주 다중 라벨)을 **전수(108,851건) 집계**하고,
TF-IDF 변별 키워드·동시출현 분석, 경량 다중라벨 분류 베이스라인(F1 평가), 임베딩 군집화(하위 쟁점),
그리고 로컬 소형 LLM(Ollama / Qwen2.5 3B) 범주별 쟁점 요약까지 한 파이프라인으로 묶은 1인 분석 프로젝트입니다.
결과는 **Streamlit 인터랙티브 대시보드(다크 카드 UI, 7개 뷰)** 로 제공합니다.

핵심 질문은 **"어떤 사회 집단이, 어떤 표현·맥락으로 혐오의 대상이 되는가"** 입니다.

GitHub: https://github.com/muanyangpa/hate-map

---

## 데이터

- 출처: [adlnlp/K-MHaS](https://github.com/adlnlp/K-MHaS) (COLING 2022)
- 원본 109,692건 → 정제 후 **108,851건** (중복 841건 제거)
- 공식 분할(정제 후): train 78,560 · valid 8,670 · test 21,621
- 라벨(다중 라벨): `0` 출신차별 · `1` 외모차별 · `2` 정치성향차별 · `3` 혐오욕설 · `4` 연령차별 · `5` 성차별 · `6` 인종차별 · `7` 종교차별 · `8` 비혐오

---

## 환경 · 설치

- macOS (Apple M1, 8GB) · **Python 3.11 (arm64)**
- [Ollama](https://ollama.com) (로컬 LLM, Metal 가속)

```bash
# 1) 데이터 확보
git clone https://github.com/adlnlp/K-MHaS.git data/K-MHaS

# 2) 가상환경 + 의존성
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3) 로컬 LLM 모델 (05_local_llm.py용)
ollama pull qwen2.5:3b
```

---

## 파이프라인 실행 순서

```bash
python 01_load_clean.py   # 적재·정제 → data/kmhas_clean.parquet (109,692 → 108,851건, 중복 841 제거)
python 02_aggregate.py    # 전수 집계 → 범주 분포 / 라벨 개수 / 동시출현 (outputs/*.csv, *.json)
python 03_keywords.py     # TF-IDF 변별 키워드 + 범주별 대표 샘플 추출
python 04_visualize.py    # 정적 시각화 4종 → outputs/fig1~4.png
python 05_local_llm.py    # 로컬 LLM 범주별 쟁점 요약(해석·표적집단·반복프레임·핵심쟁점) + 캐싱
python 06_classify.py     # 다중라벨 분류 베이스라인 학습·평가 → classification_report.json (F1)
python 07_subtopics.py    # 임베딩 군집화로 범주 내 하위 쟁점 분할 → subtopics.json
streamlit run app.py      # 인터랙티브 대시보드 (7개 뷰)
```

`01`은 폴라스(Polars)+DuckDB로 전수 적재·정제, `02`는 전수 집계를 수행하며 결과를 `outputs/`에 캐싱합니다.
`05`는 Ollama HTTP API(`/api/generate`, temperature=0)로 결정적 추론을 하고 `outputs/llm_cache.json`에 캐싱합니다.
`06`은 공식 train/test 분할을 그대로 사용하고, `07`은 첫 실행 시 ko-sroberta 모델(~400MB)을 자동 내려받습니다.

---

## 대시보드 (`app.py`)

`outputs/` 산출물만 읽어 시각화합니다(원본 재집계 없음). 다크 카드 테마(`.streamlit/config.toml`),
Plotly 인터랙션에서 줌/모드바는 비활성화, 탭 전환 시 리셋을 막기 위해 각 뷰를 `@st.fragment`로 감쌌습니다.

| 뷰 | 내용 | 데이터源 |
|---|---|---|
| 개요 | 범주별 분포 막대 + 댓글당 라벨 개수 분포 | `category_distribution.csv`, `nlabels_distribution.csv` |
| 범주 동시출현 | 히트맵 + 네트워크(임계값 슬라이더) | `cooccurrence_matrix.json`, `cooccurrence.csv` |
| 변별 키워드 | 범주별 TF-IDF 변별어 표/막대 | `distinctive_keywords.json` |
| 워드클라우드 | 범주별 워드클라우드 | `wordcloud.json` |
| LLM 심층요약 | 범주별 해석(리드) + 표적집단·반복프레임·핵심쟁점 | `llm_issue_summary.json` |
| 분류 성능 | 다중라벨 F1(범주별·micro·macro) | `classification_report.json` |
| 하위 쟁점 | 임베딩 군집(키워드·예시) + PCA 2D 산점도 | `subtopics.json` |

---

## 주요 결과

### 전수 집계 (108,851건)

- **혐오 포함 49,318건(45.3%)** · 비혐오 59,533건(54.7%)
- 범주별: 혐오욕설 16,021 · 정치성향 11,769 · 출신 10,095 · 외모 8,666 · 성차별 7,885 · 연령 7,195 · 종교 2,368 · 인종 319
- 단일 라벨 87.7% · 다중 라벨 12.3% — 라벨 하나로는 안 드러나는 범주 간 중첩 존재
- 동시출현 최다: 정치성향+혐오욕설(2,216), 외모+혐오욕설(1,949), 출신+혐오욕설(1,795)

### 다중라벨 분류 베이스라인 (`06_classify.py`)

TF-IDF 문자 n-gram(char_wb 2–4) + OneVsRest 로지스틱회귀(`class_weight=balanced`).
표현 텍스트만으로 8개 범주를 얼마나 맞히는지 test 21,621건으로 정량 평가.

- **micro-F1 0.760 · macro-F1 0.707**
- 범주별 F1: 혐오욕설 0.824 · 정치성향 0.787 · 연령 0.775 · 종교 0.751 · 출신 0.734 · 외모 0.732 · 성차별 0.677 · **인종 0.372**
- 인종차별은 학습 표본(support 58)이 극히 적어 성능이 낮음 — 데이터 불균형의 직접적 결과

### 하위 쟁점 군집화 (`07_subtopics.py`)

범주별 대표 댓글을 ko-sroberta로 임베딩 → KMeans(k=4)로 하위 군집 분할 → 군집별 TF-IDF 변별 키워드·대표 문장·PCA 2D 좌표 산출. 하나의 범주 안에서도 서로 다른 표현·표적이 갈라지는 구조를 드러냅니다.

`outputs/`에 집계 CSV·동시출현 행렬·변별 키워드·워드클라우드 데이터·LLM 요약·분류 리포트·하위 쟁점·그림 4종이 포함됩니다.

---

## 결과물 구성

| 파일 | 내용 |
|---|---|
| `outputs/category_distribution.csv` | 범주별 분포 |
| `outputs/nlabels_distribution.csv` | 댓글당 라벨 개수 분포 |
| `outputs/cooccurrence.csv` / `cooccurrence_matrix.json` | 범주 동시출현 |
| `outputs/distinctive_keywords.json` | 범주별 TF-IDF 변별 키워드 |
| `outputs/llm_input_samples.json` | 범주별 대표 샘플 (LLM 입력) |
| `outputs/llm_issue_summary.json` | 범주별 LLM 쟁점 요약(해석·표적·프레임·쟁점) |
| `outputs/classification_report.json` | 다중라벨 분류 F1 평가 결과 |
| `outputs/subtopics.json` | 범주 내 하위 쟁점 군집(키워드·예시·2D 좌표) |
| `outputs/fig1~4.png` | 분포 막대 · 동시출현 히트맵 · 네트워크 · 워드클라우드 |
| `common.py` | 공통 상수·경로·헬퍼 (파이프라인·대시보드가 공유) |
| `app.py` | Streamlit 인터랙티브 대시보드 (7개 뷰) |

---

## 구현 메모

- **공통 모듈** `common.py` — 경로(`DATA`/`OUT`), 라벨 정본(`LABELS_KR`), 범주 순서(`CATS`), 색상(`RED`/`DARK`), 한글 폰트 설정·JSON 헬퍼를 한 곳에 모아 파이프라인과 대시보드가 공유합니다.
- **LLM 출력 안정화** — `ollama run`은 터미널 줄바꿈으로 태그가 깨져, HTTP API + temperature=0 + 관대한 파서([대괄호]/콜론/위치 기반 폴백) + 재시도로 처리합니다.
- **다크 카드 UI** — `st.container(border=True)` + CSS 주입으로 카드화, Plotly는 `plotly_dark` 템플릿·투명 배경, 차트 강조색(빨강 `#c0392b`)은 유지합니다.

### macOS 참고

- 한글 폰트: `/System/Library/Fonts/Supplemental/AppleGothic.ttf` 사용 (matplotlib·워드클라우드)
- Homebrew `python@3.11`의 `pyexpat`가 시스템 expat에 잘못 링크되어 venv 생성이 실패하는 경우, `pyexpat.so`를 Homebrew expat으로 재링크(`install_name_tool` + `codesign`)하면 해결됩니다.

---

## 윤리 고지

본 저장소는 **연구·교육 및 혐오 표현 모더레이션 목적**의 분석 결과물입니다. 키워드·표본은 공개 데이터셋 K-MHaS에서 비롯된 것으로, 차별 조장이 아니라 차별 완화·탐지 연구를 위해서만 사용해야 합니다. 데이터가 2018~2020년 연예 뉴스 댓글에 편중되어 있어, 해석은 해당 데이터 범위 내로 한정됩니다.
