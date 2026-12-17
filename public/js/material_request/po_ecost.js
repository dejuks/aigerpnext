// Client Script: PO-ECost (Material Request)
(function () {
  const is_purchase = (frm) => frm.doc.material_request_type === "Purchase";

  function fill_defaults(row) {
    if (!row.uom) { row.uom = "Nos"; }
    if (!row.stock_uom) { row.stock_uom = "Nos"; }
    if (!row.conversion_factor) { row.conversion_factor = 1; }
    if (row.custom_item_specification) { row.description = row.custom_item_specification; }
    if (!row.item_name) { row.item_name = (row.description || "").substring(0, 140); }
  }

  function calc_total(frm, mark) {
    if (frm.doc.docstatus === 2) { return 0; }
    let total = 0;
    (frm.doc.items || []).forEach(row => {
      const price = flt(row.rate) || flt(row.custom_estimated_unit_price);
      total += flt(row.qty) * price;
    });
    total = flt(total, 2);
    if (flt(frm.doc.custom_estimated_total) !== total) {
      frm.doc.custom_estimated_total = total;
      frm.refresh_field("custom_estimated_total");
      if (mark) { frm.dirty(); }
    }
    return total;
  }

  function calc_soon(frm) {
    calc_total(frm, true);
    setTimeout(() => calc_total(frm, true), 150);
  }

  function toggle_by_purpose(frm) {
    const purchase = is_purchase(frm);
    frm.toggle_display("custom_estimated_total", true);
    frm.toggle_display(["custom_record_number", "custom_assigned_purchaser"], purchase);
    const grid = frm.fields_dict.items.grid;
    grid.update_docfield_property("custom_item_specification", "hidden", purchase ? 0 : 1);
    grid.update_docfield_property("item_code", "hidden", purchase ? 1 : 0);
    grid.update_docfield_property("item_name", "hidden", purchase ? 1 : 0);
    grid.reset_grid();
  }

  frappe.ui.form.on("Material Request", {
    refresh(frm) { toggle_by_purpose(frm); calc_total(frm); },
    onload_post_render(frm) { calc_total(frm); },
    material_request_type(frm) { toggle_by_purpose(frm); calc_total(frm, true); },
    validate(frm) {
      if (is_purchase(frm)) {
        (frm.doc.items || []).forEach(row => fill_defaults(row));
        frm.refresh_field("items");
      }
      calc_total(frm);
    }
  });

  frappe.ui.form.on("Material Request Item", {
    items_add(frm, cdt, cdn) {
      if (is_purchase(frm)) {
        fill_defaults(locals[cdt][cdn]);
        frm.refresh_field("items");
      }
      calc_soon(frm);
    },
    qty(frm) { calc_soon(frm); },
    rate(frm) { calc_soon(frm); },
    custom_estimated_unit_price(frm) { calc_soon(frm); },
    item_code(frm) { setTimeout(() => calc_soon(frm), 500); },
    items_remove(frm) { calc_soon(frm); }
  });
})();
