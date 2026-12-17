"""Document event handlers for AIG Tender Bidder.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Bidder Needs Published Bid (Before Validate on AIG Tender Bidder)
def aig_bidder_needs_published_bid(doc, method=None):
    mr = doc.get("material_request")
    if mr and not frappe.db.exists("AIG Tender Bidder", doc.name):
        m = frappe.db.get_value("Material Request", mr, "custom_purchase_method")
        if m in ("Bulk Tender", "Limited Bulk Tender"):
            st = frappe.db.get_value("AIG Tender Bid Document", {"material_request": mr}, "workflow_state")
            if st != "Bid Published":
                frappe.throw("Bidders can only be registered after the Bid Document is approved and published. Prepare and publish the Bid Document from this Material Request first.")


# Server Script: AIG Tender Bidder Check (Before Validate on AIG Tender Bidder)
def aig_tender_bidder_check(doc, method=None):
    method = frappe.db.get_value("Material Request", doc.material_request, "custom_purchase_method")
    if method != "Bulk Tender" and method != "Limited Bulk Tender":
        frappe.throw("Bidders can only be registered for a Bulk Tender or Limited Bulk Tender request.")
