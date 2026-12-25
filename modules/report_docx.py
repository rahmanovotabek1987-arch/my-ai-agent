import io
from docx import Document
from docx.shared import Inches


def build_docx_report(title: str, desc_df, comparison_results: list, lang: str = "uz") -> bytes:
    doc = Document()
    doc.add_heading(title, level=1)

    if desc_df is not None and not desc_df.empty:
        h_desc = {
            "uz": "1. Тавсифий статистика",
            "ru": "1. Описательная статистика",
            "en": "1. Descriptive statistics",
        }
        doc.add_heading(h_desc.get(lang, h_desc["uz"]), level=2)

        table = doc.add_table(rows=1, cols=len(desc_df.columns))
        table.style = "Table Grid"
        for i, col in enumerate(desc_df.columns):
            table.rows[0].cells[i].text = str(col)
        for _, row in desc_df.iterrows():
            cells = table.add_row().cells
            for i, col in enumerate(desc_df.columns):
                cells[i].text = str(row[col])

    if comparison_results:
        h_cmp = {
            "uz": "2. Гуруҳларни таққослаш натижалари",
            "ru": "2. Сравнение групп",
            "en": "2. Group comparison results",
        }
        doc.add_heading(h_cmp.get(lang, h_cmp["uz"]), level=2)

        for res in comparison_results:
            if "error" in res:
                continue
            p = doc.add_paragraph()
            p.add_run(f"{res['variable']} ").bold = True
            p.add_run(f"| Method: {res['method']} | p = {res['p_formatted']}")
            if "group_stats" in res:
                g_text = ", ".join(f"{k}: {v}" for k, v in res["group_stats"].items())
                doc.add_paragraph(g_text, style="List Bullet")
            if res.get("chart_bytes"):
                doc.add_picture(io.BytesIO(res["chart_bytes"]), width=Inches(5.2))

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()