// Client Script: AIG Bulk Tender Buttons (Bulk Tender)
frappe.ui.form.on("Bulk Tender", {
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || !frm.doc.awarded_supplier) return;
        frm.add_custom_button("Create Purchase Order", () => {
            frappe.new_doc("Purchase Order", {
                supplier: frm.doc.awarded_supplier,
                custom_bulk_tender: frm.doc.name
            });
        });
    }
});
