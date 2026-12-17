// Client Script: AIG Payment Request Purpose Visible (AIG Payment Request)
frappe.ui.form.on("AIG Payment Request", {
  refresh(frm) {
    const go = () => {
      const fd = frm.fields_dict["payment_purpose"];
      if (!fd) { return; }
      frm.set_df_property("payment_purpose", "hidden", 0);
      frm.set_df_property("payment_purpose", "read_only", 0);
      frm.toggle_display("payment_purpose", true);
      const w = $(fd.wrapper);
      w.show();
      w.closest(".form-column").show();
      const sec = w.closest(".form-section");
      sec.show().removeClass("hide-control");
      sec.find(".section-body").show();
    };
    go();
    [200, 800, 1800].forEach(ms => setTimeout(go, ms));
  },
  purchase_invoice(frm) {
    if (frm.doc.purchase_invoice && !frm.doc["payment_purpose"]) { aig_fill_purpose(frm, true); }
  },
  validate(frm) {
    aig_fill_purpose(frm, false);
  }
});

function aig_fill_purpose(frm, use_set_value) {
  const fd = frm.fields_dict["payment_purpose"];
  if (!fd || frm.doc["payment_purpose"]) { return; }
  let val = "";
  const ft = fd.df.fieldtype;
  if (ft === "Select") {
    const opts = (fd.df.options || "").split(String.fromCharCode(10)).filter(o => o);
    val = opts.length ? opts[0] : "";
  } else if (ft === "Link") {
    val = "";
  } else {
    val = frm.doc.purchase_invoice ? ("Payment for invoice " + frm.doc.purchase_invoice) : "Supplier payment";
  }
  if (!val) { return; }
  if (use_set_value) { frm.set_value("payment_purpose", val); }
  else { frm.doc["payment_purpose"] = val; frm.refresh_field("payment_purpose"); }
}
