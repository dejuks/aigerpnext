"""Document event handlers for AIG Tender Bid Document.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Bid Doc Prepare (Before Validate on AIG Tender Bid Document)
def aig_bid_doc_prepare(doc, method=None):
    mr = frappe.get_doc("Material Request", doc.material_request)
    method = mr.get("custom_purchase_method")
    if method not in ("Bulk Tender", "Limited Bulk Tender"):
        frappe.throw("A Bid Document is only for Bulk Tender purchases. This request uses: " + str(method))
    other = frappe.db.exists("AIG Tender Bid Document", {"material_request": doc.material_request, "name": ["!=", doc.name]})
    if other:
        frappe.throw("A Bid Document already exists for this Material Request: " + str(other))
    amt = 0
    est_field = "custom_estimated_total"
    if est_field:
        amt = float(mr.get(est_field) or 0)
    if not amt:
        for r in mr.items:
            amt = amt + float(r.get("qty") or 0) * float(r.get("rate") or 0)
    doc.estimated_amount = amt
    if amt < 10000000:
        doc.approval_level = "Corporate Head"
    else:
        doc.approval_level = "CEO"
    if not doc.prepared_by:
        doc.prepared_by = frappe.session.user
    if doc.workflow_state == "Bid Approved" and not doc.approved_by:
        doc.approved_by = frappe.session.user
    if doc.workflow_state == "Bid Published" and not doc.published_on:
        doc.published_on = frappe.utils.today()

    if doc.workflow_state == "Bid Rejected" and not doc.get("approver_remarks"):
        frappe.throw("Please write the reason in Approver Remarks before rejecting.")
