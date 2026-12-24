"""Build report/REPORT.md and the PDFs from the processed data. Usage: python src/report.py"""
from pathlib import Path
import markdown
import pandas as pd
from weasyprint import HTML

ROOT = Path(__file__).resolve().parents[1]
D, R = ROOT / "data" / "processed", ROOT / "report"


def table(df):
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in df.astype(object).values)


o = pd.read_parquet(D / "orders.parquet")
s = pd.read_parquet(D / "store_nights.parquet")
p = o[o.since_launch].copy()
p["margin"] = p.net_revenue - p.rider_cost - p.packaging_cost
night_cost = s.groupby("city").store_cost.sum() / p[p.is_night].groupby("city").size()
p.loc[p.is_night, "margin"] -= p[p.is_night].city.map(night_cost)

build = p.groupby("is_night")[["gmv", "discount", "delivery_fee", "net_revenue", "rider_cost", "packaging_cost", "margin"]].mean()
build["store_cost"] = [0, s.store_cost.sum() / p.is_night.sum()]
build = build[["gmv", "discount", "delivery_fee", "net_revenue", "rider_cost", "packaging_cost", "store_cost", "margin"]]
build = build.T.rename(columns={False: "day", True: "night"}).round(2).rename_axis("Rs per order").reset_index()
grid = p.pivot_table(index="hour_band", columns="city", values="margin", aggfunc="mean", margins=True).round(1).reset_index()

log = pd.read_csv(D / "issue_log.csv")
exp = pd.read_csv(D / "experiment_results.csv")
exp = exp[["metric", "free_delivery", "control", "difference", "ci_low", "ci_high", "p_value"]].round(4)
exp["p_value"] = exp.p_value.map(lambda v: "<0.001" if v < 0.001 else round(v, 3))
weekly = pd.read_csv(D / "experiment_weekly.csv")[["launch_week", "lift_pct", "lift_low", "lift_high"]].round(1)
answers = (R / "ANSWERS.md").read_text().replace("# Answer table\n", "").replace("\n## ", "\n### ")

memo = (R / "CFO_MEMO.md").read_text()
memo = memo.replace("\n## ", "\n### ").replace("# Memo to the CFO: Zippto night delivery", "## M6. CFO memo: Zippto night delivery")

report = f"""# Zippto Night Owl: analysis report

{memo}

<div style="page-break-after: always"></div>

## M1. Data quality
{table(log)}

Raw rows: 340,249. Delivered orders after cleaning: 316,981.

Choices made:

- Duplicates share an order_id and differ only in city spelling or in which system logged them (the instant is identical). Deduplication runs before test-order removal, so 3,702 includes duplicated test rows.
- UTC rows are converted to IST before the night flag, the launch cutoff and the rider cost hour.
- A refund is counted against the hour and date of the original order, not the refund row (stamped 6 hours later).

## M2. Unit economics since launch
Net revenue = 22% of (GMV - discount) + delivery fee.

{table(build)}

Margin per order by hour band and city (night includes store cost):

{table(grid)}

**Night orders are not margin-positive.** Following the cost sheet, refunds do not reduce net revenue. If they did (22% of refunded GMV), night would be -24.36 and day 94.88.

Night on-time is higher partly because the night promise is 15 minutes against 10 by day. Average delivery took 12.5 minutes at night and 9.1 by day, so nights are slower.

## M4. Experiment: free night delivery
42,000 customers assigned on 28 September: 21,098 free delivery, 20,902 control. Unit of analysis is the assigned customer, including those who never ordered.

**Randomisation.** Split is consistent with 50/50 (chi-square p = 0.34). City mix does not differ (p = 0.49). Orders and margin before launch do not differ. Days since signup differ by 3 days (253.6 against 256.6, p = 0.009), a very small gap.

{table(exp)}

Per-order metrics use customer-clustered errors. Margin here is before the fixed night store cost, which is not assigned by user.

**Reading.** Free delivery raised night orders per user by 14.9% (roughly 10% to 19%). It did not significantly change conversion, AOV or day orders. It lowered margin per user.

**Novelty effect: yes.**

{table(weekly)}

The lift falls by about 4 points a week (p = 0.002) and is zero in week 8.

**Could this be wrong?** The 8-week average overstates the lasting effect. Eight weeks cannot show whether the zero lift holds. Customers in both groups share riders and stores, which could affect each other. Several metrics were tested, so borderline p-values (total margin, p = 0.02) deserve less weight than the night margin result.

## M5. Dashboard
Live dashboard: <https://zippto-night-owl-6z6oummrftpgdzrftexy6f.streamlit.app> (code in `app.py`).

## M7. AI judgment
{(R / 'AI_JUDGMENT.md').read_text().replace('# AI judgment', '')}

## Bonus
**Do night users order more by day?** No. Difference-in-differences on day orders per user (8 weeks before and after) is -0.05 (95% CI -0.11 to 0.01). Night users chose themselves, so this is not causal proof.

**4-week night forecast.** About 3,570 night orders a week across cities, assuming the current fee split. Method: last-4-week city level times a weekday factor. Daily error on a 14-day holdout: 3.2%. It does not model trend or festivals.

## M3. The 12 questions
{answers}
"""
(R / "REPORT.md").write_text(report)

CSS = """<style>@page{size:A4;margin:16mm}body{font-family:'DejaVu Sans',sans-serif;font-size:%spt;line-height:1.35}
h1{font-size:15pt}h2{font-size:12pt;margin:10px 0 4px}h3{font-size:10.5pt}p,ul,ol{margin:4px 0}
table{border-collapse:collapse;width:100%%;margin:6px 0}td,th{border:1px solid #bbb;padding:2px 5px;text-align:left;font-size:85%%}
pre{background:#f4f4f4;padding:6px;white-space:pre-wrap;font-size:80%%}</style>"""
for name, size in [("REPORT", 10), ("CFO_MEMO", 10.5)]:
    body = markdown.markdown((R / f"{name}.md").read_text(), extensions=["tables", "fenced_code", "sane_lists"])
    doc = HTML(string=CSS % size + body).render()
    doc.write_pdf(R / f"{name}.pdf")
    print(name, "pages:", len(doc.pages))
