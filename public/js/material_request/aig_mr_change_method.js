// Client Script: AIG MR Change Method (Material Request)
frappe.ui.form.on("Material Request", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.docstatus === 2) return;
    if (frm.doc.material_request_type !== "Purchase") return;
    if (!(frappe.user.has_role("Procurement and Property Director") || frappe.user.has_role("System Manager"))) return;

    const choices = () => {
      const t = flt(frm.doc.custom_estimated_total);
      const o = [];
      if (t < 20000) { o.push("Direct Purchase"); }
      else if (t <= 750000) { o.push("Proforma"); }
      else { o.push("Bulk Tender"); o.push("Limited Bulk Tender"); }
      o.push("Unlimited Direct Purchase");
      return o;
    };

    const open_dialog = () => {
      const opts = choices();
      const d = new frappe.ui.Dialog({
        title: __("Change Purchase Method"),
        fields: [
          { fieldtype: "HTML", fieldname: "info",
            options: "<p class='text-muted'>Estimated total: " + format_currency(frm.doc.custom_estimated_total) + "</p>" },
          { fieldname: "method", fieldtype: "Select", label: "Purchase Method", reqd: 1,
            options: opts.join("\n"),
            default: opts.includes(frm.doc.custom_purchase_method) ? frm.doc.custom_purchase_method : opts[0] }
        ],
        primary_action_label: __("Change"),
        primary_action(v) {
          frappe.call({
            method: "aig_set_purchase_method",
            args: { name: frm.doc.name, method: v.method },
            callback() { d.hide(); frm.reload_doc(); }
          });
        }
      });
      d.show();
    };

    frm.add_custom_button(__("Change Purchase Method"), open_dialog);

    const activate = () => {
      const f = frm.fields_dict.custom_purchase_method;
      if (!f) return;
      const $v = f.$wrapper.find(".control-value, .like-disabled-input");
      $v.css({ cursor: "pointer", background: "var(--control-bg, #fff)", border: "1px solid var(--primary, #2490ef)" })
        .attr("title", __("Click to change the purchase method"));
      $v.off("click.aigpm").on("click.aigpm", open_dialog);
    };
    activate();
    [300, 800, 1500].forEach(ms => setTimeout(activate, ms));
  }
});
