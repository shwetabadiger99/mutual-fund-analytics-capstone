import sys
from pathlib import Path

import pymupdf

PAGE_NAMES = ["page1_industry_overview", "page2_fund_performance", "page3_investor_analytics", "page4_sip_market_trends"]


def main():
    here = Path(__file__).resolve().parent
    pdf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "Dashboard.pdf"
    out_dir = here / "screenshots"
    if not pdf_path.exists():
        raise SystemExit(f"PDF not found: {pdf_path}")
    out_dir.mkdir(exist_ok=True)

    doc = pymupdf.open(pdf_path)
    for i, page in enumerate(doc):
        name = PAGE_NAMES[i] if i < len(PAGE_NAMES) else f"page{i + 1}"
        out = out_dir / f"{name}.png"
        page.get_pixmap(dpi=200).save(out)
        print(f"Saved {out}")
    print(f"{len(doc)} pages exported")


if __name__ == "__main__":
    main()
