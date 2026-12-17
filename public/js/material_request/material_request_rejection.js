// Client Script: Material Request Rejection (Material Request)
frappe.ui.form.on('Material Request', {
    refresh(frm) {
        const reject_map = {
            "Pending to Department Head": "AIG Department Head",
            "Pending to Enterprise Head": "Enterprise Head",
            "Pending Property & Procurement Admin": "AIG Property & Procurement Admin"
        };
        const role = reject_map[frm.doc.workflow_state];
        if (role && frappe.user.has_role(role)) {
            setTimeout(() => {
                frm.page.wrapper.find('.page-actions .btn, .page-actions .dropdown-item, .custom-actions .btn')
                    .filter(function () {
                        return $(this).text().trim() === "Reject";
                    })
                    .off('click')
                    .on('click', function (e) {
                        e.preventDefault();
                        e.stopImmediatePropagation();
                        prompt_and_reject(frm);
                        return false;
                    });
            }, 300);
        }
    }
});

function prompt_and_reject(frm) {
    let dialog = new frappe.ui.Dialog({
        title: "Reason for Rejection",
        fields: [
            { fieldname: "reason", label: "Rejection Reason", fieldtype: "Small Text", reqd: 1 }
        ],
        primary_action_label: "Submit Rejection",
        primary_action(values) {
            let reason = (values.reason || "").trim();
            if (!reason) {
                frappe.msgprint("Please fill rejection message to reject.");
                return;
            }
            frappe.call({
                method: "reject_material_request",
                args: { docname: frm.doc.name, reason: reason },
                callback: () => {
                    dialog.hide();
                    frm.reload_doc();
                }
            });
        }
    });
    dialog.show();
}

frappe.ui.form.on('Material Request Item', {
    project: function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (row.project && !frm.doc.custom_project) {
            frm.set_value('custom_project', row.project);
        }
    }
});
