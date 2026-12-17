"""Document event handlers for AIG Quotation Evaluation.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Quotation Evaluation Check (Before Save on AIG Quotation Evaluation)
def aig_quotation_evaluation_check(doc, method=None):
    if len(doc.get("quotations") or []) < 3:
        frappe.throw("At least 3 supplier quotations are required")

    votes = doc.get("committee_votes") or []
    if len(votes) != 3:
        frappe.throw("Exactly 3 committee members must be listed")

    seen = {}
    for v in votes:
        if v.member in seen:
            frappe.throw("Each committee member can appear only once")
        seen[v.member] = 1
