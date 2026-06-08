# 혐오의 지도 (Hate Map)

> 로컬 AI 기반 한국어 온라인 혐오·차별 표현 대규모 분석 및 시각화

K-MHaS 공개 데이터셋(한국어 뉴스 댓글, 8개 혐오 범주 다중 라벨)을 **전수(108,851건) 집계**하고,
로컬 소형 LLM(Ollama / Qwen2.5 3B)으로 범주별 쟁점을 요약하는 1인 분석 프로젝트입니다.
핵심 질문은 **"어떤 사회 집단이, 어떤 표현·맥락으로 혐오의 대상이 되는가"** 입니다.

## 데이터

- 출처: [adlnlp/K-MHaS](https://github.com/adlnlp/K-MHaS) (COLING 2022)
- 분할: train 78,977 · valid 8,776 · test 21,939 (원본 합 109,692건)
- 라벨: `0` 출신차별 · `1` 외모차별 · `2` 정치성향차별 · `3` 혐오욕설 · `4` 연령차별 · `5` 성차별 · `6` 인종차별 · `7` 종교차별 · `8` 비혐오 (다중 라벨)

## 환경

- macOS (Apple M1, 8GB) · **Python 3.11 (arm64)**
- [Ollama](https://ollama.com) (로컬 LLM, Metal 가속)

```bash
# 1) 데이터 확보
git clone https://github.com/adlnlp/K-MHaS.git data/K-MHaS

# 2) 가상환경 + 의존성
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3) 로컬 LLM 모델
ollama pull qwen2.5:3b
```

## 실행 순서

```bash
python 01_load_clean.py   # 적재·정제 → data/kmhas_clean.parquet (109,692 → 108,851건, 중복 841 제거)
python 02_aggregate.py    # 전수 집계 → 범주 분포 / 라벨 개수 / 동시출현 (outputs/*.csv, *.json)
python 03_keywords.py     # TF-IDF 변별 키워드 + 범주별 대표 샘플 64건 추출
python 04_visualize.py    # 시각화 4종 → outputs/fig1~4.png
python 05_local_llm.py    # 로컬 LLM 범주별 쟁점 요약(주요 표적·반복 프레임·핵심 쟁점) + 캐싱
streamlit run app.py      # 8~10일차: 인터랙티브 대시보드(개요·동시출현·키워드·워드클라우드·LLM요약)
```

## 주요 결과

- 전체 108,851건 중 **혐오 포함 49,318건(45.3%)** · 비혐오 59,533건(54.7%)
- 범주별: 혐오욕설 16,021 · 정치성향 11,769 · 출신 10,095 · 외모 8,666 · 성차별 7,885 · 연령 7,195 · 종교 2,368 · 인종 319
- 단일 라벨 87.7% · 다중 라벨 12.3% — 라벨 하나로는 안 드러나는 범주 간 중첩 존재
- 동시출현 최다: 정치성향+혐오욕설(2,216), 외모+혐오욕설(1,949), 출신+혐오욕설(1,795)

`outputs/`에 집계 CSV·동시출현 행렬·변별 키워드·워드클라우드 데이터·LLM 요약(`llm_issue_summary.json`)·그림 4종이 포함됩니다.

## 결과물 구성

| 파일 | 내용 |
|---|---|
| `outputs/category_distribution.csv` | 범주별 분포 |
| `outputs/nlabels_distribution.csv` | 댓글당 라벨 개수 분포 |
| `outputs/cooccurrence.csv` / `cooccurrence_matrix.json` | 범주 동시출현 |
| `outputs/distinctive_keywords.json` | 범주별 TF-IDF 변별 키워드 |
| `outputs/llm_input_samples.json` | 범주별 대표 샘플 64건 (LLM 입력) |
| `outputs/llm_issue_summary.json` | 범주별 LLM 쟁점 요약 |
| `outputs/fig1~4.png` | 분포 막대 · 동시출현 히트맵 · 네트워크 · 워드클라우드 |
| `app.py` | Streamlit 인터랙티브 대시보드 (5개 뷰, `outputs/` 결과를 읽어 시각화) |

## macOS 참고

- 한글 폰트: `04_visualize.py`는 macOS 기본 글꼴 `/System/Library/Fonts/Supplemental/AppleGothic.ttf` 사용
- Homebrew `python@3.11`의 `pyexpat`가 시스템 expat에 잘못 링크되어 venv 생성이 실패하는 경우, `pyexpat.so`를 Homebrew expat으로 재링크(`install_name_tool` + `codesign`)하면 해결됩니다.

## 윤리 고지

본 저장소는 **연구·교육 및 혐오 표현 모더레이션 목적**의 분석 결과물입니다. 키워드·표본은 공개 데이터셋 K-MHaS에서 비롯된 것으로, 차별 조장이 아니라 차별 완화·탐지 연구를 위해서만 사용해야 합니다. 데이터가 2018~2020년 연예 뉴스 댓글에 편중되어 있어, 해석은 해당 데이터 범위 내로 한정됩니다.
