"""Document event handlers for Payment Order.

Migrated from UI Server Scripts."""

import frappe


# Server Script: Payment Order Approval - Before Submit (Before Submit on Payment Order)
def payment_order_approval_before_submit(doc, method=None):
    roles = frappe.get_all("Has Role",
                           filters={"parent": frappe.session.user, "parenttype": "User"},
                           pluck="role")

    # the database still holds the state before this action
    old_state = frappe.db.get_value("Payment Order", doc.name, "workflow_state")
    if old_state != "Ready For Payment Order":
        frappe.throw("Payment Order must be fully approved before it is issued.")

    if "Accountant" not in roles and "System Manager" not in roles:
        frappe.throw("Only an Accountant can make the payment order.")


# Server Script: Payment Order Approval-validation (Before Save on Payment Order)
def payment_order_approval_validation(doc, method=None):
    EDITABLE = ["Draft", "Returned To Purchaser"]
    LOCKED = ["company", "payment_order_type", "party", "posting_date",
              "company_bank", "company_bank_account", "account"]

    roles = frappe.get_all("Has Role",
                           filters={"parent": frappe.session.user, "parenttype": "User"},
                           pluck="role")
    state = doc.get("workflow_state") or "Draft"
    before = doc.get_doc_before_save()
    old = (before.get("workflow_state") or "Draft") if before else None

    # 1. An order leaving Draft must contain payment rows
    if state != "Draft" and not doc.get("references"):
        frappe.throw("Add at least one payment row before sending for approval.")

    # 2. Freeze content once the order is in the approval chain
    if before and old not in EDITABLE and "System Manager" not in roles:
        for f in LOCKED:
            if str(before.get(f)) != str(doc.get(f)):
                frappe.throw("{0} cannot be changed during approval. Reject the order so the purchaser can edit it.".format(f))
        old_rows = "|".join(["{0}:{1}".format(r.reference_name, r.amount) for r in before.get("references")])
        new_rows = "|".join(["{0}:{1}".format(r.reference_name, r.amount) for r in doc.get("references")])
        if old_rows != new_rows:
            frappe.throw("Payment rows cannot be changed during approval. Reject the order so the purchaser can edit it.")

    if before:
        # 3. A rejection must carry a reason
        if state == "Returned To Purchaser" and old != state:
            if not (doc.rejection_reason or "").strip():
                frappe.throw("Please enter a rejection reason.")
            doc.add_comment("Comment", "Rejected by {0} ({1}): {2}".format(
                frappe.session.user, old, doc.rejection_reason))
        # 4. Clear the reason when the purchaser resubmits
        if old == "Returned To Purchaser" and state == "Pending Procurement Admin":
            doc.rejection_reason = None
