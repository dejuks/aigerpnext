"""Document event handlers for Payment Entry.

Migrated from UI Server Scripts."""

import frappe


# Server Script: Payment Entry Approval (Before Submit on Payment Entry)
def payment_entry_approval(doc, method=None):
    roles = frappe.get_all("Has Role",
                           filters={"parent": frappe.session.user, "parenttype": "User"},
                           pluck="role")

    # the database still holds the state before this action
    old_state = frappe.db.get_value("Payment Entry", doc.name, "workflow_state")
    if old_state != "Approved For Payment":
        frappe.throw("Payment Entry must be fully approved before payment.")

    if "Accountant" not in roles and "System Manager" not in roles:
        frappe.throw("Only an Accountant can make the payment.")


# Server Script: Payment Entry Script (Before Save on Payment Entry)
def payment_entry_script(doc, method=None):
    PO_DT = "Payment Order"
    EDITABLE = ["Draft", "Returned To Purchaser"]
    LOCKED = [
        "payment_type", "party_type", "party",
        "paid_amount", "received_amount",
        "paid_from", "paid_to", "mode_of_payment",
        "posting_date", "payment_order"
    ]

    roles = frappe.get_all(
        "Has Role",
        filters={
            "parent": frappe.session.user,
            "parenttype": "User"
        },
        pluck="role"
    )

    state = doc.get("workflow_state") or "Draft"
    before = doc.get_doc_before_save()

    # Salary payments created by "Pay Payroll (Bulk)" (Payroll Entry) do not need a Payment Order.
    # The bulk script writes remarks starting with "Salary payment".
    is_payroll = (
        doc.get("party_type") == "Employee"
        and str(doc.get("remarks") or "").startswith("Salary payment")
    )

    # Purchasing requests still require an approved Payment Order.
    if state in EDITABLE and doc.get("payment_type") == "Pay" and not is_payroll:
        payment_order = doc.get("payment_order")

        if not payment_order:
            frappe.throw("Payment Order is required.")

        if frappe.db.get_value(PO_DT, payment_order, "docstatus") != 1:
            frappe.throw(
                "Payment Order " + str(payment_order)
                + " is not approved yet."
            )

    # Allow customer receipt editing only while it remains Receipt Draft.
    receipt_editable = (
        state == "Receipt Draft"
        and doc.get("payment_type") == "Receive"
        and doc.get("party_type") == "Customer"
        and doc.docstatus == 0
        and before
        and before.get("workflow_state") == "Receipt Draft"
        and before.get("payment_type") == "Receive"
        and before.get("party_type") == "Customer"
        and before.docstatus == 0
    )

    # Preserve field locking during purchasing approvals and receipt submission.
    if (
        before
        and state not in EDITABLE
        and not receipt_editable
        and not is_payroll
        and "System Manager" not in roles
    ):
        for fieldname in LOCKED:
            if str(before.get(fieldname)) != str(doc.get(fieldname)):
                frappe.throw(
                    str(fieldname)
                    + " cannot be changed during approval. "
                    + "Reject the request so the purchaser can edit it."
                )

    if before:
        old_state = before.get("workflow_state")

        # Purchasing rejection must include a reason.
        if state == "Returned To Purchaser" and old_state != state:
            reason = doc.get("rejection_reason") or ""

            if not reason.strip():
                frappe.throw("Please enter a rejection reason.")

            doc.add_comment(
                "Comment",
                "Rejected by " + str(frappe.session.user)
                + " (" + str(old_state) + "): " + str(reason)
            )

        # Clear the reason when the purchaser resubmits.
        if (
            old_state == "Returned To Purchaser"
            and state == "Pending Finance Head"
        ):
            doc.rejection_reason = None
