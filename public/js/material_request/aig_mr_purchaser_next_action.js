// Client Script: AIG MR Purchaser Next Action (Material Request)
frappe.ui.form.on("Material Request", {
  refresh(frm) {
    if (frm.doc.docstatus !== 1 || frm.doc.material_request_type !== "Purchase") return;
    if (!(frappe.user.has_role("Purchaser") || frappe.user.has_role("AIG Purchaser"))) return;
    if (frm.doc.workflow_state !== "Purchaser Assigned") return;
    const m = frm.doc.custom_purchase_method;
    const direct = (m === "Direct Purchase" || m === "Unlimited Direct Purchase");
    const label = direct ? "Create Purchase Order" : "Create Request for Quotation";

    const action = () => {
      if (!direct) {
        frappe.model.open_mapped_doc({
          method: "erpnext.stock.doctype.material_request.material_request.make_request_for_quotation",
          frm: frm
        });
        return;
      }
      frappe.call({
        method: "aig_po_from_mr",
        args: { name: frm.doc.name },
        callback(r) {
          if (!r.message) return;
          const nd = frappe.model.get_new_doc("Purchase Order");
          Object.keys(r.message.header).forEach(k => { nd[k] = r.message.header[k]; });
          r.message.items.forEach(it => {
            const row = frappe.model.add_child(nd, "items");
            Object.keys(it).forEach(k => { row[k] = it[k]; });
          });
          frappe.set_route("Form", "Purchase Order", nd.name);
        }
      });
    };

    const add = () => {
      frm.remove_custom_button(label);
      frm.add_custom_button(label, action).addClass("btn-primary");
    };
    add();
    [300, 800, 1500, 2500].forEach(ms => setTimeout(add, ms));
  }
});
