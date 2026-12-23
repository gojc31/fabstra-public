import csv
import io

COLUMNS = ["invoice", "customer", "period", "base_cents", "usage_cents", "total_cents"]


def _sum(invoice, kind):
    return sum(line["cents"] for line in invoice["lines"] if line["kind"] == kind)


def export_csv(store):
    """Every invoice as CSV, sorted by customer then period."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    for inv in sorted(store.rows("invoices"), key=lambda i: (i["customer"], i["period"])):
        writer.writerow([inv["id"], inv["customer"], inv["period"], _sum(inv, "base"), _sum(inv, "usage"), inv["total_cents"]])
    return out.getvalue()
