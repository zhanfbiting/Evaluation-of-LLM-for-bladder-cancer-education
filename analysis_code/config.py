from pathlib import Path
import os
import pandas as pd


CODE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = CODE_DIR.parent

SUMMARY_DIR = PROJECT_DIR / "source_data" / "model_outputs"

TABLE_S1 = PROJECT_DIR / "Supplementary_Table_S1.xlsx"
TABLE_S2 = PROJECT_DIR / "Supplementary_Table_S2.xlsx"
TABLE_S3 = PROJECT_DIR / "Supplementary_Table_S3.xlsx"
OUTPUT_DIR = Path(os.environ.get("APJON_RESULTS_DIR", PROJECT_DIR / "analysis_results"))
TABLE_DIR = OUTPUT_DIR
FIGURE_DIR = OUTPUT_DIR / "figures"
MPLCONFIG_DIR = OUTPUT_DIR / ".mplconfig"
GLOSSARY_TXT = CODE_DIR / "medical_glossary.txt"

MODEL_ID_ORDER = ["deepseek", "doubao", "yuanbao"]
MODEL_LABEL_MAP = {
    "deepseek": "DeepSeek",
    "doubao": "Doubao",
    "yuanbao": "Yuanbao",
}
MODEL_DOCX_MAP = {
    "deepseek": SUMMARY_DIR / "deepseek_raw.docx",
    "doubao": SUMMARY_DIR / "doubao_raw.docx",
    "yuanbao": SUMMARY_DIR / "yuanbao_raw.docx",
}

_questions = pd.read_excel(TABLE_S1, sheet_name="Questions")
QUESTION_META = [
    (int(r.archive_question_id), int(r.paper_question_id), r.question_text, r.question_short)
    for r in _questions.itertuples(index=False)
]
_themes = pd.read_excel(TABLE_S3, sheet_name="Risk_themes")
RISK_THEME_ORDER = _themes["Chinese label"].tolist()
def _saaty_value(value):
    """Recover exact Saaty ratios from Excel's finite-precision decimals."""
    allowed = [1 / i for i in range(2, 10)] + list(range(1, 10))
    nearest = min(allowed, key=lambda candidate: abs(float(value) - candidate))
    if abs(float(value) - nearest) > 1e-12:
        raise ValueError("A pairwise judgment is outside the stated Saaty scale.")
    return nearest

AHP_EXPERT_PAIRWISE_MATRICES = {
    name: [[_saaty_value(v) for v in row] for row in pd.read_excel(TABLE_S3, sheet_name=name).iloc[:, 1:].to_numpy(dtype=float)]
    for name in ["expert_1", "expert_2", "expert_3"]
}

QUESTION_ITEM_LABELS = {
    "q1": "Clear aims",
    "q2": "Achieves aims",
    "q3": "Relevance",
    "q4": "Sources",
    "q5": "Timeliness",
    "q6": "Balance",
    "q7": "Support resources",
    "q8": "Uncertainty",
}

PLOT_COLORS = {
    "deepseek": "#1F4E79",
    "doubao": "#A52A2A",
    "yuanbao": "#556B2F",
}
PLOT_LINESTYLES = {
    "deepseek": "-",
    "doubao": "--",
    "yuanbao": "-.",
}

TITLE_SIZE = 24
LABEL_SIZE = 22
TICK_SIZE = 20
LEGEND_SIZE = 20
LINE_WIDTH = 5
MARKER_SIZE = 13
