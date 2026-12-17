// Client Script: AIG PO From Request (Purchase Order)
frappe.ui.form.on("Purchase Order", {
    onload_post_render(frm) {
        if (!frm.is_new()) return;
        // let ERPNext finish its own price lookups first
        setTimeout(() => aig_fill_from_request(frm), 1500);
    }
});

function aig_fill_from_request(frm) {
    // Only rows that came straight from a Material Request.
    // Rows created from a Supplier Quotation keep the supplier's quoted price.
    const rows = (frm.doc.items || []).filter(r =>
        r.material_request_item && !r.supplier_quotation && !r.supplier_quotation_item);
    if (!rows.length) return;

    Promise.all(rows.map(row =>
        frappe.call({
            method: "frappe.client.get_value",
            args: {
                doctype: "Material Request Item",
                parent: "Material Request",
                filters: { name: row.material_request_item },
                fieldname: "custom_estimated_unit_price"
            }
        }).then(r => ({ row, price: (r.message || {}).custom_estimated_unit_price || 0 }))
    )).then(results => {
        const total = results.reduce((s, x) => s + x.price * (x.row.qty || 0), 0);

        // small purchase: the purchaser buys directly
        if (total < 20000 && !frm.doc.supplier) {
            frm.set_value("supplier", "Direct Purchase");
        }

        // set the rates after the supplier has loaded
        setTimeout(() => {
            results.forEach(({ row, price }) => {
                if (!price) return;
                frappe.model.set_value(row.doctype, row.name, "price_list_rate", price);
                frappe.model.set_value(row.doctype, row.name, "rate", price);
            });
        }, 1000);
    });
}
