// Client Script: AIG Hide Create for Director (Material Request)
frappe.ui.form.on("Material Request", {
    refresh(frm) {
        const is_director = frappe.user.has_role("Procurement and Property Director");
        const is_admin = frappe.session.user === "Administrator";
        if (!is_director || is_admin) return;

        // ERPNext can add its buttons again after the form loads,
        // so hide the Create menu several times over the first two seconds
        const hide_create = () => frm.page.get_inner_group_button("Create").hide();
        [0, 300, 800, 1500, 2500].forEach(ms => setTimeout(hide_create, ms));
    }
});
