"""Document event handlers for Material Request.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG - MR estimated cost and tier (Before Save on Material Request)
def aig_mr_estimated_cost_and_tier(doc, method=None):
    LIMITS = [50000, 4000000, 7000000]        # ETB. The only place the limits are written.
    if doc.docstatus == 0:
        total = 0
        missing = []
        for row in doc.items:
            rate = row.get("rate") or 0                                   # 1 row rate
            if not rate:
                ip = frappe.get_all("Item Price", fields=["price_list_rate"],        # 2 Standard Buying
                                    filters={"item_code": row.item_code, "price_list": "Standard Buying"},
                                    order_by="valid_from desc", limit_page_length=1)
                if ip:
                    rate = ip[0].price_list_rate or 0
            if not rate:
                rate = frappe.db.get_value("Item", row.item_code, "valuation_rate") or 0        # 3
            if not rate:
                rate = frappe.db.get_value("Item", row.item_code, "last_purchase_rate") or 0    # 4
            if not rate:
                missing.append(row.item_code)
            total = total + (row.qty or 0) * rate
        if missing and doc.material_request_type in ("Material Issue", "Material Transfer"):
            frappe.throw("No price found for: " + ", ".join(missing) + ". Ask Procurement to add an Item Price.")
        doc.custom_estimated_total = total
        if total <= LIMITS[0]:
            doc.custom_value_tier = "T1"
        elif total <= LIMITS[1]:
            doc.custom_value_tier = "T2"
        elif total <= LIMITS[2]:
            doc.custom_value_tier = "T3"
        else:
            doc.custom_value_tier = "T4"
        owner = doc.owner or frappe.session.user
        dept = frappe.db.get_value("Employee", {"user_id": owner}, "department")
        if dept:
            doc.custom_department = dept


# Server Script: AIG MR Allow Edit After Submit (Before Save (Submitted Document) on Material Request)
def aig_mr_allow_edit_after_submit(doc, method=None):
    roles = frappe.get_all("Has Role", filters={"parent": frappe.session.user, "parenttype": "User"}, pluck="role")
    allowed = ["Purchaser", "AIG Purchaser", "Procurement and Property Director", "System Manager"]
    ok = False
    for r in allowed:
        if r in roles:
            ok = True
    if doc.material_request_type == "Purchase" and ok:
        doc.flags.ignore_validate_update_after_submit = True


# Server Script: AIG MR Default Warehouse (Before Validate on Material Request)
def aig_mr_default_warehouse(doc, method=None):
    if doc.material_request_type == "Purchase":
        comp = doc.company
        fallback = ""

        sw = doc.get("set_warehouse")
        if sw and frappe.db.get_value("Warehouse", sw, "company") != comp:
            doc.set_warehouse = ""
            sw = ""
        if sw:
            fallback = sw
        if not fallback:
            dw = frappe.db.get_single_value("Stock Settings", "default_warehouse")
            if dw and frappe.db.get_value("Warehouse", dw, "company") == comp:
                fallback = dw
        if not fallback:
            counts = {}
            for b in frappe.get_all("Bin", fields=["warehouse"], limit_page_length=0):
                counts[b.warehouse] = counts.get(b.warehouse, 0) + 1
            top = 0
            for w in counts:
                if counts[w] > top and frappe.db.get_value("Warehouse", w, "company") == comp:
                    top = counts[w]
                    fallback = w
        if not fallback:
            fallback = frappe.db.get_value("Warehouse", {"company": comp, "is_group": 0, "disabled": 0}, "name") or ""

        link_fields = frappe.get_all("Custom Field", filters={"dt": "Item", "fieldtype": "Link", "options": "Warehouse"}, fields=["fieldname"])

        for row in doc.items:
            if row.item_code:
                cur = row.warehouse
                cur_ok = bool(cur) and frappe.db.get_value("Warehouse", cur, "company") == comp
                if not cur_ok:
                    cands = []
                    for d in frappe.get_all("Item Default", filters={"parent": row.item_code, "company": comp}, fields=["default_warehouse"]):
                        cands.append(d.default_warehouse)
                    for d in frappe.get_all("Item Default", filters={"parent": row.item_code}, fields=["default_warehouse"]):
                        cands.append(d.default_warehouse)
                    for cf in link_fields:
                        cands.append(frappe.db.get_value("Item", row.item_code, cf.fieldname))
                    for d in frappe.get_all("Item Reorder", filters={"parent": row.item_code}, fields=["warehouse"]):
                        cands.append(d.warehouse)
                    for d in frappe.get_all("Bin", filters={"item_code": row.item_code}, fields=["warehouse"], order_by="actual_qty desc"):
                        cands.append(d.warehouse)
                    pick = ""
                    for w in cands:
                        if not pick and w and frappe.db.get_value("Warehouse", w, "company") == comp:
                            pick = w
                    row.warehouse = pick or fallback


# Server Script: AIG MR Hidden Placeholder Item (Before Validate on Material Request)
def aig_mr_hidden_placeholder_item(doc, method=None):
    if doc.material_request_type == "Purchase":
        for row in doc.items:
            if not row.item_code:
                ph = frappe.db.get_value("Item", {"item_name": "Unspecified Item"}, "name")
                if not ph:
                    grp = frappe.db.get_value("Item Group", {"is_group": 0}, "name") or "All Item Groups"
                    it = frappe.get_doc({
                        "doctype": "Item",
                        "item_name": "Unspecified Item",
                        "item_group": grp,
                        "stock_uom": "Nos",
                        "is_stock_item": 0,
                        "description": "Generic item used for purchase requests until the store keeper records the real item at receipt."
                    })
                    it.insert(ignore_permissions=True)
                    ph = it.name
                row.item_code = ph
                text = row.get("custom_item_specification") or row.get("description") or "Requested item"
                row.description = text
                row.item_name = text[:140]
                if not row.uom:
                    row.uom = "Nos"
                if not row.stock_uom:
                    row.stock_uom = "Nos"
                if not row.conversion_factor:
                    row.conversion_factor = 1


# Server Script: AIG MR Purchase Method (Before Save on Material Request)
def aig_mr_purchase_method(doc, method=None):
    total = 0
    for row in doc.items:
        price = row.get("rate") or row.get("custom_estimated_unit_price") or 0
        total = total + (row.qty or 0) * price
    doc.custom_estimated_total = total

    if doc.material_request_type == "Purchase" and not doc.get("custom_method_overridden"):
        if doc.get("custom_allow_unlimited_direct_purchase"):
            m = "Unlimited Direct Purchase"
        elif total < 20000:
            m = "Direct Purchase"
        elif total <= 750000:
            m = "Proforma"
        else:
            m = "Bulk Tender"
        doc.custom_purchase_method = m


# Server Script: AIG MR Recalc After Submit Edit (After Save (Submitted Document) on Material Request)
def aig_mr_recalc_after_submit_edit(doc, method=None):
    total = 0
    for row in doc.items:
        price = row.get("rate") or row.get("custom_estimated_unit_price") or 0
        total = total + (row.qty or 0) * price

    if (doc.get("custom_estimated_total") or 0) != total:
        frappe.db.set_value("Material Request", doc.name, "custom_estimated_total", total, update_modified=False)
        doc.custom_estimated_total = total

    if doc.material_request_type == "Purchase" and not doc.get("custom_method_overridden"):
        if doc.get("custom_allow_unlimited_direct_purchase"):
            m = "Unlimited Direct Purchase"
        elif total < 20000:
            m = "Direct Purchase"
        elif total <= 750000:
            m = "Proforma"
        else:
            m = "Bulk Tender"
        frappe.db.set_value("Material Request", doc.name, "custom_purchase_method", m, update_modified=False)
        doc.custom_purchase_method = m


# Server Script: AIG MR Stock Qty Sync (Before Save on Material Request)
def aig_mr_stock_qty_sync(doc, method=None):
    for row in doc.items:
        if not row.get("conversion_factor"):
            row.conversion_factor = 1
        row.stock_qty = (row.qty or 0) * row.conversion_factor


# Server Script: AIG MR Stock Qty Sync After Submit (Before Save (Submitted Document) on Material Request)
def aig_mr_stock_qty_sync_after_submit(doc, method=None):
    for row in doc.items:
        if not row.get("conversion_factor"):
            row.conversion_factor = 1
        row.stock_qty = (row.qty or 0) * row.conversion_factor


# Server Script: AIG MR Total After Save (After Save on Material Request)
def aig_mr_total_after_save(doc, method=None):
    total = 0
    for row in doc.items:
        price = row.get("rate") or row.get("custom_estimated_unit_price") or 0
        total = total + (row.qty or 0) * price

    if (doc.get("custom_estimated_total") or 0) != total:
        frappe.db.set_value("Material Request", doc.name, "custom_estimated_total", total, update_modified=False)
        doc.custom_estimated_total = total

    if doc.material_request_type == "Purchase" and not doc.get("custom_method_overridden"):
        if doc.get("custom_allow_unlimited_direct_purchase"):
            m = "Unlimited Direct Purchase"
        elif total < 20000:
            m = "Direct Purchase"
        elif total <= 750000:
            m = "Proforma"
        else:
            m = "Bulk Tender"
        frappe.db.set_value("Material Request", doc.name, "custom_purchase_method", m, update_modified=False)
        doc.custom_purchase_method = m


# Server Script: AIG MR Total After Submit (After Submit on Material Request)
def aig_mr_total_after_submit(doc, method=None):
    total = 0
    for row in doc.items:
        price = row.get("rate") or row.get("custom_estimated_unit_price") or 0
        total = total + (row.qty or 0) * price

    if (doc.get("custom_estimated_total") or 0) != total:
        frappe.db.set_value("Material Request", doc.name, "custom_estimated_total", total, update_modified=False)
        doc.custom_estimated_total = total

    if doc.material_request_type == "Purchase" and not doc.get("custom_method_overridden"):
        if doc.get("custom_allow_unlimited_direct_purchase"):
            m = "Unlimited Direct Purchase"
        elif total < 20000:
            m = "Direct Purchase"
        elif total <= 750000:
            m = "Proforma"
        else:
            m = "Bulk Tender"
        frappe.db.set_value("Material Request", doc.name, "custom_purchase_method", m, update_modified=False)
        doc.custom_purchase_method = m


# Server Script: Re Material Request (Before Save on Material Request)
def re_material_request(doc, method=None):
    if doc.has_value_changed("workflow_state") and doc.workflow_state != "Re Material Issue Request":
        doc.append("custom_approval_history", {
            "user": frappe.session.user,
            "role": ", ".join(frappe.get_all("Has Role", filters={"parent": frappe.session.user}, pluck="role")),
            "action": doc.workflow_state,
            "remarks": "",
        })
