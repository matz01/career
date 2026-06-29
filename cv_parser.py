from pathlib import Path
import pdfplumber

CV_PATH = Path("CV_Matteo_Villa_EN.pdf")

def parse_cv(path: Path = CV_PATH) -> str:
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)
