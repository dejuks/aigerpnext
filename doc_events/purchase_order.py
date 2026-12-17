"""Document event handlers for Purchase Order.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG PO Block Unapproved Items (Before Submit on Purchase Order)
def aig_po_block_unapproved_items(doc, method=None):
    for it in doc.items:
        st = frappe.db.get_value("Item", it.item_code, "custom_approval_status")
        if st == "Pending Approval" or st == "Rejected":
            frappe.throw("Item " + str(it.item_code) + " is " + st + ". An Item Manager must approve it before this Purchase Order can be submitted.")


# Server Script: AIG PO Committee Head From Request (Before Save on Purchase Order)
def aig_po_committee_head_from_request(doc, method=None):
    CT = "custom_committee_approvals"
    CM = "member"
    CD = "decision"
    HC = "Approval Log"
    HU = "user"
    ROLE = "Enterprise Head"
    rows = doc.get(CT) or []
    if rows:
        untouched = True
        for r in rows:
            if (r.get(CD) or "Pending") != "Pending":
                untouched = False
        if untouched:
            mr = ""
            for it in doc.items:
                if not mr and it.get("material_request"):
                    mr = it.get("material_request")
            if mr:
                head = ""
                for h in frappe.get_all(HC, filters={"parent": mr, "parenttype": "Material Request"}, fields=[HU], order_by="idx asc"):
                    u = h.get(HU)
                    if not head and u and frappe.db.exists("Has Role", {"parent": u, "parenttype": "User", "role": ROLE}):
                        head = u
                if head:
                    already = False
                    for r in rows:
                        if r.get(CM) == head:
                            already = True
                    if not already:
                        for r in rows:
                            m = r.get(CM)
                            if m and frappe.db.exists("Has Role", {"parent": m, "parenttype": "User", "role": ROLE}):
                                r.set(CM, head)
                                break


# Server Script: AIG PO Default Warehouse (Before Validate on Purchase Order)
def aig_po_default_warehouse(doc, method=None):
    comp = doc.company
    fallback = ""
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
    sw = doc.get("set_warehouse")
    if sw and frappe.db.get_value("Warehouse", sw, "company") != comp:
        doc.set_warehouse = ""
    for row in doc.items:
        if row.item_code and frappe.db.get_value("Item", row.item_code, "is_stock_item"):
            cur = row.warehouse
            ok = bool(cur) and frappe.db.get_value("Warehouse", cur, "company") == comp
            if not ok:
                pick = ""
                for d in frappe.get_all("Item Default", filters={"parent": row.item_code}, fields=["default_warehouse"], order_by="idx asc"):
                    if not pick and d.default_warehouse and frappe.db.get_value("Warehouse", d.default_warehouse, "company") == comp:
                        pick = d.default_warehouse
                if not pick:
                    for b in frappe.get_all("Bin", filters={"item_code": row.item_code}, fields=["warehouse", "actual_qty"], order_by="actual_qty desc"):
                        if not pick and frappe.db.get_value("Warehouse", b.warehouse, "company") == comp:
                            pick = b.warehouse
                row.warehouse = pick or fallback


# Server Script: AIG PO Lowest Quotation Rule (Before Save on Purchase Order)
def aig_po_lowest_quotation_rule(doc, method=None):
    # aig-direct-exempt
    aig_m = doc.get("custom_procurement_method") or ""
    if not aig_m:
        for aig_it in doc.items:
            if not aig_m and aig_it.material_request:
                aig_m = frappe.db.get_value("Material Request", aig_it.material_request, "custom_purchase_method") or ""
        if aig_m:
            doc.custom_procurement_method = aig_m
    if aig_m not in ("Direct Purchase", "Unlimited Direct Purchase"):
        # purchases from 20,000 to 750,000: must be ordered from one of at least 3 quotations (purchaser chooses manually)
        mr_names = []
        for row in doc.items:
            if row.material_request and row.material_request not in mr_names:
                mr_names.append(row.material_request)

        estimate = 0
        for mr in mr_names:
            estimate += frappe.db.get_value("Material Request", mr, "custom_estimated_total") or 0

        if 20000 <= estimate <= 750000:
            sq_name = doc.items[0].supplier_quotation if doc.items else None
            if not sq_name:
                frappe.throw("This purchase must be ordered from a Supplier Quotation. Use Select Winning Quotation on the Request for Quotation.")

            rfq = frappe.db.get_value("Supplier Quotation Item", {"parent": sq_name}, "request_for_quotation")
            if not rfq:
                frappe.throw("This Supplier Quotation is not linked to a Request for Quotation.")

            sq_names = frappe.get_all(
                "Supplier Quotation Item",
                filters={"request_for_quotation": rfq, "docstatus": 1},
                pluck="parent",
            )
            quotes = frappe.get_all(
                "Supplier Quotation",
                filters={"name": ["in", sq_names], "docstatus": 1},
                fields=["name", "supplier", "base_net_total"],
            )

            if len(quotes) < 3:
                frappe.throw(f"{rfq} has only {len(quotes)} submitted Supplier Quotation(s). At least 3 are needed.")


# Server Script: AIG PO Minutes File Access After Save (After Save on Purchase Order)
def aig_po_minutes_file_access_after_save(doc, method=None):
    url = doc.custom_committee_minutes
    if url:
        if not frappe.db.exists("File", {"file_url": url, "attached_to_doctype": "Purchase Order", "attached_to_name": doc.name}):
            src = frappe.get_all("File", filters={"file_url": url}, fields=["file_name", "is_private"], limit=1)
            if src:
                frappe.get_doc({"doctype": "File", "file_url": url, "file_name": src[0].file_name,
                                "is_private": src[0].is_private, "attached_to_doctype": "Purchase Order",
                                "attached_to_name": doc.name}).insert()


# Server Script: AIG PO Minutes File Access After Save (Submitted Document) (After Save (Submitted Document) on Purchase Order)
def aig_po_minutes_file_access_after_save_submitted_document(doc, method=None):
    url = doc.custom_committee_minutes
    if url:
        if not frappe.db.exists("File", {"file_url": url, "attached_to_doctype": "Purchase Order", "attached_to_name": doc.name}):
            src = frappe.get_all("File", filters={"file_url": url}, fields=["file_name", "is_private"], limit=1)
            if src:
                frappe.get_doc({"doctype": "File", "file_url": url, "file_name": src[0].file_name,
                                "is_private": src[0].is_private, "attached_to_doctype": "Purchase Order",
                                "attached_to_name": doc.name}).insert()


# Server Script: AIG PO Minutes From RFQ Before Save (Before Save on Purchase Order)
def aig_po_minutes_from_rfq_before_save(doc, method=None):
    if not doc.custom_committee_minutes:
        rfqs = []
        for it in doc.items:
            r = it.get("request_for_quotation")
            if r and r not in rfqs:
                rfqs.append(r)
            sq = it.get("supplier_quotation")
            if sq:
                for r2 in frappe.get_all("Supplier Quotation Item", filters={"parent": sq}, pluck="request_for_quotation"):
                    if r2 and r2 not in rfqs:
                        rfqs.append(r2)
            mr = it.get("material_request")
            if mr:
                for r3 in frappe.get_all("Request for Quotation Item", filters={"material_request": mr}, pluck="parent"):
                    if r3 and r3 not in rfqs:
                        rfqs.append(r3)
        pick = ""
        fallback = ""
        for r in rfqs:
            files = frappe.get_all("File", filters={"attached_to_doctype": "Request for Quotation", "attached_to_name": r}, fields=["file_name", "file_url"], order_by="creation desc")
            for f in files:
                if not pick and "minute" in (f.file_name or "").lower():
                    pick = f.file_url
                if not fallback:
                    fallback = f.file_url
        if pick or fallback:
            doc.custom_committee_minutes = pick or fallback


# Server Script: AIG PO Minutes From RFQ Before Save (Submitted Document) (Before Save (Submitted Document) on Purchase Order)
def aig_po_minutes_from_rfq_before_save_submitted_document(doc, method=None):
    if not doc.custom_committee_minutes:
        rfqs = []
        for it in doc.items:
            r = it.get("request_for_quotation")
            if r and r not in rfqs:
                rfqs.append(r)
            sq = it.get("supplier_quotation")
            if sq:
                for r2 in frappe.get_all("Supplier Quotation Item", filters={"parent": sq}, pluck="request_for_quotation"):
                    if r2 and r2 not in rfqs:
                        rfqs.append(r2)
            mr = it.get("material_request")
            if mr:
                for r3 in frappe.get_all("Request for Quotation Item", filters={"material_request": mr}, pluck="parent"):
                    if r3 and r3 not in rfqs:
                        rfqs.append(r3)
        pick = ""
        fallback = ""
        for r in rfqs:
            files = frappe.get_all("File", filters={"attached_to_doctype": "Request for Quotation", "attached_to_name": r}, fields=["file_name", "file_url"], order_by="creation desc")
            for f in files:
                if not pick and "minute" in (f.file_name or "").lower():
                    pick = f.file_url
                if not fallback:
                    fallback = f.file_url
        if pick or fallback:
            doc.custom_committee_minutes = pick or fallback


# Server Script: AIG PO Minutes Lock Before Save (Before Save on Purchase Order)
def aig_po_minutes_lock_before_save(doc, method=None):
    if doc.name and frappe.db.exists("Purchase Order", doc.name):
        old_min = frappe.db.get_value("Purchase Order", doc.name, "custom_committee_minutes") or ""
        old_state = frappe.db.get_value("Purchase Order", doc.name, "workflow_state") or ""
        new_min = doc.custom_committee_minutes or ""
        locked = False
        if "CEO" in old_state:
            locked = True
        if old_state == "Approved" or old_state == "Registered" or old_state == "Rejected":
            locked = True
        is_admin = frappe.db.exists("Has Role", {"parent": frappe.session.user, "role": "System Manager", "parenttype": "User"})
        if locked and not is_admin and new_min != old_min:
            frappe.throw("The committee minutes can only be viewed or downloaded at this stage.")


# Server Script: AIG PO Minutes Lock Before Save (Submitted Document) (Before Save (Submitted Document) on Purchase Order)
def aig_po_minutes_lock_before_save_submitted_document(doc, method=None):
    if doc.name and frappe.db.exists("Purchase Order", doc.name):
        old_min = frappe.db.get_value("Purchase Order", doc.name, "custom_committee_minutes") or ""
        old_state = frappe.db.get_value("Purchase Order", doc.name, "workflow_state") or ""
        new_min = doc.custom_committee_minutes or ""
        locked = False
        if "CEO" in old_state:
            locked = True
        if old_state == "Approved" or old_state == "Registered" or old_state == "Rejected":
            locked = True
        is_admin = frappe.db.exists("Has Role", {"parent": frappe.session.user, "role": "System Manager", "parenttype": "User"})
        if locked and not is_admin and new_min != old_min:
            frappe.throw("The committee minutes can only be viewed or downloaded at this stage.")


# Server Script: AIG PO Vote Time Before Save (Before Save on Purchase Order)
def aig_po_vote_time_before_save(doc, method=None):
    rows = doc.get("custom_committee_approvals") or []
    for r in rows:
        if r.decision == "Approved" or r.decision == "Rejected":
            if not r.voted_on:
                r.voted_on = frappe.utils.now()


# Server Script: AIG PO Vote Time Before Save (Submitted Document) (Before Save (Submitted Document) on Purchase Order)
def aig_po_vote_time_before_save_submitted_document(doc, method=None):
    rows = doc.get("custom_committee_approvals") or []
    for r in rows:
        if r.decision == "Approved" or r.decision == "Rejected":
            if not r.voted_on:
                r.voted_on = frappe.utils.now()


# Server Script: Assigning Purchaser Committee (Before Save on Purchase Order)
def assigning_purchaser_committee(doc, method=None):
    # Methods that need the 3-member committee. Must match your dropdown values exactly.
    COMMITTEE_METHODS = ["Proforma", "Bulk Tender", "Limited Bulk Tender", "Restricted Tender", "Open Tender"]

    rows = doc.get("custom_committee_approvals") or []
    me = frappe.session.user
    old = doc.get_doc_before_save()
    method = doc.get("custom_procurement_method")

    if not old or doc.get("workflow_state") in (None, "", "Draft"):
        # New PO, or revised back to Draft: everyone starts as Pending
        if method in COMMITTEE_METHODS and not rows:
            members = frappe.get_all(
                "Has Role",
                filters={"role": "Tender Committee", "parenttype": "User"},
                pluck="parent",
            )
            for m in members:
                if m == "Administrator":
                    continue
                if frappe.db.get_value("User", m, "enabled"):
                    doc.append("custom_committee_approvals", {"member": m, "decision": "Pending"})
        else:
            for r in rows:
                r.decision = "Pending"
                r.decided_on = None
    else:
        before = {}
        for r in (old.get("custom_committee_approvals") or []):
            before[r.name] = r.decision

        if len(rows) != len(before):
            frappe.throw("The committee members cannot be added or removed after submission.")

        for r in rows:
            prev = before.get(r.name)
            if prev is None:
                r.decision = "Pending"
            elif prev != r.decision:
                if r.member != me and me != "Administrator":
                    frappe.throw("Only " + str(r.member) + " can change their own decision.")
                if r.decision == "Rejected" and not (r.get("remarks") or "").strip():
                    frappe.throw("Please write a reason in Narration when rejecting.")
                r.decided_on = frappe.utils.now_datetime()

    # Vote counts used by the workflow conditions (the workflow cannot use len())
    approved = 0
    rejected = 0
    for r in doc.get("custom_committee_approvals") or []:
        if r.decision == "Approved":
            approved = approved + 1
        elif r.decision == "Rejected":
            rejected = rejected + 1
    doc.custom_approved_count = approved
    doc.custom_rejected_count = rejected
