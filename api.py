"""Whitelisted API methods migrated from UI Server Scripts (type API)."""

import json

import frappe


# Server Script: AIG Award By Item (API: aig_award_by_item)
@frappe.whitelist()
def aig_award_by_item():
    TAX_TEMPLATE = "AIG Ethiopian Purchase Tax Rule"

    rfq = frappe.form_dict.get("rfq")
    method = frappe.form_dict.get("method") or "Proforma"
    awards = json.loads(frappe.form_dict.get("awards") or "[]")

    if not rfq or not awards:
        frappe.throw("Nothing to award.")

    rfq_doc = frappe.get_doc("Request for Quotation", rfq)
    if rfq_doc.docstatus != 1:
        frappe.throw("The Request for Quotation must be submitted.")

    rfq_rows = {}
    for i in rfq_doc.items:
        rfq_rows[i.name] = i

    awarded = []
    by_sq = {}
    for a in awards:
        rfq_item = a.get("rfq_item")
        sq_item = a.get("sq_item")
        note = (a.get("narration") or "").strip()
        if rfq_item not in rfq_rows:
            frappe.throw("Unknown item in the award list.")
        label = rfq_rows[rfq_item].description or rfq_rows[rfq_item].item_name or rfq_item
        if not sq_item:
            frappe.throw("Select a winning supplier for: " + label)
        if not note:
            frappe.throw("Write the basis of award for: " + label)

        sqi = frappe.db.get_value(
            "Supplier Quotation Item", sq_item,
            ["parent", "item_code", "item_name", "description", "qty", "rate", "uom",
             "stock_uom", "conversion_factor", "warehouse", "material_request",
             "material_request_item", "request_for_quotation", "request_for_quotation_item"],
            as_dict=True,
        )
        if not sqi or sqi.request_for_quotation != rfq or sqi.request_for_quotation_item != rfq_item:
            frappe.throw("The selected quotation does not match the item: " + label)

        awarded.append(rfq_item)
        if sqi.parent not in by_sq:
            by_sq[sqi.parent] = []
        by_sq[sqi.parent].append({"sqi": sqi, "sq_item": sq_item, "rfq_item": rfq_item, "note": note, "label": label})

    for n in rfq_rows:
        if n not in awarded:
            frappe.throw("Every item needs a winner. Missing: " + (rfq_rows[n].description or rfq_rows[n].item_name or n))

    for sq in by_sq:
        if frappe.db.exists("Purchase Order Item", {"supplier_quotation": sq, "docstatus": ["<", 2]}):
            frappe.throw("A Purchase Order already exists for quotation " + sq + ".")

    created = []
    for sq, lines in by_sq.items():
        head = frappe.db.get_value("Supplier Quotation", sq, ["supplier", "company", "currency", "docstatus"], as_dict=True)
        if head.docstatus != 1:
            frappe.throw("Quotation " + sq + " is not submitted.")

        items = []
        for ln in lines:
            s = ln["sqi"]
            items.append({
                "item_code": s.item_code,
                "item_name": s.item_name,
                "description": s.description,
                "qty": s.qty,
                "uom": s.uom,
                "stock_uom": s.stock_uom,
                "conversion_factor": s.conversion_factor,
                "rate": s.rate,
                "warehouse": s.warehouse,
                "schedule_date": rfq_rows[ln["rfq_item"]].schedule_date,
                "supplier_quotation": sq,
                "supplier_quotation_item": ln["sq_item"],
                "material_request": s.material_request,
                "material_request_item": s.material_request_item,
            })

        po = frappe.get_doc({
            "doctype": "Purchase Order",
            "supplier": head.supplier,
            "company": head.company,
            "currency": head.currency,
            "transaction_date": frappe.utils.today(),
            "schedule_date": items[0]["schedule_date"],
            "custom_procurement_method": method,
            "items": items,
        })

        if frappe.db.exists("Purchase Taxes and Charges Template", TAX_TEMPLATE):
            po.taxes_and_charges = TAX_TEMPLATE
            tpl = frappe.get_doc("Purchase Taxes and Charges Template", TAX_TEMPLATE)
            for t in tpl.taxes:
                po.append("taxes", {
                    "category": t.category,
                    "add_deduct_tax": t.add_deduct_tax,
                    "charge_type": t.charge_type,
                    "account_head": t.account_head,
                    "description": t.description,
                    "rate": t.rate,
                })

        po.insert()
        for ln in lines:
            po.add_comment("Comment", "Basis of award - " + ln["label"] + ": " + ln["note"])
        created.append(po.name)

    frappe.response["message"] = created
    return frappe.response.get("message")


# Server Script: AIG Can Make RFQ (API: aig_can_make_rfq)
@frappe.whitelist()
def aig_can_make_rfq():
    allowed = []
    wf = frappe.db.get_value("Workflow", {"document_type": "Material Request", "is_active": 1}, "name")
    if wf:
        for t in frappe.get_all("Workflow Transition", filters={"parent": wf, "state": ["like", "%Purchaser%"]}, fields=["allowed"]):
            if t.allowed and t.allowed not in allowed:
                allowed.append(t.allowed)
    mine = []
    for r in frappe.get_doc("User", frappe.session.user).roles:
        mine.append(r.role)
    ok = True
    if allowed and frappe.session.user != "Administrator" and "System Manager" not in mine:
        ok = False
        for a in allowed:
            if a in mine:
                ok = True

    frappe.response["message"] = 1 if ok else 0
    return frappe.response.get("message")


# Server Script: AIG Cast Vote (API: aig_cast_vote)
@frappe.whitelist()
def aig_cast_vote():
    po = frappe.form_dict.get("po")
    decision = frappe.form_dict.get("decision")
    remarks = (frappe.form_dict.get("remarks") or "").strip()
    me = frappe.session.user

    if decision not in ("Approved", "Rejected"):
        frappe.throw("Invalid decision.")

    st = frappe.db.get_value("Purchase Order", po, ["workflow_state", "docstatus"], as_dict=True)
    if not st or st.workflow_state != "Pending Tender Committee" or st.docstatus != 0:
        frappe.throw("This Purchase Order is not waiting for the committee.")

    rows = frappe.get_all(
        "PO Committee Approval",
        filters={"parent": po, "parenttype": "Purchase Order", "member": me},
        fields=["name", "decision"],
    )
    if not rows:
        frappe.throw("You are not a committee member of this Purchase Order.")
    if rows[0].decision != "Pending":
        frappe.throw("You have already decided: " + rows[0].decision)
    if decision == "Rejected" and not remarks:
        frappe.throw("Please write a reason when rejecting.")

    frappe.db.set_value("PO Committee Approval", rows[0].name, {
        "decision": decision,
        "remarks": remarks,
        "decided_on": frappe.utils.now_datetime(),
    })

    approved = 0
    rejected = 0
    for r in frappe.get_all("PO Committee Approval", filters={"parent": po, "parenttype": "Purchase Order"}, fields=["decision"]):
        if r.decision == "Approved":
            approved = approved + 1
        elif r.decision == "Rejected":
            rejected = rejected + 1

    frappe.db.set_value("Purchase Order", po, {
        "custom_approved_count": approved,
        "custom_rejected_count": rejected,
    })

    frappe.get_doc({
        "doctype": "Comment",
        "comment_type": "Comment",
        "reference_doctype": "Purchase Order",
        "reference_name": po,
        "content": me + " voted " + decision + ((": " + remarks) if remarks else ""),
    }).insert(ignore_permissions=True)

    frappe.response["message"] = {"approved": approved, "rejected": rejected}
    return frappe.response.get("message")


# Server Script: AIG Get Purchasers (API: aig_get_purchasers)
@frappe.whitelist()
def aig_get_purchasers():
    users = frappe.get_all(
        "Has Role",
        filters={"role": "Purchaser", "parenttype": "User"},
        pluck="parent",
    )
    frappe.response["message"] = frappe.get_all(
        "User",
        filters={"name": ["in", users], "enabled": 1},
        pluck="name",
        order_by="name",
    )
    return frappe.response.get("message")


# Server Script: AIG Make Stock Items (API: aig_make_stock_items)
@frappe.whitelist()
def aig_make_stock_items():
    me = frappe.session.user
    roles = [r.role for r in frappe.get_all("Has Role", filters={"parent": me, "parenttype": "User"}, fields=["role"])]
    allowed = ["Store keeper", "AIG Store Keeper", "General Store Manager", "Stock Manager", "System Manager"]
    if not any(r in allowed for r in roles):
        frappe.throw("Only the store can register received items.")

    po = frappe.form_dict.get("po")
    lines = json.loads(frappe.form_dict.get("lines") or "[]")
    if not po or not lines:
        frappe.throw("Nothing to register.")

    pst = frappe.db.get_value("Purchase Order", po, ["docstatus", "workflow_state", "custom_received"], as_dict=True)
    if not pst or pst.docstatus != 1:
        frappe.throw("The Purchase Order must be approved and registered first.")
    if pst.custom_received:
        frappe.throw("This Purchase Order has already been fully received.")

    result = []
    for ln in lines:
        code = (ln.get("item_code") or "").strip()
        name = (ln.get("new_name") or "").strip()

        if code:
            if not frappe.db.get_value("Item", code, "is_stock_item"):
                frappe.throw(code + " is not a stock item. Choose a stock item or type a new item name.")
        else:
            if not name:
                frappe.throw("For every row, choose an existing stock item or type the new item name.")
            if not ln.get("item_group"):
                frappe.throw("Item group is required for: " + name)
            code = frappe.db.get_value("Item", {"item_name": name, "is_stock_item": 1}, "name")
            if not code:
                item = frappe.get_doc({
                    "doctype": "Item",
                    "item_code": name,
                    "item_name": name,
                    "item_group": ln.get("item_group"),
                    "stock_uom": ln.get("uom") or "Nos",
                    "is_stock_item": 1,
                    "is_purchase_item": 1,
                    "has_serial_no": 1 if ln.get("has_serial_no") else 0,
                    "brand": ln.get("brand") or None,
                    "description": ln.get("spec") or name,
                })
                item.insert(ignore_permissions=True)
                code = item.name
        result.append(code)

        # point the PO row at the real item, so the Purchase Receipt matches it
        poi = ln.get("po_item")
        if poi:
            it = frappe.db.get_value("Item", code, ["item_name", "stock_uom"], as_dict=True)
            vals = {"item_code": code, "item_name": it.item_name, "stock_uom": it.stock_uom,
                    "uom": it.stock_uom, "conversion_factor": 1}
            if ln.get("spec"):
                vals["description"] = ln.get("spec")
            frappe.db.set_value("Purchase Order Item", poi, vals)
            frappe.get_doc({"doctype": "Comment", "comment_type": "Comment",
                "reference_doctype": "Purchase Order", "reference_name": po,
                "content": "At receipt, '" + (ln.get("description") or "") + "' was recorded as stock item " + code + " by " + me,
            }).insert(ignore_permissions=True)

    frappe.response["message"] = result
    return frappe.response.get("message")


# Server Script: AIG MR Gate (API: aig_mr_gate)
@frappe.whitelist()
def aig_mr_gate():
    allowed = frappe.get_all("Role", filters={"name": ["like", "%Purchaser%"], "disabled": 0}, pluck="name")
    mine = []
    for r in frappe.get_doc("User", frappe.session.user).roles:
        mine.append(r.role)
    ok = False
    if frappe.session.user == "Administrator" or "System Manager" in mine:
        ok = True
    for a in allowed:
        if a in mine:
            ok = True

    bn = ""
    bs = ""
    mr = frappe.form_dict.get("mr")
    if mr:
        b = frappe.db.get_value("AIG Tender Bid Document", {"material_request": mr}, ["name", "workflow_state"], as_dict=True)
        if b:
            bn = b.name
            bs = b.workflow_state or ""
    frappe.response["message"] = {"can": 1 if ok else 0, "bid": bn, "state": bs}
    return frappe.response.get("message")


# Server Script: AIG PO From MR API (API: aig_po_from_mr)
@frappe.whitelist()
def aig_po_from_mr():
    name = frappe.form_dict.get("name")
    if not frappe.db.exists("Material Request", name):
        frappe.throw("Material Request not found.")
    mr = frappe.get_doc("Material Request", name)
    if mr.material_request_type != "Purchase" or mr.docstatus != 1:
        frappe.throw("Only a submitted Purchase request can be turned into a Purchase Order.")
    items = []
    for r in mr.items:
        left = (r.qty or 0) - (r.ordered_qty or 0)
        if left > 0:
            items.append({
                "item_code": r.item_code,
                "item_name": r.item_name,
                "description": r.description or r.get("custom_item_specification") or r.item_name,
                "qty": left,
                "uom": r.uom or "Nos",
                "stock_uom": r.stock_uom or "Nos",
                "conversion_factor": r.conversion_factor or 1,
                "schedule_date": r.schedule_date or mr.schedule_date,
                "rate": r.rate or r.get("custom_estimated_unit_price") or 0,
                "warehouse": r.warehouse,
                "material_request": mr.name,
                "material_request_item": r.name
            })
    if not items:
        frappe.throw("Nothing left to order on this request.")
    frappe.response["message"] = {
        "header": {
            "company": mr.company,
            "schedule_date": mr.schedule_date,
            "custom_procurement_method": mr.get("custom_purchase_method")
        },
        "items": items
    }
    return frappe.response.get("message")


# Server Script: AIG PR Info API (API: aig_pr_info)
@frappe.whitelist()
def aig_pr_info():
    res = {"employee": "", "employee_name": "", "department": "", "flow": []}
    emp = frappe.db.get_all("Employee", filters={"user_id": frappe.session.user}, fields=["name", "employee_name", "department"], limit=1)
    if emp:
        res["employee"] = emp[0].name
        res["employee_name"] = emp[0].employee_name
        res["department"] = emp[0].department or ""

    def full(u):
        return frappe.db.get_value("User", u, "full_name") or u

    def history(doctype, name):
        out = []
        for v in frappe.db.get_all("Version", filters={"ref_doctype": doctype, "docname": name}, fields=["owner", "creation", "data"], order_by="creation asc"):
            try:
                d = json.loads(v.data)
            except:
                continue
            for ch in (d.get("changed") or []):
                if ch[0] == "workflow_state":
                    out.append({"old": (ch[1] or ""), "new": (ch[2] or ""), "user": v.owner, "on": str(v.creation)[:10]})
        for w in frappe.db.get_all("Workflow Action", filters={"reference_doctype": doctype, "reference_name": name, "status": "Completed"}, fields=["workflow_state", "completed_by", "modified"]):
            if w.completed_by:
                out.append({"old": (w.workflow_state or ""), "new": "", "user": w.completed_by, "on": str(w.modified)[:10]})
        return out

    def who(entries, keys, use_new):
        names = []
        for e in entries:
            txt = (e["new"] if use_new else e["old"]).lower()
            hit = False
            for k in keys:
                if k in txt:
                    hit = True
            if hit:
                label = full(e["user"]) + " (" + e["on"] + ")"
                if label not in names:
                    names.append(label)
        return ", ".join(names)

    entries = []
    buyer = ""
    po_state = ""
    inv = frappe.form_dict.get("invoice")
    if inv and frappe.db.exists("Purchase Invoice", inv):
        buyer = full(frappe.db.get_value("Purchase Invoice", inv, "owner"))
        po_rows = frappe.db.get_all("Purchase Invoice Item", filters={"parent": inv}, fields=["purchase_order"], limit=1)
        if po_rows and po_rows[0].purchase_order:
            po = po_rows[0].purchase_order
            po_state = frappe.db.get_value("Purchase Order", po, "workflow_state") or ""
            entries = entries + history("Purchase Order", po)
            mrs = []
            for m in frappe.db.get_all("Purchase Order Item", filters={"parent": po}, pluck="material_request"):
                if m and m not in mrs:
                    mrs.append(m)
            for m in mrs:
                entries = entries + history("Material Request", m)

    approved = who(entries, ["approved"], True)
    enterprise = who(entries, ["enterprise"], False)
    procurement = who(entries, ["procurement", "property", "director"], False)
    purchaser = who(entries, ["purchaser"], False) or buyer

    res["flow"] = [
        {"step": "Approved", "who": approved or (po_state and ("State: " + po_state)) or "Pending"},
        {"step": "Enterprise Head", "who": enterprise or "Pending"},
        {"step": "Procurement", "who": procurement or "Pending"},
        {"step": "Purchaser", "who": purchaser or "Pending"}
    ]
    frappe.response["message"] = res
    return frappe.response.get("message")


# Server Script: AIG RFQ Quotations (API: aig_rfq_quotations)
@frappe.whitelist()
def aig_rfq_quotations():
    rfq = frappe.form_dict.get("rfq")
    if not rfq:
        frappe.throw("Request for Quotation is required.")

    rfq_items = frappe.get_all(
        "Request for Quotation Item",
        filters={"parent": rfq},
        fields=["name", "item_code", "item_name", "description", "qty", "uom", "idx"],
        order_by="idx asc",
        limit_page_length=0,
    )

    sq_items = frappe.get_all(
        "Supplier Quotation Item",
        filters={"request_for_quotation": rfq, "docstatus": 1},
        fields=["name", "parent", "request_for_quotation_item", "rate", "amount"],
        limit_page_length=0,
    )

    sq_info = {}
    for s in sq_items:
        if s.parent not in sq_info:
            sq_info[s.parent] = frappe.db.get_value(
                "Supplier Quotation", s.parent, ["supplier", "supplier_name"], as_dict=True
            )

    result = []
    for ri in rfq_items:
        offers = []
        for s in sq_items:
            if s.request_for_quotation_item == ri.name:
                info = sq_info[s.parent]
                offers.append({
                    "sq_item": s.name,
                    "sq": s.parent,
                    "supplier": info.supplier,
                    "supplier_name": info.supplier_name or info.supplier,
                    "rate": s.rate,
                    "amount": s.amount,
                })
        lowest = None
        if offers:
            lowest = min([o["rate"] for o in offers])
        result.append({
            "rfq_item": ri.name,
            "label": ri.description or ri.item_name or ri.item_code,
            "qty": ri.qty,
            "uom": ri.uom,
            "lowest": lowest,
            "offers": offers,
        })

    frappe.response["message"] = {"items": result}
    return frappe.response.get("message")


# Server Script: AIG RFQ Quotes (API: aig_rfq_quotes)
@frappe.whitelist()
def aig_rfq_quotes():
    rfq = frappe.form_dict.get("rfq")
    if not rfq:
        frappe.throw("Request for Quotation is required.")

    rfq_items = frappe.get_all(
        "Request for Quotation Item",
        filters={"parent": rfq},
        fields=["name", "item_code", "item_name", "description", "qty", "uom", "idx"],
        order_by="idx asc",
        limit_page_length=0,
    )

    sq_items = frappe.get_all(
        "Supplier Quotation Item",
        filters={"request_for_quotation": rfq, "docstatus": 1},
        fields=["name", "parent", "request_for_quotation_item", "rate", "amount"],
        limit_page_length=0,
    )

    sq_info = {}
    for s in sq_items:
        if s.parent not in sq_info:
            sq_info[s.parent] = frappe.db.get_value(
                "Supplier Quotation", s.parent, ["supplier", "supplier_name"], as_dict=True
            )

    result = []
    for ri in rfq_items:
        offers = []
        for s in sq_items:
            if s.request_for_quotation_item == ri.name:
                info = sq_info[s.parent]
                offers.append({
                    "sq_item": s.name,
                    "sq": s.parent,
                    "supplier": info.supplier,
                    "supplier_name": info.supplier_name or info.supplier,
                    "rate": s.rate,
                    "amount": s.amount,
                })
        lowest = None
        if offers:
            lowest = min([o["rate"] for o in offers])
        result.append({
            "rfq_item": ri.name,
            "label": ri.description or ri.item_name or ri.item_code,
            "qty": ri.qty,
            "uom": ri.uom,
            "lowest": lowest,
            "offers": offers,
        })

    frappe.response["message"] = {"items": result}
    return frappe.response.get("message")


# Server Script: AIG Set Purchase Method API (API: aig_set_purchase_method)
@frappe.whitelist()
def aig_set_purchase_method():
    roles = frappe.get_all("Has Role", filters={"parent": frappe.session.user, "parenttype": "User"}, pluck="role")
    ok = "Procurement and Property Director" in roles or "System Manager" in roles
    if not ok:
        frappe.throw("Only the Procurement and Property Director can change the purchase method.")
    name = frappe.form_dict.get("name")
    method = frappe.form_dict.get("method")
    if not frappe.db.exists("Material Request", name):
        frappe.throw("Material Request not found.")
    total = frappe.db.get_value("Material Request", name, "custom_estimated_total") or 0
    allowed = ["Unlimited Direct Purchase"]
    if total < 20000:
        allowed.append("Direct Purchase")
    elif total <= 750000:
        allowed.append("Proforma")
    else:
        allowed.append("Bulk Tender")
        allowed.append("Limited Bulk Tender")
    if method not in allowed:
        frappe.throw("This method does not fit the estimated amount. Allowed: " + ", ".join(allowed))
    old = frappe.db.get_value("Material Request", name, "custom_purchase_method")
    frappe.db.set_value("Material Request", name, "custom_purchase_method", method)
    frappe.db.set_value("Material Request", name, "custom_method_overridden", 1)
    frappe.get_doc({
        "doctype": "Comment",
        "comment_type": "Info",
        "reference_doctype": "Material Request",
        "reference_name": name,
        "content": "Purchase method changed from " + str(old) + " to " + str(method) + " by " + str(frappe.session.user)
    }).insert(ignore_permissions=True)
    frappe.response["message"] = "OK"
    return frappe.response.get("message")


# Server Script: reject_material_request (API: reject_material_request)
@frappe.whitelist()
def reject_material_request():
    docname = frappe.form_dict.get("docname")
    reason = frappe.form_dict.get("reason")

    doc = frappe.get_doc("Material Request", docname)
    doc.custom_rejection_reason = reason
    doc.custom_rejection_count = (doc.custom_rejection_count or 0) + 1
    doc.workflow_state = "Re Material Issue Request"
    doc.append("custom_approval_history", {
        "user": frappe.session.user,
        "role": ", ".join(frappe.get_all("Has Role", filters={"parent": frappe.session.user}, pluck="role")),
        "action": "Rejected",
        "remarks": reason,
    })
    doc.save(ignore_permissions=True)

    frappe.response["message"] = doc.workflow_state
    return frappe.response.get("message")
