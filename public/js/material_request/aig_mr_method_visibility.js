// Client Script: AIG MR Method Visibility (Material Request)
(function () {
  function method_for(frm) {
    let t = 0;
    (frm.doc.items || []).forEach(r => {
      t += flt(r.qty) * (flt(r.rate) || flt(r.custom_estimated_unit_price));
    });
    if (frm.doc["custom_allow_unlimited_direct_purchase"]) { return "Unlimited Direct Purchase"; }
    if (t < 20000) { return "Direct Purchase"; }
    if (t <= 750000) { return "Proforma"; }
    return "Bulk Tender";
  }

  function apply(frm) {
    const purchase = frm.doc.material_request_type === "Purchase";
    frm.toggle_display("custom_purchase_method", purchase);
    if (purchase && frm.doc.docstatus === 0 && !frm.doc.custom_method_overridden) {
      const m = method_for(frm);
      if (frm.doc.custom_purchase_method !== m) {
        frm.doc.custom_purchase_method = m;
        frm.refresh_field("custom_purchase_method");
      }
    }
  }

  function apply_soon(frm) {
    apply(frm);
    setTimeout(() => apply(frm), 300);
    setTimeout(() => apply(frm), 1200);
  }

  frappe.ui.form.on("Material Request", {
    refresh(frm) { apply_soon(frm); },
    onload_post_render(frm) { apply_soon(frm); },
    material_request_type(frm) { apply_soon(frm); },
    "custom_allow_unlimited_direct_purchase"(frm) { apply_soon(frm); }
  });

  frappe.ui.form.on("Material Request Item", {
    items_add(frm) { apply_soon(frm); },
    qty(frm) { apply_soon(frm); },
    rate(frm) { apply_soon(frm); },
    custom_estimated_unit_price(frm) { apply_soon(frm); },
    items_remove(frm) { apply_soon(frm); }
  });
})();
