"""Document event handlers for AIG Procurement Request.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Procurement Request (Before Save on AIG Procurement Request)
def aig_procurement_request(doc, method=None):
    total = 0.0
    for row in doc.items:
        price = frappe.utils.flt(row.get("rate") or row.get("unit_price"))
        row.amount = frappe.utils.flt(row.qty) * price
        total += row.amount

    doc.total_amount = total

    if doc.procurement_category != "Restricted Tender":
        if total < 20000:
            doc.procurement_category = "Direct Purchase"
        elif total <= 750000:
            doc.procurement_category = "Proforma"
        else:
            doc.procurement_category = "Bulky / Open Tender"
