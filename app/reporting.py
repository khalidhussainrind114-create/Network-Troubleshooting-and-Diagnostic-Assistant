import csv
from pathlib import Path
from datetime import datetime
from app.config import REPORTS_DIR

def export_reports(results, issues, score):
    REPORTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    txt = REPORTS_DIR / f"network_report_{stamp}.txt"
    csvp = REPORTS_DIR / f"network_report_{stamp}.csv"
    with txt.open("w", encoding="utf-8") as f:
        f.write("NETWORK TROUBLESHOOTING AND DIAGNOSTIC ASSISTANT\n")
        f.write(f"Generated: {datetime.now().astimezone()}\nNetwork health score: {score}/100\n\n")
        for r in results:
            f.write(f"{r.test_name} [{r.status}]\n{r.summary}\n{r.details}\n\n")
        f.write("FINDINGS AND RECOMMENDATIONS\n")
        for issue in issues:
            f.write(f"\n[{issue.severity}] {issue.title}\n{issue.explanation}\n")
            for rec in issue.recommendations: f.write(f" - {rec}\n")
    with csvp.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["test_name","status","summary","target","details","duration_ms","timestamp"])
        w.writeheader()
        for r in results: w.writerow(r.to_dict())
    pdf = None
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        pdf = REPORTS_DIR / f"network_report_{stamp}.pdf"
        doc = SimpleDocTemplate(str(pdf), pagesize=A4)
        styles = getSampleStyleSheet()
        story = [Paragraph("Network Diagnostic Report", styles["Title"]),
                 Paragraph(f"Generated: {datetime.now()} | Health score: {score}/100", styles["Normal"]), Spacer(1, 12)]
        for r in results:
            story.extend([Paragraph(f"{r.test_name} — {r.status}", styles["Heading2"]),
                          Paragraph(r.summary.replace("&","&amp;"), styles["BodyText"]),
                          Paragraph(r.details.replace("&","&amp;").replace("\n","<br/>")[:5000], styles["Code"]), Spacer(1,8)])
        for i in issues:
            story.extend([Paragraph(i.title, styles["Heading2"]), Paragraph(i.explanation, styles["BodyText"])])
        doc.build(story)
    except ImportError:
        pdf = None
    return txt, csvp, pdf
