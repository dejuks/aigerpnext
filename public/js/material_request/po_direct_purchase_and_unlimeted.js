// Client Script: PO Direct purchase and unlimeted (Material Request)
frappe.ui.form.on("Material Request", {
  refresh(frm) {
    setTimeout(() => {
      const d = frm.doc;
      const allowed = d.custom_allow_unlimited_direct || d.custom_allow_unlimited_direct_purchase;

      if (d.workflow_state !== "Purchaser Assigned") return;
      if (!allowed) return;

      frm.add_custom_button("Unlimited Direct Purchase", () => {
        frappe.call({
          method: "erpnext.stock.doctype.material_request.material_request.make_purchase_order",
          args: { source_name: d.name },
          callback(r) {
            const doc = frappe.model.sync(r.message)[0];
            doc.custom_procurement_method = "Unlimited Direct Purchase";
            doc.custom_purchase_source = d.custom_purchase_source;
            doc.custom_justification = d.custom_justification;
            frappe.set_route("Form", doc.doctype, doc.name);
          },
        });
      }, "Create");
    }, 800);
  },
});
