// Client Script: Payment Order client (Payment Order)
frappe.ui.form.on("Payment Order", {
    refresh(frm) {
        const state = frm.doc.workflow_state || "Draft";

        if (state === "Returned To Purchaser" && frm.doc.rejection_reason) {
            frm.set_intro(__("Rejected: {0}", [frappe.utils.escape_html(frm.doc.rejection_reason)]), "red");
        }

        // Lock content outside the purchaser's editing states
        const editable = frm.is_new() || ["Draft", "Returned To Purchaser"].includes(state);
        ["company", "payment_order_type", "party", "posting_date",
         "company_bank", "company_bank_account", "account", "references"]
            .forEach(f => frm.set_df_property(f, "read_only", editable ? 0 : 1));

        // Hand-off to the next document: Payment Entry request
        if (frm.doc.docstatus === 1 && frappe.user.has_role("Purchaser")) {
            frm.add_custom_button(__("Payment Entry Request"), () => {
                frappe.new_doc("Payment Entry", {
                    payment_type: "Pay",
                    payment_order: frm.doc.name,
                    // prefill party / amount from your Payment Order fields here
                });
            }, __("Create"));
        }
    },

    // Force a reason when rejecting
    before_workflow_action(frm) {
        if (frm.selected_workflow_action !== "Reject") return;
        return new Promise((resolve, reject) => {
            const d = frappe.prompt(
                { fieldname: "reason", label: __("Reason for rejection"),
                  fieldtype: "Small Text", reqd: 1 },
                (v) => frm.set_value("rejection_reason", v.reason).then(resolve),
                __("Reject Payment Order"), __("Reject")
            );
            d.onhide = () => reject();
        });
    },
});
