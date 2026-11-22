# -*- coding: utf-8 -*-
"""
Whitelisted methods behind the buttons on the AIG forms.

Each one carries the procurement method forward, so a document always knows
which route it came down and the rules in rules.py can be applied again at
the next step.
"""

import frappe
from frappe import _
from frappe.model.mapper import get_mapped_doc
from frappe.utils import flt, nowdate

from aig_procurement.rules import (
    DIRECT,
    DIRECT_METHODS,
    OPEN_TENDER,
    PROFORMA,
    RESTRICTED_TENDER,
    TENDER_METHODS,
    UNLIMITED_DIRECT,
    settings,
)


# ---------------------------------------------------------------------------
# Items: an employee describes what is needed; the item master catches up
# ---------------------------------------------------------------------------


@frappe.whitelist()
def get_or_create_item(item_name, uom=None, item_group=None):
    """
    Find an Item by its name, or create one. Employees describe what they
    need in words; ERPNext needs an item code on every line.
    """
    if not item_name:
        return None

    item_name = item_name.strip()
    existing = frappe.db.get_value("Item", {"item_name": item_name})
    if existing:
        return existing

    group = item_group or settings().default_item_group or "All Item Groups"
    if not frappe.db.exists("Item Group", group):
        group = "All Item Groups"

    item = frappe.get_doc(
        {
            "doctype": "Item",
            "item_name": item_name,
            "description": item_name,
            "item_group": group,
            "stock_uom": uom or "Nos",
            "is_stock_item": 1,
        }
    ).insert(ignore_permissions=True)

    return item.name


# ---------------------------------------------------------------------------
# Material Request -> sourcing document
# ---------------------------------------------------------------------------


@frappe.whitelist()
def make_proforma_analysis(source_name):
    """Open the Proforma Analysis form for an approved request."""
    request = frappe.get_doc("Material Request", source_name)
    _check_submitted(request)

    analysis = frappe.new_doc("AIG Proforma Analysis")
    analysis.material_request = request.name
    analysis.company = request.company
    analysis.estimated_total = request.get("custom_estimated_total")
    analysis.required_by = request.schedule_date
    analysis.minimum_offers = settings().min_proformas

    for row in request.items:
        analysis.append(
            "items",
            {
                "item_code": row.item_code,
                "item_name": row.item_name,
                "description": row.description,
                "qty": row.qty,
                "uom": row.uom,
            },
        )

    return analysis.as_dict()


@frappe.whitelist()
def make_tender(source_name, tender_type=None):
    """Open the Tender form for an approved request."""
    request = frappe.get_doc("Material Request", source_name)
    _check_submitted(request)

    method = request.get("custom_procurement_method")
    tender_type = tender_type or (
        "Restricted" if method == RESTRICTED_TENDER else "Open"
    )

    tender = frappe.new_doc("AIG Tender")
    tender.material_request = request.name
    tender.company = request.company
    tender.tender_type = tender_type
    tender.estimated_total = request.get("custom_estimated_total")
    tender.restriction_reason = request.get("custom_restriction_reason")

    # A restricted tender asks for no bid bond. That is its only difference
    # from an open tender under the AIG manual.
    tender.bid_bond_required = 0 if tender_type == "Restricted" else 1
    tender.bid_bond_percent = (
        0 if tender_type == "Restricted" else settings().bid_bond_percent
    )

    for row in request.items:
        tender.append(
            "items",
            {
                "item_code": row.item_code,
                "item_name": row.item_name,
                "description": row.description,
                "qty": row.qty,
                "uom": row.uom,
            },
        )

    return tender.as_dict()


# ---------------------------------------------------------------------------
# Sourcing document -> Purchase Order
# ---------------------------------------------------------------------------


@frappe.whitelist()
def make_purchase_order_from_analysis(source_name):
    """
    Build the order from the offer the committee selected, not from the
    cheapest one. The SOP lets the committee choose on price, quality and
    the supplier's standing together, as long as the choice is written down.
    """
    analysis = frappe.get_doc("AIG Proforma Analysis", source_name)

    if analysis.workflow_state != "Approved":
        frappe.throw(_("The analysis must be approved before an order can be raised."))

    winner = _selected_offer(analysis)

    order = _new_order(
        company=analysis.company,
        supplier=winner.supplier,
        method=PROFORMA,
        material_request=analysis.material_request,
    )
    order.custom_proforma_analysis = analysis.name
    order.custom_award_narration = analysis.award_narration

    _copy_items(order, analysis.items, winner.supplier, analysis.name)
    return order.as_dict()


@frappe.whitelist()
def make_purchase_order_from_tender(source_name):
    tender = frappe.get_doc("AIG Tender", source_name)

    if tender.workflow_state not in ("Approved", "Registered", "Awarded"):
        frappe.throw(_("The tender must be approved before an order can be raised."))

    winner = _selected_bid(tender)

    method = RESTRICTED_TENDER if tender.tender_type == "Restricted" else OPEN_TENDER

    order = _new_order(
        company=tender.company,
        supplier=winner.supplier,
        method=method,
        material_request=tender.material_request,
    )
    order.custom_tender = tender.name
    order.custom_award_narration = tender.award_narration

    _copy_items(order, tender.items, winner.supplier, tender.name)
    return order.as_dict()


@frappe.whitelist()
def make_direct_purchase_order(source_name):
    """Direct and unlimited direct purchases go straight from request to order."""
    request = frappe.get_doc("Material Request", source_name)
    _check_submitted(request)

    method = request.get("custom_procurement_method")
    if method not in DIRECT_METHODS:
        frappe.throw(_("This request is not a direct purchase."))

    order = _new_order(
        company=request.company,
        supplier=None,
        method=method,
        material_request=request.name,
    )
    order.custom_direct_reason = request.get("custom_direct_reason")
    order.custom_justification = request.get("custom_justification")

    for row in request.items:
        order.append(
            "items",
            {
                "item_code": row.item_code,
                "item_name": row.item_name,
                "description": row.description,
                "qty": row.qty,
                "uom": row.uom,
                "conversion_factor": row.conversion_factor or 1,
                "rate": flt(row.get("custom_estimated_unit_price")) or flt(row.rate),
                "schedule_date": row.schedule_date,
                "warehouse": row.warehouse,
                "material_request": request.name,
                "material_request_item": row.name,
            },
        )

    return order.as_dict()


# ---------------------------------------------------------------------------
# Purchase Order -> Model 42 handover
# ---------------------------------------------------------------------------


@frappe.whitelist()
def make_model_42(purchase_order):
    """
    The handover that moves the document set from the procurement team to
    the Accountant, so the payment can be prepared.
    """
    order = frappe.get_doc("Purchase Order", purchase_order)

    if order.docstatus != 1:
        frappe.throw(_("The order must be submitted first."))

    receipts = frappe.get_all(
        "Purchase Receipt Item",
        filters={"purchase_order": order.name, "docstatus": 1},
        pluck="parent",
        distinct=True,
    )
    if not receipts:
        frappe.throw(_("No submitted goods receipt (Model 19) for this order yet."))

    handover = frappe.new_doc("AIG Model 42 Handover")
    handover.purchase_order = order.name
    handover.supplier = order.supplier
    handover.company = order.company
    handover.procurement_method = order.get("custom_procurement_method")
    handover.order_amount = order.base_grand_total
    handover.handover_date = nowdate()

    for receipt in receipts:
        model_19 = frappe.db.get_value("Purchase Receipt", receipt, "custom_model_19_no")
        handover.append(
            "receipts",
            {"purchase_receipt": receipt, "model_19_no": model_19},
        )

    return handover.as_dict()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _check_submitted(doc):
    if doc.docstatus != 1:
        frappe.throw(
            _("{0} {1} is still a draft. Approve and submit it first.").format(
                doc.doctype, doc.name
            )
        )


def _selected_offer(analysis):
    chosen = [row for row in analysis.offers if row.selected]

    if len(chosen) != 1:
        frappe.throw(_("Mark exactly one offer as selected before raising the order."))

    winner = chosen[0]
    if not winner.technically_qualified:
        frappe.throw(_("The selected supplier did not pass the technical check."))
    if not analysis.award_narration:
        frappe.throw(_("Write the award narration explaining why this offer was chosen."))

    return winner


def _selected_bid(tender):
    chosen = [row for row in tender.bids if row.selected]

    if len(chosen) != 1:
        frappe.throw(_("Mark exactly one bid as selected before raising the order."))

    winner = chosen[0]
    if not winner.technically_qualified:
        frappe.throw(_("The selected bidder did not pass the technical evaluation."))
    if not tender.award_narration:
        frappe.throw(_("Write the award narration explaining why this bid was chosen."))

    return winner


def _new_order(company, supplier, method, material_request=None):
    order = frappe.new_doc("Purchase Order")
    order.company = company
    order.supplier = supplier
    order.transaction_date = nowdate()
    order.custom_procurement_method = method
    order.custom_material_request = material_request
    return order


def _copy_items(order, rows, supplier, source):
    """Take quantities from the sourcing document and rates from the winner."""
    for row in rows:
        rate = _offer_rate(source, row.item_code, supplier)
        order.append(
            "items",
            {
                "item_code": row.item_code,
                "item_name": row.item_name,
                "description": row.description,
                "qty": row.qty,
                "uom": row.uom,
                "conversion_factor": 1,
                "rate": rate,
                "schedule_date": nowdate(),
            },
        )


def _offer_rate(parent, item_code, supplier):
    """A per-item price from the winning offer, where one was recorded."""
    rate = frappe.db.get_value(
        "AIG Offer Item Rate",
        {"parent": parent, "item_code": item_code, "supplier": supplier},
        "rate",
    )
    return flt(rate)
