// Client Script: AIG Purchaser List (Material Request)
frappe.ui.form.on("Material Request", {
    refresh(frm) {
        frappe.call({ method: "aig_get_purchasers" }).then(r => {
            const list = r.message || [];
            // keep the saved value visible even if that user later loses the role
            const current = frm.doc.custom_purchase_assing;
            if (current && !list.includes(current)) list.push(current);
            frm.set_df_property("custom_purchase_assing", "options", [""].concat(list));
        });
    }
});
