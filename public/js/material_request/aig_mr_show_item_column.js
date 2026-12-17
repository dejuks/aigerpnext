// Client Script: AIG MR Show Item Column (Material Request)
frappe.ui.form.on("Material Request", {
  onload(frm) { aig_show_item_col(frm); },
  refresh(frm) {
    aig_show_item_col(frm);
    [400, 1200].forEach(ms => setTimeout(() => aig_show_item_col(frm), ms));
  }
});

function aig_show_item_col(frm) {
  const g = frm.fields_dict.items && frm.fields_dict.items.grid;
  if (!g) { return; }
  try {
    const has = () => (g.visible_columns || []).some(c => c[0] && c[0].fieldname === "item_code");
    if (has()) { return; }
    g.update_docfield_property("item_code", "hidden", 0);
    g.update_docfield_property("item_code", "in_list_view", 1);
    g.update_docfield_property("item_code", "reqd", 1);
    g.update_docfield_property("item_code", "columns", 3);
    g.update_docfield_property("item_code", "label", "Item (from master)");
    g.update_docfield_property("rate", "in_list_view", 0);
    g.user_defined_columns = [];
    if (g.reset_grid) { g.reset_grid(); } else { g.visible_columns = []; g.refresh(); }
  } catch (e) { console.log("item column", e); }
}
