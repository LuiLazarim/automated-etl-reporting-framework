"""Executive Excel workbook and HTML report generators."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Mapping

import pandas as pd


def export_excel_workbook(sheets: Mapping[str, pd.DataFrame], output_path: str | Path) -> Path:
    """Write multiple DataFrames to a clean, auto-fitted Excel workbook."""
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(dest, engine="xlsxwriter") as writer:
        workbook = writer.book
        header_fmt = workbook.add_format(
            {"bold": True, "bg_color": "#1F4E78", "font_color": "#FFFFFF", "border": 1}
        )
        for sheet_name, df in sheets.items():
            safe_name = sheet_name[:31]
            df.to_excel(writer, sheet_name=safe_name, index=False)
            ws = writer.sheets[safe_name]
            ws.freeze_panes(1, 0)
            for col_idx, col_name in enumerate(df.columns):
                ws.write(0, col_idx, col_name, header_fmt)
                max_len = max([len(str(col_name))] + [len(str(v)) for v in df[col_name].head(100)])
                ws.set_column(col_idx, col_idx, min(max_len + 4, 42))

    return dest


def render_html_report(
    *,
    title: str,
    subtitle: str,
    kpis: Mapping[str, str],
    tables: Mapping[str, pd.DataFrame],
    output_path: str | Path,
) -> Path:
    """Render an email-ready executive HTML report with KPI cards and summary tables."""
    kpi_html = "".join(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """
        for label, value in kpis.items()
    )

    tables_html = "".join(
        f"""
        <h2>{section}</h2>
        {df.to_html(index=False, border=0, classes="data-table")}
        """
        for section, df in tables.items()
    )

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
    body {{ font-family: 'Segoe UI', Calibri, sans-serif; color: #222; max-width: 960px; margin: 24px auto; padding: 0 16px; }}
    h1 {{ color: #1F4E78; margin-bottom: 4px; }}
    h2 {{ color: #1F4E78; border-bottom: 2px solid #1F4E78; padding-bottom: 4px; margin-top: 28px; font-size: 16px; }}
    .subtitle {{ color: #555; margin-top: 0; }}
    .kpi-grid {{ display: flex; flex-wrap: wrap; gap: 12px; margin: 20px 0; }}
    .kpi-card {{ background: #f4f7fa; border-left: 4px solid #1F4E78; padding: 12px 16px; min-width: 170px; border-radius: 4px; }}
    .kpi-label {{ font-size: 12px; color: #555; text-transform: uppercase; }}
    .kpi-value {{ font-size: 20px; font-weight: bold; color: #1F4E78; margin-top: 4px; }}
    table.data-table {{ border-collapse: collapse; width: 100%; font-size: 13px; margin-top: 8px; }}
    table.data-table th {{ background: #1F4E78; color: #fff; text-align: left; padding: 8px 10px; }}
    table.data-table td {{ border-bottom: 1px solid #e0e6ed; padding: 7px 10px; }}
    table.data-table tr:nth-child(even) {{ background: #f9fbfd; }}
    footer {{ margin-top: 32px; font-size: 11px; color: #777; border-top: 1px solid #eee; padding-top: 10px; }}
</style>
</head>
<body>
    <h1>{title}</h1>
    <p class="subtitle">{subtitle}</p>
    <div class="kpi-grid">{kpi_html}</div>
    {tables_html}
    <footer>Automated ETL Reporting Framework | Generated at {generated_at}</footer>
</body>
</html>
"""
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    return dest
