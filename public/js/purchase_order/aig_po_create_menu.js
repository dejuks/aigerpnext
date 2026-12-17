// Client Script: AIG PO Create Menu (Purchase Order)
frappe.ui.form.on("Purchase Order", {
    refresh(frm) {
        const clean_menu = () => {
            // not used yet: hide for everyone
            frm.remove_custom_button("Purchase Receipt", "Create");
            frm.remove_custom_button("Purchase Invoice", "Create");
            frm.remove_custom_button("Payment", "Create");

            // payment order only after the Record Office has accepted the order
            if (frm.doc.workflow_state !== "Approved") {
                frm.remove_custom_button("Payment Request", "Create");
            }
        };
        // ERPNext can add its buttons again after loading, so repeat briefly
        [300, 800, 1500, 2500].forEach(ms => setTimeout(clean_menu, ms));
    }
});
