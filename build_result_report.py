"""결과보고서.docx 생성기 — IT 프로젝트 결과보고서 표준 목차에,
계획서/중간보고서(HWP)의 디자인·스타일(표지·번호체계·표·어조)을 계승한다.
본문(1~6장)은 실행화면 캡쳐 영역(박스)을 포함해 3페이지 이내로 압축한다(표지·부록 제외).
실행: /usr/bin/python3 build_result_report.py   (시스템 python에 python-docx 설치됨)
"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.oxml.ns import qn

FONT = "맑은 고딕"
doc = Document()


def set_ea(style):
    style.font.name = FONT
    rpr = style.element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), FONT)


n = doc.styles["Normal"]; n.font.size = Pt(10); set_ea(n)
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


def field(label, value):
    p = doc.add_paragraph()
    r = p.add_run(label + " : "); r.bold = True
    p.add_run(value)
    p.paragraph_format.left_indent = Pt(12)
    return p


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


def capbox(label, height_cm=5.2):
    """실행화면 캡쳐를 붙일 빈 박스(고정 높이)를 확보한다. 사용자가 박스 안에 캡쳐를 삽입한다."""
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"
    row = t.rows[0]; row.height = Cm(height_cm); row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
    p = row.cells[0].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"[ 실행화면 캡쳐 영역 — {label} ]")
    r.italic = True; r.font.color.rgb = RGBColor(0x90, 0x90, 0x90)
    return t


# ── 표지 (3페이지 산정 제외) ─────────────────────────
for _ in range(3): doc.add_paragraph()
para("프로젝트 결과보고서", bold=True, size=26, align=WD_ALIGN_PARAGRAPH.CENTER)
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

# ── 본문 (1~6장, 캡쳐 영역 포함 3페이지 이내) ────────
h1("1. 프로젝트 개요")
field("프로젝트명", "Hate Map — 로컬 AI 기반 온라인 혐오·차별 표현 대규모 분석 및 시각화")
field("수행 기간·인력", "14일(2주) · 개인 프로젝트(1인 수행)")
field("추진 배경·목적",
      "수십만 건의 댓글을 사람이 모두 읽기는 불가능하다. 대규모 데이터를 자동 집계하고 로컬 AI로 핵심 "
      "쟁점을 요약해, 어떤 집단이 어떤 맥락에서 표적이 되는지를 드러내 모더레이션·사회 연구의 근거를 제공한다.")
field("프로젝트 범위·목표",
      "K-MHaS 공개 데이터셋을 정제한 108,851건 전수를 대상으로 8개 혐오 범주의 분포·중첩·표현 양상을 "
      "집계·요약·시각화한다. “어떤 집단이 어떤 표현·맥락으로 혐오의 대상이 되는가”에 답하는 적재·정제 "
      "파이프라인, 전수 집계+로컬 모델 분석, 인터랙티브 대시보드를 완성하고 오픈소스로 공개한다. "
      "데이터가 2018~2020 연예뉴스 댓글에 편중되어 해석은 해당 범위로 한정한다.")

h1("2. 데이터 분석 환경 및 수집")
para("분석 환경 — MacBook(Apple M1, 8GB)·Python에서 Polars·DuckDB(전수 집계), Ollama·Qwen2.5 3B"
     "(로컬 LLM, Metal 가속), Streamlit·Plotly·matplotlib·wordcloud(시각화)로 구성하여, 8GB 환경에서 "
     "비용 없이 전 과정을 재현·확장할 수 있게 하였다.", bold=False)
para("데이터 확보 — 별도 크롤링 없이 공개 데이터셋(adlnlp/K-MHaS)의 train·valid·test 전량"
     "(78,977·8,776·21,939)을 확보·결합하였다. 8개 혐오 범주+비혐오의 다중 라벨이 부여된 정형 데이터로, "
     "별도 라벨링 없이 집계·분석에 활용하였다.")

h1("3. 데이터 전처리 (EDA)")
para("정제 — 3개 분할 결합 적재(109,692건) 후 결측·공백 제거와 문장+라벨 완전 중복 841건 제거로 "
     "108,851건을 확정하였다(Parquet 캐시로 재적재 비용 제거). 혐오 포함 49,318건(45.3%), 비혐오 "
     "59,533건(54.7%)으로 약 절반이 혐오 라벨을 포함한다.")
para("데이터 탐색 — 수치 변수 상관분석 대신 다중 라벨 구조에 맞추어 범주 분포·라벨 개수·범주 동시출현을 "
     "전수 탐색하였다. (1) 범주별 분포는 혐오욕설이 최다이며 종교·인종차별은 데이터 편중으로 소수이다.")
table(["범주", "건수", "범주", "건수", "범주", "건수"],
      [["혐오욕설", "16,021", "외모차별", "8,666", "종교차별", "2,368"],
       ["정치성향차별", "11,769", "성차별", "7,885", "인종차별", "319"],
       ["출신차별", "10,095", "연령차별", "7,195", "—", "—"]])
para("(2) 댓글당 라벨 개수는 단일 87.7%·다중 12.3%(2개 10.9%·3개 1.3%·4개 0.1%)로, 라벨 하나로는 "
     "드러나지 않는 범주 간 중첩이 존재한다. (3) 범주 동시출현에서 혐오욕설은 거의 모든 범주와 결합하는 "
     "강화어이며(정치성향+혐오욕설 2,216, 외모+혐오욕설 1,949), 정치성향·출신·성차별이 서로 강하게 얽힌다.")

h1("4. 분석 방법론 및 평가")
para("라벨된 데이터의 ‘표현 양상’을 드러내는 집계·요약과 함께, 표현만으로 범주를 얼마나 맞히는지 경량 분류 "
     "베이스라인으로 정량 평가하여 분석의 타당성을 보강하였다.")
para("분석 방법론 — (1) 전수 집계(기술통계)로 분포·라벨 개수·동시출현을 표본 없이 집계하고, (2) 범주에서만 "
     "두드러지는 표현을 TF-IDF 변별 키워드로 정량화하였으며, (3) 범주별 대표 샘플 64건을 Ollama(Qwen2.5 3B) "
     "HTTP API로 추론해 ‘표적집단·반복프레임·핵심쟁점·해석’ 4항목을 구조화 출력하였다(temperature 0·태그 "
     "파서·빈 항목 재시도·결과 캐싱으로 형식·비용을 안정화).")
table(["범주", "변별 키워드 상위 (TF-IDF)"],
      [["정치성향차별", "문재인, 자한당, 토착왜구, 빨갱이, 대깨문, 좌파"],
       ["출신차별", "전라도, 짱깨/짱개, 조선족, 쪽바리, 한남, 경상도"],
       ["연령·외모", "틀딱, 틀딱충, 꼰대, 나이 / 돼지, 쿵쾅이, 뚱뚱보, 못생긴"],
       ["성·종교·인종", "여자·계집·페미 / 개독교·이단·사이비 / 흑인·양키·깜둥이"]])
para("분류 베이스라인·평가 — 공식 train/test 분할(78,560/21,621)을 그대로 사용해 댓글 텍스트(TF-IDF 문자 "
     "n-gram)로 8개 범주를 예측하는 다중라벨 분류기(로지스틱회귀, 클래스 불균형 보정)를 학습·평가하였다. "
     "전체 micro-F1 0.760·macro-F1 0.707로, 데이터가 많은 범주는 높고 소수 범주(인종차별)는 클래스 불균형으로 낮다.")
table(["범주", "F1", "범주", "F1", "범주", "F1"],
      [["혐오욕설", "0.824", "정치성향차별", "0.787", "출신차별", "0.734"],
       ["외모차별", "0.732", "성차별", "0.677", "연령차별", "0.775"],
       ["종교차별", "0.751", "인종차별", "0.372", "—", "—"]])
para("분석 타당성 검증 — 정답이 없는 LLM 요약은 정성적으로 검증하였다. 범주별 표본과 요약의 표적·프레임·쟁점을 "
     "수작업 대조하고, 3B 모델의 언어누수(영어 ‘aging people’·한자 ‘婚’)와 형식 붕괴를 발견해 프롬프트 강화·"
     "비한글 후처리·관대한 파서·재시도로 보정하였다.")

h1("5. 분석 결과 및 인사이트")
para("주요 결과 — 라벨 집계만으로는 보이지 않던 표현 양상과 범주 간 중첩을 드러냈다. 혐오욕설은 강화어로 "
     "기능하고 정치성향·출신·성차별이 강하게 얽히며, 변별어로 각 범주의 표현 구성을, 로컬 LLM으로 범주별 "
     "표적·프레임·쟁점과 종합 자연어 해석을 도출하였다.")
para("시각화 대시보드 — 캐싱된 집계 결과를 읽는 단일 Streamlit 앱(app.py)으로, 카드형 다크 UI에 6개 뷰"
     "(개요·범주 동시출현·변별 키워드·워드클라우드·LLM 심층요약·분류 성능)를 제공하며 위젯 조작 시 활성 탭이 "
     "유지되도록 구성하였다. 막대·히트맵은 Plotly, 네트워크·워드클라우드는 matplotlib로 렌더링한다.")
capbox("대시보드 개요 · 범주 동시출현(히트맵·네트워크·슬라이더)")
capbox("LLM 심층요약(자연어 해석 + 표적집단·반복프레임·핵심쟁점)")
para("인사이트 — 사회·모더레이션 관점에서, 단일 라벨 탐지로는 포착되지 않는 ‘강화어로서의 욕설’과 "
     "‘정치·출신·성별 혐오의 결합’ 구조를 정량 확인하였다. 이는 특정 범주만 차단하는 모더레이션의 한계를 "
     "시사하며, 범주 간 중첩과 표현 양상을 함께 고려한 정책·연구의 근거가 된다.")

h1("6. 기대 효과 및 활용 방안")
para("기대 효과 — 라벨 너머의 표현 양상과 집단 간 중첩을 하나의 인터랙티브 대시보드로 통합해 모더레이션·"
     "연구 근거를 제공한다. 108,851건 전수를 표본 없이 집계하고 결과 캐싱으로 재실행 비용을 제거하였으며, "
     "전 과정을 무비용 로컬 환경에서 재현·확장할 수 있다.")
para("활용 방안·향후 개선 — 오픈소스로 공개하여 다른 데이터·이슈에 적용할 수 있다. 향후 데이터 편중 보완을 "
     "위한 도메인 확장, 임베딩 군집화를 통한 범주 내 하위 쟁점 분할, 더 큰 로컬 모델 적용을 고려한다. 로컬 "
     "3B 모델의 요약은 표본 대조 검증을 전제로 한 보조 수단이며, 본 결과물은 차별 완화·탐지 연구·교육 "
     "목적으로만 활용한다.")

# ── 부록 (3페이지 산정 제외) ─────────────────────────
doc.add_page_break()
h1("부록")

h2("추진일정 대비 진행현황")
para("계획 대비 전 단계(1~14일차)를 완료하였다(● = 완료).")
table(["작업 / 일정", "1–2일", "3–4일", "5–7일", "8–10일", "11–14일"],
      [["기획·환경설정·데이터 확보", "●", "", "", "", ""],
       ["적재·전처리(Polars/DuckDB)", "", "●", "", "", ""],
       ["전수 집계 + 로컬 모델 심층 분석", "", "", "●", "", ""],
       ["시각화 대시보드 구현", "", "", "", "●", ""],
       ["통합·검증·문서화·배포", "", "", "", "", "●"]])

h2("참고문헌")
for ref in [
    "J. Lee et al., K-MHaS: A Multi-label Hate Speech Detection Dataset in Korean Online News Comments, COLING 2022. (GitHub: adlnlp/K-MHaS)",
    "Ollama, https://ollama.com / sentence-transformers, https://sbert.net",
    "Streamlit, https://docs.streamlit.io / Plotly, https://plotly.com/python",
    "DuckDB, https://duckdb.org/docs / Polars, https://docs.pola.rs (접속 2026)",
]:
    p = doc.add_paragraph(ref); p.paragraph_format.left_indent = Pt(12)

h2("GitHub 저장소")
para("https://github.com/muanyangpa/hate-map", bold=True)

out = __import__("pathlib").Path(__file__).resolve().parent / "결과보고서.docx"
doc.save(out)
print(f"[저장] {out}")
