// Client Script: AIG Material Request (Material Request)
frappe.ui.form.on("Material Request", {
    refresh(frm) {
        // run after ERPNext has added its Create buttons
        setTimeout(() => {
            const total = frm.doc.custom_estimated_total || 0;
            if (total < 20000) {
                frm.remove_custom_button("Request for Quotation", "Create");
                frm.remove_custom_button("Supplier Quotation", "Create");
            } else {
                frm.remove_custom_button("Purchase Order", "Create");
                frm.remove_custom_button("Supplier Quotation", "Create");
            }
        }, 300);
    }
});
