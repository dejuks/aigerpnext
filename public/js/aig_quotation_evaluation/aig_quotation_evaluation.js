// Client Script: AIG_Quotation_Evaluation (AIG Quotation Evaluation)
frappe.ui.form.on("AIG Quotation Evaluation", {
  refresh(frm) {
    if (frm.doc.docstatus === 0 && frm.doc.request_for_quotation) {
      frm.add_custom_button("Fetch Supplier Quotations", () => {
        frappe.call({
          method: "frappe.client.get_list",
          args: {
            doctype: "Supplier Quotation Item",
            parent: "Supplier Quotation",
            fields: ["parent"],
            filters: { request_for_quotation: frm.doc.request_for_quotation, docstatus: 1 },
            limit_page_length: 0
          },
          callback(r) {
            const names = [...new Set((r.message || []).map(d => d.parent))];
            if (!names.length) {
              return frappe.msgprint("No submitted quotations found for this RFQ");
            }
            frappe.call({
              method: "frappe.client.get_list",
              args: {
                doctype: "Supplier Quotation",
                fields: ["name", "supplier", "grand_total", "valid_till"],
                filters: { name: ["in", names] },
                order_by: "grand_total asc",
                limit_page_length: 0
              },
              callback(res) {
                frm.clear_table("quotations");
                (res.message || []).forEach(q => {
                  const row = frm.add_child("quotations");
                  row.supplier_quotation = q.name;
                  row.supplier = q.supplier;
                  row.grand_total = q.grand_total;
                  row.valid_till = q.valid_till;
                });
                frm.refresh_field("quotations");
              }
            });
          }
        });
      });
    }
    if (frm.doc.docstatus === 1 && frm.doc.selected_quotation) {
      frm.add_custom_button("Create Purchase Order", () => {
        frappe.model.open_mapped_doc({
          method: "erpnext.buying.doctype.supplier_quotation.supplier_quotation.make_purchase_order",
          source_name: frm.doc.selected_quotation
        });
      });
    }
  }
});
