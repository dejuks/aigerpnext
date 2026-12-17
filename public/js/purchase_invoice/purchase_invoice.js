// Client Script: Purchase Invoice (Purchase Invoice)
frappe.ui.form.on("Purchase Invoice", {
    refresh(frm) {
        // Only show for saved, submitted, unpaid Purchase Invoices
        if (
            frm.is_new() ||
            frm.doc.docstatus !== 1 ||
            frm.doc.outstanding_amount <= 0
        ) {
            return;
        }

        // Add AIG Payment Request under the Create menu
        frm.add_custom_button(
            __("AIG Payment Request"),
            function () {
                frappe.new_doc("AIG Payment Request", {
                    supplier: frm.doc.supplier,
                    purchase_invoice: frm.doc.name,
                    company: frm.doc.company,
                    invoice_outstanding_amount: frm.doc.outstanding_amount,
                    requested_amount: frm.doc.outstanding_amount
                });
            },
            __("Create")
        );
    }
});
