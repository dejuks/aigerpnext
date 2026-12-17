// Client Script: Committee Approval (Purchase Order)
const CT = "custom_committee_approvals";
const VOTING_STATE = "Pending Tender Committee";

frappe.ui.form.on("Purchase Order", {
    refresh(frm) {
        aig_setup_grid(frm);
        aig_vote_buttons(frm);
    },
    [CT + "_add"](frm, cdt, cdn) {
        frappe.model.set_value(cdt, cdn, "decision", "Pending");
    }
});

function aig_setup_grid(frm) {
    const field = frm.fields_dict[CT];
    if (!field || !field.grid) return;
    const grid = field.grid;
    const in_draft = frm.is_new() || !frm.doc.workflow_state || frm.doc.workflow_state === "Draft";

    // members are added or removed only while the PO is a Draft
    grid.cannot_add_rows = !in_draft;
    grid.cannot_delete_rows = !in_draft;

    // votes are cast only with the Committee buttons, never by typing in the table
    ["decision", "remarks", "decided_on"].forEach(f => {
        if (frappe.meta.has_field(grid.doctype, f)) {
            grid.update_docfield_property(f, "read_only", 1);
        }
    });
    frm.refresh_field(CT);
}

function aig_vote_buttons(frm) {
    if (frm.is_new() || frm.doc.docstatus !== 0 || frm.doc.workflow_state !== VOTING_STATE) return;

    const mine = (frm.doc[CT] || []).find(r => r.member === frappe.session.user);
    if (!mine) return;

    if (mine.decision !== "Pending") {
        frm.dashboard.set_headline(__("Your decision: {0}", [mine.decision]));
        return;
    }

    const vote = (decision) => {
        const d = new frappe.ui.Dialog({
            title: __("{0} - confirm your decision", [decision]),
            fields: [{
                fieldname: "remarks", fieldtype: "Small Text", label: "Narration",
                reqd: decision === "Rejected" ? 1 : 0,
                description: decision === "Rejected" ? "A reason is required when rejecting." : ""
            }],
            primary_action_label: __(decision),
            primary_action(v) {
                d.hide();
                frappe.call({
                    method: "aig_cast_vote",
                    args: { po: frm.doc.name, decision: decision, remarks: v.remarks || "" },
                    freeze: true,
                    callback() { frm.reload_doc(); }
                });
            }
        });
        d.show();
    };

    frm.add_custom_button(__("Approve (my vote)"), () => vote("Approved"), __("Committee"));
    frm.add_custom_button(__("Reject (my vote)"), () => vote("Rejected"), __("Committee"));
}
