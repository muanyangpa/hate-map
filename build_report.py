"""최종보고서.docx 생성기 — 기존 계획서/중간보고서 양식 계승.
캡쳐는 사용자가 한글에서 [캡쳐 삽입] 자리에 넣는다.
실행: /usr/bin/python3 build_report.py   (시스템 python에 python-docx 설치됨)
"""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from pathlib import Path

FONT = "맑은 고딕"
doc = Document()


def set_ea(style):
    style.font.name = FONT
    rpr = style.element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), FONT)


n = doc.styles["Normal"]; n.font.size = Pt(10.5); set_ea(n)
for h in ("Heading 1", "Heading 2", "Title"):
    set_ea(doc.styles[h])


def para(text="", bold=False, size=None, align=None, color=None, italic=False):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if color: r.font.color.rgb = RGBColor(*color)
    if align: p.alignment = align
    return p


def h1(t): doc.add_heading(t, level=1)
def h2(t): doc.add_heading(t, level=2)


def capture(label):
    p = doc.add_paragraph()
    r = p.add_run(f"📷 [캡쳐 삽입: {label}]")
    r.italic = True; r.bold = True; r.font.color.rgb = RGBColor(0xC0, 0x39, 0x2B)
    p.paragraph_format.left_indent = Pt(12)


def table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"
    for i, htxt in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ""
        run = c.paragraphs[0].add_run(htxt); run.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
    return t


# ── 표지 ──────────────────────────────────────────────
for _ in range(3): doc.add_paragraph()
para("프로젝트 최종보고서", bold=True, size=26, align=WD_ALIGN_PARAGRAPH.CENTER)
para("(Hate Map)", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER)
for _ in range(2): doc.add_paragraph()
para("로컬 AI 기반 온라인 혐오·차별 표현 대규모 분석 및 시각화", size=12,
     align=WD_ALIGN_PARAGRAPH.CENTER)
for _ in range(4): doc.add_paragraph()
for line in ["과  목  명 : 빅데이터분석및시각화", "학       과 : 컴퓨터공학과",
             "학       번 : 229135", "이       름 : 양지호",
             "담 당 교 수 : 임현병 교수님"]:
    para("\t\t\t" + line, size=12)
doc.add_page_break()

# ── 1. 개요 ───────────────────────────────────────────
h1("1. 최종보고 개요")
para("본 보고서는 14일 일정으로 진행한 본 프로젝트의 전 과정(1~14일차) 수행 결과를 종합한다. "
     "K-MHaS 공개 데이터셋(한국어 온라인 뉴스 댓글, 8개 혐오 범주 다중 라벨)을 정제 후 108,851건을 대상으로 "
     "전수 집계하고, 범주별 변별 키워드(TF-IDF)와 로컬 소형 LLM(Ollama·Qwen2.5 3B)의 쟁점 요약을 도출하였으며, "
     "이를 인터랙티브 대시보드(Streamlit)로 통합 시각화하였다. "
     "핵심 질문은 “어떤 사회 집단이, 어떤 표현·맥락으로 혐오의 대상이 되는가”이다.")
para("중간보고서가 1~7일차(환경구축·적재·정제·전수집계·심층분석)를 다루었다면, 본 최종보고서는 그 결과를 "
     "이어받아 8~10일차 시각화 대시보드 구현과 11~14일차 통합·검증·문서화까지의 결과를 포함한다.")

# ── 2. 일정 ───────────────────────────────────────────
h1("2. 추진일정 대비 진행현황")
para("계획 대비 전 단계를 완료하였다(● = 완료).")
table(["작업 / 일정", "1–2일", "3–4일", "5–7일", "8–10일", "11–14일"],
      [["기획·환경설정·데이터 확보", "●", "", "", "", ""],
       ["적재·전처리(Polars/DuckDB)", "", "●", "", "", ""],
       ["전수 집계 + 로컬 모델 심층 분석", "", "", "●", "", ""],
       ["시각화 대시보드 구현", "", "", "", "●", ""],
       ["통합·검증·문서화·배포", "", "", "", "", "●"]])

# ── 3. 단계별 수행 ────────────────────────────────────
h1("3. 단계별 수행 내용 및 결과")

h2("3.1 환경 구축 및 데이터 확보 (1–2일차)")
para("일정 리스크가 큰 환경 구축을 선행하였다. MacBook(Apple M1, 8GB)·Python 3.11(arm64)에서 "
     "Polars·DuckDB 동작을 검증하고, 8GB에 적합한 소형 LLM(Qwen2.5 3B)을 Ollama로 내려받아 한국어 성능을 "
     "사전 점검하였다. K-MHaS 3개 분할(train 78,977·valid 8,776·test 21,939)과 라벨 체계(8범주+비혐오, 다중 라벨)를 확보·확인하였다.")
capture("Ollama 설치 및 한국어 성능 점검 화면 / K-MHaS 데이터 확보")

h2("3.2 데이터 적재·정제 (3–4일차)")
para("Polars로 3개 분할을 결합 적재(109,692건)하고, 결측·공백 제거 후 문장+라벨이 동일한 완전 중복 841건을 "
     "제거하여 최종 108,851건을 확정하였다(Parquet 캐시로 재적재 비용 제거). 혐오 포함 댓글은 49,318건(45.3%), "
     "비혐오는 59,533건(54.7%)으로, 데이터의 약 절반이 혐오 라벨을 포함한다.")
capture("data/kmhas_clean.parquet 라벨 분석 결과")

h2("3.3 대용량 전수 집계 (5–7일차)")
para("DuckDB·Polars로 108,851건 전수에 대해 범주 분포·라벨 개수·범주 동시출현을 집계하였다(표본 추출 없음).")
para("(1) 범주별 분포 — 혐오욕설이 최다이며, 종교·인종차별은 데이터 편중으로 소수이다.", bold=True)
table(["범주", "건수", "범주", "건수"],
      [["혐오욕설", "16,021", "성차별", "7,885"],
       ["정치성향차별", "11,769", "연령차별", "7,195"],
       ["출신차별", "10,095", "종교차별", "2,368"],
       ["외모차별", "8,666", "인종차별", "319"]])
para("(2) 댓글당 라벨 개수 — 단일 라벨 87.7%, 다중 라벨(2개 이상) 12.3%(2개 10.9%·3개 1.3%·4개 0.1%). "
     "라벨 하나로는 드러나지 않는 범주 간 중첩이 실제로 존재함을 확인하였다.", bold=False)
para("(3) 범주 동시출현 — 혐오욕설은 거의 모든 범주와 결합하는 강화어이며, 정치성향·출신·성차별은 서로 강하게 얽힌다.")
table(["범주 A", "범주 B", "동시출현"],
      [["정치성향차별", "혐오욕설", "2,216"], ["외모차별", "혐오욕설", "1,949"],
       ["출신차별", "혐오욕설", "1,795"], ["성차별", "출신차별", "1,518"],
       ["성차별", "혐오욕설", "1,367"]])
capture("[그림1] 범주별 분포 · [그림2] 동시출현 히트맵 (outputs/fig1·fig2)")

h2("3.4 범주별 키워드·변별어 분석 (5–7일차)")
para("TF-IDF 기반 변별 키워드(해당 범주에서만 두드러지는 단어)를 추출하여, 라벨이 ‘무엇에 대한 혐오인지’만 "
     "알려주는 한계를 넘어 각 범주가 어떤 표현으로 구성되는지를 정량화하였다(연구·교육 목적 분석 결과로, "
     "차별 완화·모더레이션 관점에서만 사용).")
table(["범주", "변별 키워드 상위 (TF-IDF)"],
      [["정치성향차별", "문재인, 자한당, 토착왜구, 빨갱이, 대깨문, 좌파"],
       ["출신차별", "전라도, 짱깨/짱개, 조선족, 쪽바리, 한남, 경상도"],
       ["연령차별", "틀딱, 틀딱충, 노친네, 꼰대, 나이"],
       ["외모차별", "돼지, 쿵쾅이, 뚱뚱보, 못생긴, 북돼지"],
       ["성차별 / 종교 / 인종", "여자·남자·계집·페미 / 개독교·이단·사이비 / 흑인·양키·깜둥이"]])

h2("3.5 로컬 AI 심층 분석 및 언어누수 개선 (5–7일차 보완)")
para("범주별 대표 샘플 64건(범주당 8건)을 추출하고, Ollama 배치 추론으로 범주별 ‘주요 표적·반복 프레임·핵심 쟁점’을 "
     "요약하였다(결과 캐싱으로 재실행 비용 제거). 요약 결과는 표본 수작업 대조로 타당성을 검증하였다.")
para("검증 과정에서 3B 소형 모델의 한계로 일부 범주 요약에 한국어 외 문자가 섞이는 언어누수(예: 연령차별 요약의 "
     "영어 ‘aging people’, 성차별 요약의 한자 ‘婚’)를 발견하였다. 이를 두 단계로 보완하였다. "
     "① 프롬프트 강화: 한국어 외 문자(영어 단어·한자·일본어 등)를 한 글자도 쓰지 말고, 답을 마치기 전 비한글 문자를 "
     "모두 한글로 고쳐 다시 쓰도록 명시하고 출력 형식을 3행으로 고정하였다. "
     "② 후처리: 출력에서 라틴·한자·가나·키릴 등 비한글 문자열을 제거하는 함수(strip_non_korean)를 추가하여 "
     "캐싱 전에 적용하였다. 프롬프트 변경으로 캐시 키가 갱신되므로 재실행 시 한국어로 일관된 요약을 얻는다.")
capture("개선 전/후 LLM 요약 비교 (예: 연령차별·성차별)")
capture("실제 댓글 표본과 LLM 요약의 표적·프레임·쟁점 대조(타당성 검증)")

h2("3.6 시각화 대시보드 구현 (8–10일차)")
para("전수 집계 결과(outputs/)를 읽어 시각화하는 단일 파일 Streamlit 앱(app.py)을 구현하였다. "
     "108,851건 원본을 다시 집계하지 않고 캐싱된 산출물을 읽으므로 8GB M1에서도 가볍게 구동된다. "
     "사이드바·위젯으로 범주 선택과 동시출현 임계값(슬라이더)을 조절하는 인터랙티브 구성이며, "
     "막대·히트맵은 Plotly로, 네트워크·워드클라우드는 matplotlib(AppleGothic 한글 폰트)로 렌더링한다.")
para("대시보드는 다음 5개 뷰로 구성된다.")
table(["뷰", "내용", "인터랙션"],
      [["개요", "범주별 분포 막대 + 댓글당 라벨 개수 분포", "Plotly 호버·정렬"],
       ["범주 동시출현", "동시출현 히트맵 + 네트워크 + 상위 쌍", "임계값 슬라이더"],
       ["변별 키워드", "범주별 TF-IDF 변별어 막대", "범주 선택"],
       ["워드클라우드", "범주별 키워드 워드클라우드", "범주 선택"],
       ["LLM 심층요약", "범주별 표적·반복 프레임·핵심 쟁점 요약", "범주 선택"]])
capture("streamlit run app.py 실행 — 개요 뷰")
capture("범주 동시출현 뷰(히트맵+네트워크, 임계값 슬라이더 조절)")
capture("변별 키워드 뷰 / 워드클라우드 뷰 / LLM 심층요약 뷰")

h2("3.7 통합·검증·문서화·배포 (11–14일차)")
para("적재·정제(01)→집계(02)→키워드(03)→시각화(04)→로컬 LLM(05)→대시보드(app.py)로 이어지는 파이프라인이 "
     "일관되게 동작함을 확인하고, 의존성(requirements.txt)에 streamlit·plotly를 정리하였다. "
     "분석 결과의 타당성은 범주별 대표 표본을 수작업으로 대조해 검증하였다. "
     "전 과정과 결과물은 README로 문서화하여 GitHub 공개 저장소에 정리하였다. "
     "배포는 본 프로젝트의 범위에 맞추어 로컬 실행(streamlit run app.py) 데모로 한정하였다.")
capture("streamlit 로컬 구동 화면 / 프로젝트 GitHub 저장소·커밋 로그")

# ── 4. 최종 결과물 ────────────────────────────────────
h1("4. 최종 결과물 구성")
table(["구성", "산출물"],
      [["적재·정제", "data/kmhas_clean.parquet (108,851건)"],
       ["전수 집계", "category_distribution.csv · nlabels_distribution.csv · cooccurrence.csv/.json"],
       ["키워드", "distinctive_keywords.json · wordcloud.json · llm_input_samples.json"],
       ["로컬 LLM", "llm_issue_summary.json (범주별 쟁점 요약)"],
       ["정적 시각화", "fig1 분포 · fig2 히트맵 · fig3 네트워크 · fig4 워드클라우드"],
       ["인터랙티브 대시보드", "app.py (Streamlit, 5개 뷰)"]])
capture("대시보드 대표 화면(전체 레이아웃)")

# ── 5. 결론 ───────────────────────────────────────────
h1("5. 결론 및 기대효과·한계")
para("라벨 집계만으로는 보이지 않던 혐오 표현의 구체적 양상과 범주 간 중첩을 변별 키워드·동시출현·로컬 LLM 요약으로 "
     "드러내고, 이를 하나의 인터랙티브 대시보드로 통합하였다. 전 과정을 비용 없이 로컬에서 재현·확장할 수 있어 "
     "모더레이션 정책·사회 연구의 근거 자료로 활용할 수 있다.")
para("한계: 데이터가 2018~2020년 연예뉴스 댓글에 편중되어 있어 해석은 해당 범위로 한정한다(종교·인종 범주는 소수). "
     "로컬 3B 모델의 요약은 보조적 수단으로, 표본 대조 검증을 전제로 사용해야 한다. "
     "본 결과물은 연구·교육 및 혐오 표현 모더레이션 목적의 분석으로, 차별 조장이 아니라 차별 완화·탐지 연구를 위해서만 사용한다.")

# ── 6. 유지보수 ───────────────────────────────────────
h1("6. 유지보수 (대시보드 개선 이력)")
para("초기 구현 이후 대시보드 사용성과 분석 결과의 가독성을 높이기 위해 다음을 보완하였다.")
for item in [
    "대시보드를 카드형 다크 테마로 리디자인하였다(테마 설정·CSS, Plotly 다크 템플릿 적용).",
    "그래프의 줌·모드바를 제거하여 정적 보고에 적합한 화면으로 정리하였다.",
    "헤더·캡션 문구를 ‘Hate Map’과 핵심 질문 중심으로 정리하였다.",
    "LLM 심층요약을 표적집단·반복프레임·핵심쟁점·해석 4항목으로 구조화하고, 자연어 해석을 상단에 배치하였다.",
    "로컬 LLM 호출을 ollama run에서 HTTP API로 교체하고, temperature 0·관대한 파서·재시도로 출력 형식을 안정화하였다.",
    "탭 안의 위젯 조작 시 첫 탭으로 돌아가던 오류를 st.fragment로 해결하였다.",
    "공통 모듈(common.py)을 도입해 범주·경로·폰트·색상·JSON 처리를 일원화하고 중복·미사용 코드를 제거하였다.",
]:
    p = para("• " + item); p.paragraph_format.left_indent = Pt(12)

# ── 7. 참고문헌 ───────────────────────────────────────
h1("7. 참고문헌")
for ref in [
    "J. Lee et al., K-MHaS: A Multi-label Hate Speech Detection Dataset in Korean Online News Comments, COLING 2022. (GitHub: adlnlp/K-MHaS)",
    "Ollama, https://ollama.com / sentence-transformers, https://sbert.net",
    "Streamlit, https://docs.streamlit.io / Plotly, https://plotly.com/python",
    "DuckDB, https://duckdb.org/docs / Polars, https://docs.pola.rs (접속 2026)",
]:
    p = doc.add_paragraph(ref); p.paragraph_format.left_indent = Pt(12)
doc.add_paragraph()
para("GitHub 저장소: https://github.com/muanyangpa/hate-map", bold=True)

out = Path(__file__).resolve().parent / "최종보고서.docx"
doc.save(out)
print(f"[저장] {out}")
