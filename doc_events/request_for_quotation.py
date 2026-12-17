"""Document event handlers for Request for Quotation.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG RFQ Block Bulk Tender (Before Validate on Request for Quotation)
def aig_rfq_block_bulk_tender(doc, method=None):
    for it in doc.items:
        if it.material_request:
            m = frappe.db.get_value("Material Request", it.material_request, "custom_purchase_method")
            if m == "Bulk Tender" or m == "Limited Bulk Tender":
                frappe.throw("A Request for Quotation is not used for Bulk Tender. Register the bidders on the Material Request instead.")


# Server Script: AIG RFQ Purchaser Only (Before Insert on Request for Quotation)
def aig_rfq_purchaser_only(doc, method=None):
    allowed = frappe.get_all("Role", filters={"name": ["like", "%Purchaser%"], "disabled": 0}, pluck="name")
    mine = []
    for r in frappe.get_doc("User", frappe.session.user).roles:
        mine.append(r.role)
    ok = False
    if frappe.session.user == "Administrator" or "System Manager" in mine:
        ok = True
    for a in allowed:
        if a in mine:
            ok = True

    if not ok:
        frappe.throw("Only the Purchaser can create a Request for Quotation.")


# Server Script: AIG RFQ Three Suppliers (Before Submit on Request for Quotation)
def aig_rfq_three_suppliers(doc, method=None):
    # purchases from 20,000 to 750,000 need at least 3 suppliers
    mr_names = []
    for row in doc.items:
        if row.material_request and row.material_request not in mr_names:
            mr_names.append(row.material_request)

    estimate = 0
    for mr in mr_names:
        estimate += frappe.db.get_value("Material Request", mr, "custom_estimated_total") or 0

    if 20000 <= estimate <= 750000 and len(doc.suppliers) < 3:
        frappe.throw(f"This purchase is {estimate:,.0f}. Add at least 3 suppliers before submitting the Request for Quotation.")
