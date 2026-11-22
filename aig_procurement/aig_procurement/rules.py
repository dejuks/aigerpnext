# -*- coding: utf-8 -*-
"""
AIG procurement logic.

Every rule in this file comes from the AIG Standard Operating Procedure
"Qajeelfama Hojii fi Adeemsa Bittaa", which is based on the Oromia
Construction Corporation (OCC) manual, 2026 edition.

No amount is written into this file. Every limit, rate and count is read
from the AIG Procurement Settings single record, so a change of policy is
a change of setting, not a change of code.
"""

import frappe
from frappe import _
from frappe.utils import add_months, flt, getdate, nowdate

# ---------------------------------------------------------------------------
# Method names. These strings are the options of custom_procurement_method
# and are used in workflow conditions, so they must not be renamed lightly.
# ---------------------------------------------------------------------------

DIRECT = "Direct Purchase"                      # Bittaa Kallattii
PROFORMA = "Proforma"                           # Bittaa Prifoormaa
OPEN_TENDER = "Open Tender"                     # Caalbaasii Ifaa
RESTRICTED_TENDER = "Restricted Tender"         # Caalbaasii Murtaa'aa
UNLIMITED_DIRECT = "Unlimited Direct Purchase"  # AIG exception, not in the OCC manual

METHODS = [DIRECT, PROFORMA, OPEN_TENDER, RESTRICTED_TENDER, UNLIMITED_DIRECT]

TENDER_METHODS = (OPEN_TENDER, RESTRICTED_TENDER)
DIRECT_METHODS = (DIRECT, UNLIMITED_DIRECT)

# Grounds on which competition may be skipped. Free text is not accepted.
DIRECT_REASONS = [
    "Sole Source",
    "Proprietary Item or Licence",
    "Emergency",
    "Repeat Order",
    "Failed Tender",
]


def settings():
    """The single settings record holding every threshold."""
    return frappe.get_cached_doc("AIG Procurement Settings")


# ---------------------------------------------------------------------------
# Core rule: the amount decides the method
#
#   below direct_purchase_limit ............ Direct Purchase
#   direct_purchase_limit .. proforma_limit  Proforma  (3 offers minimum)
#   above proforma_limit ................... Open Tender
#
# Restricted Tender sits outside the bands: the SOP allows it "as required"
# and its only difference from an open tender is that no bid bond is asked
# for. Unlimited Direct Purchase also sits outside the bands and is only
# available when AIG has switched it on in the settings.
# ---------------------------------------------------------------------------


def method_for_amount(amount):
    """The method the SOP prescribes for this amount."""
    s = settings()
    amount = flt(amount)

    if amount < flt(s.direct_purchase_limit):
        return DIRECT
    if amount <= flt(s.proforma_limit):
        return PROFORMA
    return OPEN_TENDER


def check_method_against_amount(method, amount, doc=None):
    """Raise if the chosen method does not fit the amount."""
    s = settings()
    amount = flt(amount)
    direct_limit = flt(s.direct_purchase_limit)
    proforma_limit = flt(s.proforma_limit)

    if method == DIRECT and amount >= direct_limit:
        frappe.throw(
            _("Direct Purchase is only allowed below {0}. This is {1}. Use Proforma.").format(
                fmt(direct_limit), fmt(amount)
            )
        )

    if method == PROFORMA and not (direct_limit <= amount <= proforma_limit):
        frappe.throw(
            _("Proforma applies from {0} to {1}. This is {2}.").format(
                fmt(direct_limit), fmt(proforma_limit), fmt(amount)
            )
        )

    if method == OPEN_TENDER and amount <= proforma_limit:
        frappe.throw(
            _("Open Tender applies above {0}. This is {1}. Use Proforma.").format(
                fmt(proforma_limit), fmt(amount)
            )
        )

    if method == RESTRICTED_TENDER and not s.allow_restricted_tender:
        frappe.throw(_("Restricted Tender is switched off in AIG Procurement Settings."))

    if method == UNLIMITED_DIRECT and not s.allow_unlimited_direct:
        frappe.throw(
            _(
                "Unlimited Direct Purchase is switched off. It is not part of the OCC manual; "
                "switch it on in AIG Procurement Settings only if the AIG board has approved it."
            )
        )


def fmt(amount):
    return frappe.format_value(flt(amount), {"fieldtype": "Currency"})


# ---------------------------------------------------------------------------
# Material Request
# ---------------------------------------------------------------------------


def material_request_validate(doc, method=None):
    """Price the request, propose a method, and hold the exception rules."""
    if doc.material_request_type != "Purchase":
        return

    total = 0.0
    for row in doc.items:
        price = flt(row.get("custom_estimated_unit_price")) or flt(row.get("rate"))
        total += flt(row.qty) * price
        if not row.get("conversion_factor"):
            row.conversion_factor = 1

    doc.custom_estimated_total = total

    # Propose the method, but never overwrite a deliberate choice.
    if not doc.get("custom_procurement_method"):
        doc.custom_procurement_method = method_for_amount(total)

    method_chosen = doc.custom_procurement_method

    # The two exceptional methods are opened by Procurement on the request,
    # never chosen by the purchaser on the order.
    if method_chosen == UNLIMITED_DIRECT:
        if not settings().allow_unlimited_direct:
            frappe.throw(
                _("Unlimited Direct Purchase is switched off in AIG Procurement Settings.")
            )
        if doc.get("custom_direct_reason") not in DIRECT_REASONS:
            frappe.throw(
                _("Select the ground for direct purchase: {0}.").format(", ".join(DIRECT_REASONS))
            )
        if not doc.get("custom_justification"):
            frappe.throw(_("Write the justification for this exceptional purchase."))

    elif method_chosen == RESTRICTED_TENDER:
        if not doc.get("custom_restriction_reason"):
            frappe.throw(
                _("A Restricted Tender needs a written reason for limiting the invitation.")
            )

    else:
        check_method_against_amount(method_chosen, total, doc)

    check_split_purchase(doc)


def check_split_purchase(doc):
    """
    Splitting one need into several requests to stay under the direct limit
    is never allowed. Compare this request against the same requester's other
    requests for the same items in the look-back window.
    """
    s = settings()
    if not s.split_purchase_check_days:
        return
    if doc.custom_procurement_method not in DIRECT_METHODS:
        return

    item_codes = [row.item_code for row in doc.items if row.item_code]
    if not item_codes:
        return

    since = frappe.utils.add_days(nowdate(), -int(s.split_purchase_check_days))

    rows = frappe.get_all(
        "Material Request Item",
        filters={
            "item_code": ["in", item_codes],
            "docstatus": 1,
            "creation": [">", since],
            "parent": ["!=", doc.name or ""],
        },
        fields=["parent", "qty", "rate"],
    )
    if not rows:
        return

    parents = list({r.parent for r in rows})
    owners = frappe.get_all(
        "Material Request",
        filters={"name": ["in", parents], "owner": doc.owner},
        fields=["name", "custom_estimated_total"],
    )
    if not owners:
        return

    previous = sum(flt(o.custom_estimated_total) for o in owners)
    combined = previous + flt(doc.custom_estimated_total)

    if combined >= flt(s.direct_purchase_limit):
        message = _(
            "The same requester has asked for these items {0} times in the last {1} days, "
            "{2} in total. Together this passes the direct purchase limit, so the purchase "
            "must follow Proforma rules."
        ).format(len(owners), s.split_purchase_check_days, fmt(combined))

        if s.block_split_purchase:
            frappe.throw(message)
        else:
            frappe.msgprint(message, title=_("Possible split purchase"), indicator="orange")


# ---------------------------------------------------------------------------
# Purchase Order
# ---------------------------------------------------------------------------


def purchase_order_validate(doc, method=None):
    if not doc.get("custom_procurement_method"):
        frappe.throw(_("Select the procurement method."))

    if doc.custom_procurement_method not in (RESTRICTED_TENDER, UNLIMITED_DIRECT):
        check_method_against_amount(doc.custom_procurement_method, doc.base_grand_total, doc)

    check_supplier_compliance(doc.supplier)


def purchase_order_before_submit(doc, method=None):
    """
    No order is committed until the paperwork its method requires exists and
    has been approved. This is the gate the SOP puts before the Enterprise
    writes the payment order.
    """
    s = settings()
    chosen = doc.custom_procurement_method

    if chosen == PROFORMA:
        analysis = doc.get("custom_proforma_analysis")
        if not analysis:
            frappe.throw(_("Link the approved Proforma Analysis before submitting."))

        state, offers = frappe.db.get_value(
            "AIG Proforma Analysis", analysis, ["workflow_state", "name"]
        ) or (None, None)

        if state != "Approved":
            frappe.throw(
                _("Proforma Analysis {0} is not approved yet (state: {1}).").format(analysis, state)
            )

        count = frappe.db.count("AIG Proforma Offer", {"parent": analysis})
        if count < int(s.min_proformas):
            frappe.throw(
                _("A Proforma purchase needs at least {0} supplier offers; this analysis has {1}.").format(
                    s.min_proformas, count
                )
            )

    elif chosen in TENDER_METHODS:
        tender = doc.get("custom_tender")
        if not tender:
            frappe.throw(_("Link the approved Tender before submitting."))

        state = frappe.db.get_value("AIG Tender", tender, "workflow_state")
        if state not in ("Approved", "Registered", "Awarded"):
            frappe.throw(_("Tender {0} is not approved yet (state: {1}).").format(tender, state))

    elif chosen == UNLIMITED_DIRECT:
        if not s.allow_unlimited_direct:
            frappe.throw(_("Unlimited Direct Purchase is switched off."))
        if doc.get("custom_direct_reason") not in DIRECT_REASONS:
            frappe.throw(_("Select the ground for direct purchase."))
        if not doc.get("custom_justification"):
            frappe.throw(_("Write the justification for this exceptional purchase."))

    check_supplier_compliance(doc.supplier, on_submit=True)


def check_supplier_compliance(supplier, on_submit=False):
    """A supplier whose trade licence or tax clearance has expired cannot be awarded."""
    if not supplier:
        return
    if not settings().check_supplier_licence:
        return

    values = frappe.db.get_value(
        "Supplier",
        supplier,
        ["custom_trade_licence_expiry", "custom_tax_clearance_expiry"],
        as_dict=True,
    )
    if not values:
        return

    today = getdate(nowdate())
    problems = []

    if values.custom_trade_licence_expiry and getdate(values.custom_trade_licence_expiry) < today:
        problems.append(_("trade licence expired on {0}").format(values.custom_trade_licence_expiry))

    if values.custom_tax_clearance_expiry and getdate(values.custom_tax_clearance_expiry) < today:
        problems.append(_("tax clearance expired on {0}").format(values.custom_tax_clearance_expiry))

    if not problems:
        return

    message = _("Supplier {0}: {1}.").format(supplier, ", ".join(problems))
    if on_submit:
        frappe.throw(message)
    else:
        frappe.msgprint(message, title=_("Supplier documents"), indicator="orange")


# ---------------------------------------------------------------------------
# Purchase Receipt: Model 19
# ---------------------------------------------------------------------------


def purchase_receipt_on_submit(doc, method=None):
    """The receipt is the Model 19 (goods receiving note). Give it its number."""
    if doc.get("custom_model_19_no"):
        return

    from frappe.model.naming import make_autoname

    number = make_autoname("MOD19-.YYYY.-.####")
    doc.db_set("custom_model_19_no", number, update_modified=False)


# ---------------------------------------------------------------------------
# Purchase Invoice: the three-way match
#
#   Purchase Order + Model 19 (receipt) + Supplier Invoice must agree
#   before Finance releases any payment.
# ---------------------------------------------------------------------------


def purchase_invoice_before_submit(doc, method=None):
    s = settings()
    if not s.require_three_way_match:
        return
    if doc.get("is_return"):
        return

    tolerance = flt(s.rate_tolerance_percent)

    for row in doc.items:
        if not row.purchase_order:
            frappe.throw(
                _("Row {0}: no Purchase Order. Every invoice line must come from an order.").format(
                    row.idx
                )
            )

        if not row.purchase_receipt:
            frappe.throw(
                _("Row {0}: no goods receipt. Model 19 must exist before the invoice is booked.").format(
                    row.idx
                )
            )

        po_rate = flt(frappe.db.get_value("Purchase Order Item", row.po_detail, "rate"))
        if po_rate and tolerance >= 0:
            difference = abs(flt(row.rate) - po_rate)
            allowed = po_rate * tolerance / 100.0
            if difference > allowed:
                frappe.throw(
                    _("Row {0}: invoiced rate {1} does not match the ordered rate {2}.").format(
                        row.idx, fmt(row.rate), fmt(po_rate)
                    )
                )

        received = flt(frappe.db.get_value("Purchase Receipt Item", row.pr_detail, "qty"))
        if received and flt(row.qty) > received:
            frappe.throw(
                _("Row {0}: invoiced quantity {1} is more than the quantity received {2}.").format(
                    row.idx, row.qty, received
                )
            )

    if s.require_model_42:
        check_model_42(doc)


def check_model_42(doc):
    """
    The SOP moves the document set from the procurement team to the
    Accountant on a Model 42 handover. No handover, no booking.
    """
    orders = {row.purchase_order for row in doc.items if row.purchase_order}
    for order in orders:
        exists = frappe.db.exists(
            "AIG Model 42 Handover", {"purchase_order": order, "docstatus": 1}
        )
        if not exists:
            frappe.throw(
                _("No submitted Model 42 handover for Purchase Order {0}.").format(order)
            )


# ---------------------------------------------------------------------------
# Committees
#
# A committee decision belongs to the member who made it. One person filling
# in three rows is the failure these two functions exist to prevent.
# ---------------------------------------------------------------------------


def enforce_own_decisions(doc, table):
    """Only the named member may change their own decision row."""
    for row in doc.get(table) or []:
        previous = (
            frappe.db.get_value(row.doctype, row.name, "decision") if row.name else None
        )
        if row.decision == previous:
            continue

        if row.member != frappe.session.user and "System Manager" not in frappe.get_roles():
            frappe.throw(
                _("Only {0} can record that decision.").format(row.member or _("the member"))
            )

        row.decided_on = frappe.utils.now()


def count_approvals(doc, table):
    return len([r for r in (doc.get(table) or []) if r.member and r.decision == "Approved"])


def rank_by_amount(rows, field):
    """Cheapest first. The rank is information; it does not pick the winner."""
    ordered = sorted(
        [r for r in rows if flt(r.get(field))], key=lambda r: flt(r.get(field))
    )
    for position, row in enumerate(ordered, start=1):
        row.rank = position


def check_one_selection(rows, label):
    chosen = [r for r in rows if r.get("selected")]
    if len(chosen) > 1:
        frappe.throw(_("Only one {0} may be selected.").format(label))
    return chosen[0] if chosen else None


# ---------------------------------------------------------------------------
# AIG Proforma Analysis
# ---------------------------------------------------------------------------


def proforma_analysis_validate(doc, method=None):
    s = settings()

    rank_by_amount(doc.offers, "amount")
    enforce_own_decisions(doc, "evaluation_committee")
    enforce_own_decisions(doc, "purchase_committee")

    winner = check_one_selection(doc.offers, _("offer"))

    suppliers = [r.supplier for r in doc.offers if r.supplier]
    if len(suppliers) != len(set(suppliers)):
        frappe.throw(_("The same supplier appears twice in the offers."))

    # Leaving the evaluation stage: enough offers, a choice, and a reason.
    if doc.workflow_state in ("Pending Purchase Committee", "Pending CEO Approval", "Approved"):
        if len(doc.offers) < int(s.min_proformas):
            frappe.throw(
                _("At least {0} supplier offers are required; this analysis has {1}.").format(
                    s.min_proformas, len(doc.offers)
                )
            )
        if not winner:
            frappe.throw(_("Select the winning offer."))
        if not winner.technically_qualified:
            frappe.throw(_("The selected supplier did not pass the technical check."))
        if not doc.award_narration:
            frappe.throw(_("Write the award narration explaining the choice."))

    # Leaving the purchase committee: three signatures, per the manual.
    if doc.workflow_state in ("Pending CEO Approval", "Approved"):
        needed = int(s.purchase_committee_size or 3)
        signed = count_approvals(doc, "purchase_committee")
        if signed < needed:
            frappe.throw(
                _("The purchase committee needs {0} approvals; {1} recorded so far.").format(
                    needed, signed
                )
            )


# ---------------------------------------------------------------------------
# AIG Tender
# ---------------------------------------------------------------------------


def tender_validate(doc, method=None):
    s = settings()

    # A restricted tender is an open tender without a bid bond. Nothing else.
    if doc.tender_type == "Restricted":
        doc.bid_bond_required = 0
        doc.bid_bond_percent = 0
        if not doc.restriction_reason:
            frappe.throw(_("A Restricted Tender needs a written reason for the restriction."))
    elif doc.bid_bond_required and not flt(doc.bid_bond_percent):
        doc.bid_bond_percent = flt(s.bid_bond_percent)

    # No bid may be recorded before the tender closes.
    if doc.bids and doc.closing_date:
        if frappe.utils.now_datetime() < frappe.utils.get_datetime(doc.closing_date):
            frappe.throw(
                _("Bids cannot be recorded before the closing date, {0}.").format(doc.closing_date)
            )

    rank_by_amount(doc.bids, "bid_amount")
    enforce_own_decisions(doc, "bid_committee")

    suppliers = [r.supplier for r in doc.bids if r.supplier]
    if len(suppliers) != len(set(suppliers)):
        frappe.throw(_("The same bidder appears twice."))

    if doc.bid_bond_required:
        for row in doc.bids:
            if not row.bid_bond_received:
                frappe.msgprint(
                    _("Bidder {0} has no bid bond recorded.").format(row.supplier),
                    indicator="orange",
                )

    winner = check_one_selection(doc.bids, _("bid"))

    if doc.workflow_state in ("Pending CEO Approval", "Approved", "Registered"):
        if not winner:
            frappe.throw(_("Select the winning bid."))
        if not winner.technically_qualified:
            frappe.throw(_("The selected bidder did not pass the technical evaluation."))
        if not doc.award_narration:
            frappe.throw(_("Write the award narration explaining the choice."))


# ---------------------------------------------------------------------------
# Scheduled checks
# ---------------------------------------------------------------------------


def daily_checks():
    """Warn Procurement about documents that are about to make a purchase invalid."""
    s = settings()
    if not s.check_supplier_licence:
        return

    horizon = frappe.utils.add_days(nowdate(), int(s.licence_warning_days or 30))

    expiring = frappe.get_all(
        "Supplier",
        filters={"custom_trade_licence_expiry": ["between", [nowdate(), horizon]]},
        fields=["name", "custom_trade_licence_expiry"],
    )
    if not expiring:
        return

    lines = [
        "{0}: {1}".format(row.name, row.custom_trade_licence_expiry) for row in expiring
    ]
    recipients = get_role_emails("Procurement and Director")
    if recipients:
        frappe.sendmail(
            recipients=recipients,
            subject=_("AIG: supplier licences expiring within {0} days").format(
                s.licence_warning_days or 30
            ),
            message="<br>".join(lines),
        )


def get_role_emails(role):
    users = frappe.get_all(
        "Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent"
    )
    if not users:
        return []
    return frappe.get_all(
        "User",
        filters={"name": ["in", users], "enabled": 1},
        pluck="email",
    )
