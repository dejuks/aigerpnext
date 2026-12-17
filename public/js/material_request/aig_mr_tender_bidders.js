// Client Script: AIG MR Tender Bidders (Material Request)
frappe.ui.form.on("Material Request", {
  refresh(frm) {
    aig_tender_ui(frm);
    [200, 600, 1200, 2500, 4000].forEach(ms => setTimeout(() => aig_tender_ui(frm), ms));
    if (frm.__aig_obs) { frm.__aig_obs.disconnect(); }
    if (aig_is_tender(frm) && window.MutationObserver) {
      frm.__aig_obs = new MutationObserver(() => aig_tender_hide(frm));
      frm.__aig_obs.observe(frm.page.wrapper[0], { childList: true, subtree: true });
      setTimeout(() => { if (frm.__aig_obs) { frm.__aig_obs.disconnect(); } }, 6000);
    }
  }
});

function aig_is_tender(frm) {
  if (frm.doc.docstatus !== 1 || frm.doc.material_request_type !== "Purchase") { return false; }
  const m = frm.doc.custom_purchase_method;
  if (m !== "Bulk Tender" && m !== "Limited Bulk Tender") { return false; }
  const roles = ["Purchaser", "AIG Purchaser", "Procurement and Property Director", "System Manager"];
  return roles.some(r => frappe.user.has_role(r));
}

function aig_tender_hide(frm) {
  frm.remove_custom_button("Create Request for Quotation");
  frm.remove_custom_button("Request for Quotation", "Create");
  const p = frm.page.btn_primary;
  if (p && p.length && /request for quotation/i.test(p.text())) { frm.page.clear_primary_action(); }
  $(frm.page.wrapper).find(".page-actions button, .page-actions a").each(function () {
    const t = $(this).text();
    if (/request for quotation/i.test(t) && !/bidder/i.test(t)) { $(this).hide(); }
  });
}

function aig_tender_ui(frm) {
  if (!aig_is_tender(frm)) { return; }
  aig_tender_hide(frm);
  if (frm.custom_buttons && frm.custom_buttons["Register Bidder"]) { return; }
  frm.add_custom_button(__("Register Bidder"), () => {
    frappe.new_doc("AIG Tender Bidder", { material_request: frm.doc.name });
  }).addClass("btn-primary");
  frm.add_custom_button(__("View Bidders"), () => {
    frappe.route_options = { material_request: frm.doc.name };
    frappe.set_route("List", "AIG Tender Bidder");
  });
  frappe.db.count("AIG Tender Bidder", { material_request: frm.doc.name }).then(n => {
    frm.dashboard.add_indicator(__("Bidders: {0}", [n]), n ? "blue" : "orange");
  }).catch(() => {});
}
