// Client Script: AIG Payment Request Net Tile (AIG Payment Request)
frappe.ui.form.on("AIG Payment Request", {
  refresh(frm) {
    aig_net_calc(frm);
    [500, 1200, 2000].forEach(ms => setTimeout(() => { aig_net_calc(frm); aig_net_tile(frm); }, ms));
  },
  requested_amount(frm) { aig_net_calc(frm); setTimeout(() => aig_net_tile(frm), 300); },
  vat_amount(frm) { aig_net_calc(frm); setTimeout(() => aig_net_tile(frm), 300); },
  withholding_tax_amount(frm) { aig_net_calc(frm); setTimeout(() => aig_net_tile(frm), 300); }
});

function aig_net_calc(frm) {
  const ded = flt(frm.doc.vat_amount) + flt(frm.doc.withholding_tax_amount);
  const net = flt(frm.doc.requested_amount) - ded;
  // set on screen without marking the form as changed
  frm.doc.total_tax_deduction = ded;
  frm.doc.net_payment_amount = net;
  frm.refresh_field("total_tax_deduction");
  frm.refresh_field("net_payment_amount");
}

function aig_net_tile(frm) {
  $(".aig-net").remove();
  const stats = $(".aig-hero .aig-stats");
  if (!stats.length) { return; }
  const net = flt(frm.doc.requested_amount) - (flt(frm.doc.vat_amount) + flt(frm.doc.withholding_tax_amount));
  stats.append("<div class='aig-stat aig-net' style='background:#eff6ff;border:1px solid #bfdbfe'>"
    + "<small>Net Payment</small><b style='color:#1d4ed8'>" + format_currency(net) + "</b></div>");
}
