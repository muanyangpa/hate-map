"""공통 상수·경로·헬퍼 — 파이프라인 스크립트(01~05)와 대시보드(app.py)가 공유한다."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT = BASE / "outputs"

# 라벨 정본 (01_load_clean에서 라벨 ID → 한국어 범주명 매핑에 사용). 8 = 비혐오.
LABELS_KR = {0: "출신차별", 1: "외모차별", 2: "정치성향차별", 3: "혐오욕설",
             4: "연령차별", 5: "성차별", 6: "인종차별", 7: "종교차별", 8: "비혐오"}

# 혐오 8범주 정본 순서. (02_aggregate가 동시출현 행렬·히트맵 축 순서로 쓰던 순서를
#  그대로 정본으로 채택 — 기존 산출물·그림과의 호환을 위해 순서를 유지한다.)
CATS = ["정치성향차별", "혐오욕설", "외모차별", "연령차별",
        "성차별", "출신차별", "인종차별", "종교차별"]

FONT = "/System/Library/Fonts/Supplemental/AppleGothic.ttf"
RED, DARK = "#c0392b", "#34495e"


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_json(obj, path, indent=None):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)


def setup_korean_font():
    """matplotlib 한글 폰트 설정. matplotlib 백엔드 설정 후 호출한다."""
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    fm.fontManager.addfont(FONT)
    plt.rcParams["font.family"] = fm.FontProperties(fname=FONT).get_name()
    plt.rcParams["axes.unicode_minus"] = False
