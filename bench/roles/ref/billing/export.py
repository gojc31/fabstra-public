import csv
import io

from .invoice import active_invoices

COLUMNS = ["invoice", "customer", "period", "base_cents", "usage_cents", "total_cents",
           "adjustment_cents", "credit_cents", "tax_cents"]


def _sum(invoice, kind):
    return sum(line["cents"] for line in invoice["lines"] if line["kind"] == kind)


def export_csv(store):
    """Every active invoice as CSV, sorted by customer then period."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    for inv in sorted(active_invoices(store), key=lambda i: (i["customer"], i["period"])):
        writer.writerow([inv["id"], inv["customer"], inv["period"], _sum(inv, "base"), _sum(inv, "usage"), inv["total_cents"],
                         _sum(inv, "adjustment"), sum(c["cents"] for c in inv.get("credits", [])), inv.get("tax_cents", 0)])
    return out.getvalue()
