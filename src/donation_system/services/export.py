"""CSV and PDF export services."""

import base64
import csv
import io
import os
import tempfile
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def donations_to_csv(donations):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["Date", "Donor", "Amount", "Currency", "Payment Method", "Notes", "Entered By"]
    )
    for d in donations:
        creator = d.creator.full_name if d.creator else ""
        writer.writerow(
            [
                d.donation_date.isoformat(),
                d.donor_name,
                str(d.amount),
                d.currency,
                d.payment_method,
                d.notes or "",
                creator,
            ]
        )
    return output.getvalue()


def report_to_pdf(report_data, report_type):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(report_data["title"], styles["Title"]))
    elements.append(Spacer(1, 0.5 * cm))

    stats = report_data["stats"]
    summary = [
        ["Metric", "Value"],
        ["Number of Donations", str(stats["count"])],
        ["Total Amount", f"{stats['total']:.2f}"],
        ["Average Amount", f"{stats['average']:.2f}"],
        ["Largest Donation", f"{stats['largest']:.2f}"],
    ]

    if report_type in ("weekly", "monthly"):
        summary.append(["Previous Period Total", f"{report_data['prev_total']:.2f}"])
        summary.append(["Growth %", f"{report_data['growth_pct']:.1f}%"])

    table = Table(summary, colWidths=[8 * cm, 6 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 0.5 * cm))

    chart_path = _build_chart(
        report_data.get("chart_data", {}),
        report_data["title"],
        report_data.get("chart_xlabel"),
    )
    if chart_path:
        elements.append(Image(chart_path, width=16 * cm, height=8 * cm))
        elements.append(Spacer(1, 0.5 * cm))

    if report_data.get("top_donors"):
        elements.append(Paragraph("Top Donors", styles["Heading2"]))
        donor_rows = [["Donor", "Total"]] + [
            [d["donor_name"], f"{d['total']:.2f}"] for d in report_data["top_donors"]
        ]
        donor_table = Table(donor_rows, colWidths=[10 * cm, 4 * cm])
        donor_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ]
            )
        )
        elements.append(donor_table)

    doc.build(elements)
    buffer.seek(0)

    if chart_path and os.path.exists(chart_path):
        os.remove(chart_path)

    return buffer.read()


def build_chart_png(chart_data, title, xlabel=None):
    if not chart_data:
        return None

    fig, ax = plt.subplots(figsize=(10, 4))
    labels = list(chart_data.keys())
    values = list(chart_data.values())
    ax.bar(range(len(labels)), values, color="#2563eb", width=0.8)
    ax.set_xticks(range(len(labels)))
    rotation = 90 if len(labels) > 12 else 45
    fontsize = 7 if len(labels) > 12 else 8
    ax.set_xticklabels(labels, rotation=rotation, ha="right", fontsize=fontsize)
    ax.set_ylabel("Amount (EGP)")
    if xlabel:
        ax.set_xlabel(xlabel)
    ax.set_title(title)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=100)
    plt.close(fig)
    return buffer.getvalue()


def chart_to_data_uri(chart_data, title, xlabel=None):
    png = build_chart_png(chart_data, title, xlabel)
    if not png:
        return None
    encoded = base64.b64encode(png).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _build_chart(chart_data, title, xlabel=None):
    png = build_chart_png(chart_data, title, xlabel)
    if not png:
        return None

    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    with open(path, "wb") as f:
        f.write(png)
    return path


def save_report_pdf(report_data, report_type, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{report_type}_report_{timestamp}.pdf"
    path = os.path.join(output_dir, filename)
    with open(path, "wb") as f:
        f.write(report_to_pdf(report_data, report_type))
    return path
