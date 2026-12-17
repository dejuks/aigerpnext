// Client Script: AIG Purchase Receipt Invoice Button (Purchase Receipt)
frappe.ui.form.on("Purchase Receipt", {
  refresh(frm) {
    if (frm.doc.docstatus !== 1) return;
    const is_purchaser = frappe.user.has_role("Purchaser") || frappe.user.has_role("AIG Purchaser");
    const is_store = frappe.user.has_role("Store keeper") || frappe.user.has_role("AIG Store Keeper") || frappe.user.has_role("System Manager");
    if (!is_purchaser || is_store) return;

    const label = "Create Invoice from Receipt";
    const apply = () => {
      try { frm.page.get_inner_group_button("Create").hide(); } catch (e) {}
      if (frm.doc.status === "Completed" || frm.doc.status === "Closed") return;
      frm.remove_custom_button(label);
      frm.add_custom_button(label, () => {
        frappe.model.open_mapped_doc({
          method: "erpnext.stock.doctype.purchase_receipt.purchase_receipt.make_purchase_invoice",
          frm: frm
        });
      }).addClass("btn-primary");
    };
    apply();
    [300, 800, 1500, 2500].forEach(ms => setTimeout(apply, ms));
  }
});
