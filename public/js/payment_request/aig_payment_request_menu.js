// Client Script: AIG Payment Request Menu (Payment Request)
frappe.ui.form.on("Payment Request", {
    refresh(frm) {
        const clean_menu = () => {
            // the bank-transfer document is not used
            frm.remove_custom_button("Payment Order", "Create");

            // only finance records the actual payment
            if (!frappe.user.has_role("Accounts User") && frappe.session.user !== "Administrator") {
                frm.page.get_inner_group_button("Create").hide();
            }
        };
        [300, 800, 1500, 2500].forEach(ms => setTimeout(clean_menu, ms));
    }
});
