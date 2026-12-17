"""Document event handlers for Bulk Tender.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Bulk Tender Award (Before Submit on Bulk Tender)
def aig_bulk_tender_award(doc, method=None):
    # rank qualified bids from lowest to highest and nominate the winner
    qualified = []
    for b in doc.bids:
        b.rank = 0
        b.difference_from_lowest = 0
        b.result = "" if b.technically_qualified else "Not qualified"
        if b.technically_qualified:
            qualified.append(b)

    ordered = []
    remaining = list(qualified)
    while remaining:
        best = remaining[0]
        for b in remaining:
            if (b.bid_amount or 0) < (best.bid_amount or 0):
                best = b
        ordered.append(best)
        remaining.remove(best)

    lowest = ordered[0].bid_amount if ordered else 0
    position = 1
    for b in ordered:
        b.rank = position
        b.difference_from_lowest = (b.bid_amount or 0) - lowest
        b.result = "Winner" if position == 1 else "Not selected"
        position = position + 1

    doc.awarded_supplier = ordered[0].supplier if ordered else None
    doc.awarded_amount = lowest if ordered else 0

    # checks that apply only when submitting
    if doc.docstatus == 1:
        if len(doc.bids) < 3:
            frappe.throw("A bulk tender needs at least 3 bids.")
        if not ordered:
            frappe.throw("No bid is marked Technically Qualified.")
        if not doc.committee_decision:
            frappe.throw("Attach the committee's evaluation decision before submitting.")


# Server Script: Bulk Tender One Per Request (Before Save on Bulk Tender)
def bulk_tender_one_per_request(doc, method=None):
    existing = frappe.db.exists("Bulk Tender", {
        "material_request": doc.material_request,
        "docstatus": ["<", 2],
        "name": ["!=", doc.name],
    })
    if existing:
        frappe.throw("Bulk Tender " + existing + " already exists for this Material Request.")
