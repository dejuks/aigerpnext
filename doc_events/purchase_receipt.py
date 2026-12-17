"""Document event handlers for Purchase Receipt.

Migrated from UI Server Scripts."""

import frappe


# Server Script: AIG Receipt Notice (After Submit on Purchase Receipt)
def aig_receipt_notice(doc, method=None):
    pos = []
    for it in doc.items:
        if it.get("purchase_order") and it.purchase_order not in pos:
            pos.append(it.purchase_order)

    for po_name in pos:
        po = frappe.get_doc("Purchase Order", po_name)

        # fully received when every PO row has received_qty >= qty
        full = True
        for r in frappe.get_all("Purchase Order Item", filters={"parent": po_name}, fields=["qty", "received_qty"]):
            if (r.received_qty or 0) < (r.qty or 0):
                full = False

        if full:
            frappe.db.set_value("Purchase Order", po_name, {
                "custom_received": 1,
                "custom_received_on": frappe.utils.now_datetime(),
                "custom_receipt_ref": doc.name,
            })

        status_text = "fully received" if full else "partially received"
        supplier_label = po.supplier_name or po.supplier

        rows_html = ""
        for it in doc.items:
            if it.get("purchase_order") == po_name:
                rows_html = rows_html + "<tr><td>" + (it.item_name or it.item_code) + "</td><td>" + str(it.qty) + " " + (it.uom or "") + "</td></tr>"

        body = (
            "<p>Dear " + supplier_label + ",</p>"
            "<p>We confirm that the goods under Purchase Order <b>" + po.name + "</b> were " + status_text +
            " by our store on " + frappe.utils.formatdate(doc.posting_date) + ".</p>"
            "<table border='1' cellpadding='6' cellspacing='0'><tr><th>Item</th><th>Quantity</th></tr>" + rows_html + "</table>"
            "<p>Receipt reference: <b>" + doc.name + "</b></p>"
            "<p>Please send your invoice quoting this Purchase Order number.</p>"
            "<p>Adama Investment Group - Procurement</p>"
        )

        try:
            email = frappe.db.get_value("Supplier", po.supplier, "email_id")
            if email:
                frappe.sendmail(
                    recipients=[email],
                    subject="Goods received - " + po.name,
                    message=body,
                    reference_doctype="Purchase Receipt",
                    reference_name=doc.name,
                    attachments=[{"print_format_attachment": 1, "doctype": "Purchase Receipt", "name": doc.name,
                                  "print_format": "Standard", "print_letterhead": 1}],
                )
        except:
            frappe.log_error(title="Receipt notice to supplier failed", message=doc.name)

        try:
            msg = ("Goods for " + po.name + " (" + supplier_label + ") were " + status_text +
                   " by the store. Receipt: " + doc.name +
                   ((". Next step: register the supplier invoice.") if full else ". More deliveries are expected."))
            frappe.get_doc({"doctype": "Notification Log", "for_user": po.owner, "type": "Alert",
                            "subject": msg, "document_type": "Purchase Receipt",
                            "document_name": doc.name}).insert(ignore_permissions=True)
            frappe.sendmail(recipients=[po.owner], subject="Goods received - " + po.name,
                            message="<p>" + msg + "</p>",
                            reference_doctype="Purchase Receipt", reference_name=doc.name)
        except:
            frappe.log_error(title="Receipt notice to purchaser failed", message=doc.name)


# Server Script: Purchase Receipt (Before Validate on Purchase Receipt)
def purchase_receipt(doc, method=None):
    for row in doc.items:
        if row.purchase_order:
            state = frappe.db.get_value("Purchase Order", row.purchase_order, "workflow_state")
            if state not in ("Approved", "Registered"):
                frappe.throw("Purchase Order " + str(row.purchase_order) + " is not Approved yet (state: " + str(state) + ").")
