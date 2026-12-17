"""Document event handlers for Item.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Item Approval Guard (Before Save on Item)
def aig_item_approval_guard(doc, method=None):
    old = frappe.db.get_value("Item", doc.name, "custom_approval_status")
    if old and old != doc.custom_approval_status:
        is_mgr = frappe.session.user == "Administrator"
        for r in ["Item Manager", "System Manager"]:
            if frappe.db.exists("Has Role", {"parent": frappe.session.user, "role": r}):
                is_mgr = True
        if not is_mgr:
            frappe.throw("Only an Item Manager can change the approval status of an item.")


# Server Script: AIG Item New Is Pending (Before Insert on Item)
def aig_item_new_is_pending(doc, method=None):
    is_mgr = frappe.session.user == "Administrator"
    for r in ["Item Manager", "System Manager"]:
        if frappe.db.exists("Has Role", {"parent": frappe.session.user, "role": r}):
            is_mgr = True
    if not is_mgr:
        doc.custom_approval_status = "Pending Approval"


# Server Script: AIG Item Notify Approvers (After Insert on Item)
def aig_item_notify_approvers(doc, method=None):
    if doc.custom_approval_status == "Pending Approval":
        for u in frappe.get_all("Has Role", filters={"role": "Item Manager", "parenttype": "User"}, fields=["parent"]):
            if frappe.db.get_value("User", u.parent, "enabled"):
                try:
                    td = frappe.get_doc({"doctype": "ToDo", "allocated_to": u.parent, "reference_type": "Item",
                                         "reference_name": doc.name, "priority": "Medium",
                                         "description": "New item needs approval: " + str(doc.item_name or doc.name)})
                    td.insert(ignore_permissions=True)
                except Exception:
                    pass
