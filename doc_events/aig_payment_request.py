"""Document event handlers for AIG Payment Request.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Payment Request Fill Requester (Before Validate on AIG Payment Request)
def aig_payment_request_fill_requester(doc, method=None):
    if not doc.requested_by:
        emp = frappe.db.get_all("Employee", filters={"user_id": frappe.session.user}, fields=["employee_name", "department"], limit=1)
        if emp:
            doc.requested_by = emp[0].employee_name
            if not doc.department and emp[0].department:
                doc.department = emp[0].department
    if not doc.payment_purpose:
        if doc.purchase_invoice:
            doc.payment_purpose = "Payment for invoice " + doc.purchase_invoice
        else:
            doc.payment_purpose = "Supplier payment"
