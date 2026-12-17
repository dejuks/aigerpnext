// Client Script: Payment Request Client (Payment Request)
// Set this to the exact name of the LAST state of your Payment Request workflow
const FINAL_STATES = ["Payment Ordered"];

frappe.ui.form.on("Payment Request", {
    refresh(frm) {
        if (frm.is_new()) return;

        // Payment Entry must come after the approved Payment Order, so hide the shortcut
        frm.remove_custom_button(__("Create Payment Entry"));

        const finished = frm.doc.docstatus === 1 && FINAL_STATES.includes(frm.doc.workflow_state);
        const allowed = frappe.user.has_role("Purchaser") || frappe.user.has_role("System Manager");
        if (!finished || !allowed || frm.doc.payment_request_type !== "Outward") return;

        frm.add_custom_button(__("Payment Order"), () => {
            // warn if an order already exists for this request
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Payment Order Reference",
                    parent: "Payment Order",
                    filters: { payment_request: frm.doc.name },
                    fields: ["parent"],
                    limit_page_length: 1,
                },
                callback(r) {
                    const create = () => frappe.model.open_mapped_doc({
                        method: "erpnext.accounts.doctype.payment_request.payment_request.make_payment_order",
                        frm: frm,
                    });
                    if (r.message && r.message.length) {
                        frappe.confirm(
                            __("Payment Order {0} already exists for this request. Create another?", [r.message[0].parent]),
                            create
                        );
                    } else {
                        create();
                    }
                },
            });
        }, __("Create"));

        frm.page.set_inner_btn_group_as_primary(__("Create"));
    },
});
