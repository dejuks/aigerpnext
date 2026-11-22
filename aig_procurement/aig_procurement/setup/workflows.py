# -*- coding: utf-8 -*-
"""
The approval chains, exactly as the AIG manual sets them out.

Proforma   Koree Xinxalaa evaluates -> Koree Bittaa (3) approves -> Enterprise CEO
Tender     Koree Caalbaasii evaluates -> CEO approves -> Record Office registers
Order      Direct goes to Procurement; everything else goes to the CEO,
           because its committee has already signed the sourcing document.

An existing active workflow is never replaced. If AIG already has one on a
document type, the new one is installed switched off and the installer says so.
"""

import frappe

DRAFT = "Draft"
REJECTED = "Rejected"


def state(name, docstatus, role, style=None):
    return {
        "state": name,
        "doc_status": str(docstatus),
        "allow_edit": role,
        "style": style or "",
    }


def move(from_state, action, to_state, role, condition=None, self_approval=0):
    row = {
        "state": from_state,
        "action": action,
        "next_state": to_state,
        "allowed": role,
        "allow_self_approval": self_approval,
    }
    if condition:
        row["condition"] = condition
    return row


def ensure_state_records(states):
    for name in states:
        if not frappe.db.exists("Workflow State", name):
            frappe.get_doc(
                {"doctype": "Workflow State", "workflow_state_name": name, "style": ""}
            ).insert(ignore_permissions=True)


def ensure_action_records(actions):
    for name in actions:
        if not frappe.db.exists("Workflow Action Master", name):
            frappe.get_doc(
                {"doctype": "Workflow Action Master", "workflow_action_name": name}
            ).insert(ignore_permissions=True)


def install(name, doctype, states, transitions):
    """Create one workflow, leaving any existing active one alone."""
    ensure_state_records([row["state"] for row in states])
    ensure_action_records([row["action"] for row in transitions])

    if frappe.db.exists("Workflow", name):
        return "exists"

    other = frappe.db.exists("Workflow", {"document_type": doctype, "is_active": 1})
    is_active = 0 if other else 1

    frappe.get_doc(
        {
            "doctype": "Workflow",
            "workflow_name": name,
            "document_type": doctype,
            "workflow_state_field": "workflow_state",
            "is_active": is_active,
            "send_email_alert": 1,
            "states": states,
            "transitions": transitions,
        }
    ).insert(ignore_permissions=True)

    return "created" if is_active else "created-inactive"


# ---------------------------------------------------------------------------


def create_all():
    report = {}
    report["AIG Proforma Analysis"] = proforma_analysis()
    report["AIG Tender"] = tender()
    report["Purchase Order"] = purchase_order()
    return report


def proforma_analysis():
    states = [
        state(DRAFT, 0, "Purchaser"),
        state("Pending Evaluation", 0, "AIG Evaluation Committee"),
        state("Pending Purchase Committee", 0, "AIG Purchase Committee"),
        state("Pending CEO Approval", 0, "AIG CEO"),
        state("Approved", 1, "Record Officer", "Success"),
        state(REJECTED, 0, "Purchaser", "Danger"),
    ]

    transitions = [
        move(DRAFT, "Submit for Evaluation", "Pending Evaluation", "Purchaser"),
        move("Pending Evaluation", "Recommend", "Pending Purchase Committee",
             "AIG Evaluation Committee"),
        move("Pending Evaluation", "Reject", REJECTED, "AIG Evaluation Committee"),
        move("Pending Purchase Committee", "Approve", "Pending CEO Approval",
             "AIG Purchase Committee"),
        move("Pending Purchase Committee", "Reject", REJECTED, "AIG Purchase Committee"),
        move("Pending CEO Approval", "Approve", "Approved", "AIG CEO"),
        move("Pending CEO Approval", "Reject", REJECTED, "AIG CEO"),
        move(REJECTED, "Revise", DRAFT, "Purchaser", self_approval=1),
    ]

    return install("AIG Proforma Approval", "AIG Proforma Analysis", states, transitions)


def tender():
    states = [
        state(DRAFT, 0, "Purchaser"),
        state("Published", 0, "Purchaser"),
        state("Pending Bid Committee", 0, "Tender Committee"),
        state("Pending CEO Approval", 0, "AIG CEO"),
        state("Approved", 1, "Record Officer", "Success"),
        state("Registered", 1, "Record Officer", "Success"),
        state(REJECTED, 0, "Purchaser", "Danger"),
        state("Cancelled", 2, "Procurement and Director", "Danger"),
    ]

    transitions = [
        move(DRAFT, "Publish", "Published", "Purchaser"),
        move("Published", "Close Bidding", "Pending Bid Committee", "Purchaser"),
        move("Pending Bid Committee", "Recommend Award", "Pending CEO Approval",
             "Tender Committee"),
        move("Pending Bid Committee", "Reject", REJECTED, "Tender Committee"),
        move("Pending CEO Approval", "Approve", "Approved", "AIG CEO"),
        move("Pending CEO Approval", "Reject", REJECTED, "AIG CEO"),
        move("Approved", "Register", "Registered", "Record Officer"),
        move(REJECTED, "Revise", DRAFT, "Purchaser", self_approval=1),
        move("Approved", "Cancel", "Cancelled", "Procurement and Director"),
        move("Registered", "Cancel", "Cancelled", "Procurement and Director"),
    ]

    return install("AIG Tender Approval", "AIG Tender", states, transitions)


def purchase_order():
    direct = 'doc.custom_procurement_method == "Direct Purchase"'
    not_direct = 'doc.custom_procurement_method != "Direct Purchase"'

    states = [
        state(DRAFT, 0, "Purchaser"),
        state("Pending Procurement Review", 0, "Procurement and Director"),
        state("Pending CEO Approval", 0, "AIG CEO"),
        state("Approved", 1, "Record Officer", "Success"),
        state("Registered", 1, "Record Officer", "Success"),
        state(REJECTED, 0, "Purchaser", "Danger"),
        state("Cancelled", 2, "Procurement and Director", "Danger"),
    ]

    transitions = [
        move(DRAFT, "Submit for Approval", "Pending Procurement Review", "Purchaser",
             condition=direct),
        move(DRAFT, "Submit for Approval", "Pending CEO Approval", "Purchaser",
             condition=not_direct),
        move("Pending Procurement Review", "Approve", "Approved", "Procurement and Director"),
        move("Pending Procurement Review", "Reject", REJECTED, "Procurement and Director"),
        move("Pending CEO Approval", "Approve", "Approved", "AIG CEO"),
        move("Pending CEO Approval", "Reject", REJECTED, "AIG CEO"),
        move("Approved", "Register", "Registered", "Record Officer"),
        move(REJECTED, "Revise", DRAFT, "Purchaser", self_approval=1),
        move("Approved", "Cancel", "Cancelled", "Procurement and Director"),
        move("Registered", "Cancel", "Cancelled", "Procurement and Director"),
    ]

    return install("AIG Purchase Order Approval", "Purchase Order", states, transitions)
