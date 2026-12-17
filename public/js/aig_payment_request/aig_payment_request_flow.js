// Client Script: AIG Payment Request Flow (AIG Payment Request)
frappe.ui.form.on("AIG Payment Request", {
  refresh(frm) {
    aig_pr_info(frm);
    [500, 1400].forEach(ms => setTimeout(() => aig_pr_info(frm), ms));
  },
  purchase_invoice(frm) { setTimeout(() => aig_pr_info(frm), 600); },
  requested_amount(frm) { setTimeout(() => aig_pr_info(frm), 300); }
});

function aig_pr_info(frm) {
  frappe.call({
    method: "aig_pr_info",
    args: { invoice: frm.doc.purchase_invoice || "" },
    callback: function (r) {
      const d = r.message || {};
      if (frm.is_new() && d.employee) {
        if (!frm.doc.requested_by && frm.fields_dict.requested_by) {
          frm.doc.requested_by = d.employee_name || d.employee;
          frm.refresh_field("requested_by");
        }
        if (!frm.doc.department && d.department && frm.fields_dict.department) {
          frm.doc.department = d.department;
          frm.refresh_field("department");
        }
      }
      $(".aig-flow").remove();
      const hero = $(".aig-hero");
      if (!hero.length || !(d.flow || []).length) { return; }
      let html = "<div class='aig-flow' style='margin-top:14px;display:flex;flex-wrap:wrap;gap:8px;align-items:center'>";
      d.flow.forEach((s, i) => {
        html += "<div style='background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:6px 12px;min-width:150px'>"
          + "<div style='font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:#64748b'>" + frappe.utils.escape_html(s.step) + "</div>"
          + "<div style='font-size:13px;font-weight:600;color:#0f172a'>" + frappe.utils.escape_html(s.who) + "</div></div>";
        if (i < d.flow.length - 1) { html += "<span style='color:#94a3b8;font-size:18px'>&rarr;</span>"; }
      });
      html += "</div>";
      hero.append(html);
    }
  });
}
