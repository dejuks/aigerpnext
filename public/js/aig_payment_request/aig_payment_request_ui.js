// Client Script: AIG Payment Request UI (AIG Payment Request)
(function () {
  const DT = "AIG Payment Request";
  const FINANCE = ["finance_verification_section", "finance_verification_checklist_section",
                   "budget__account_check_section", "finance_review_section", "bank_signatory_section"];

  const CSS = `
  .aig-pr .form-page { max-width: 1100px; margin: 0 auto; }
  .aig-pr .form-layout { padding: 0 6px 30px; }
  .aig-pr .form-section, .aig-pr .form-dashboard-section { background: var(--card-bg, #fff) !important; border: 1px solid #e2e8f0 !important; border-radius: 14px !important; box-shadow: 0 1px 3px rgba(15,23,42,.06); margin: 0 0 16px 0 !important; padding: 18px 22px 8px !important; }
  .aig-pr .form-section .section-head { font-size: 14px; font-weight: 700; color: #1e40af; padding: 0 0 0 12px; margin: 0 0 16px 0; border-left: 4px solid #2563eb; border-bottom: none !important; }
  .aig-pr .control-label { font-weight: 600; color: #475569; font-size: 12px; text-transform: uppercase; letter-spacing: .03em; }
  .aig-pr .form-control, .aig-pr .control-value { border-radius: 10px !important; }
  .aig-pr .form-control { background: #f8fafc; border: 1px solid #e2e8f0; min-height: 36px; }
  .aig-pr .form-control:focus { background: #fff; border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37,99,235,.15); }
  .aig-pr .page-actions .btn-primary { background: #2563eb !important; border-radius: 10px; font-weight: 600; padding: 6px 18px; }
  .aig-hero { background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 60%, #0ea5e9 100%); color: #fff; border-radius: 16px; padding: 20px 24px; margin: 4px 0 18px 0; box-shadow: 0 6px 18px rgba(37,99,235,.25); }
  .aig-pr .aig-hero { background-color: #1e3a8a !important; background-image: linear-gradient(135deg, #1e3a8a 0%, #2563eb 60%, #0ea5e9 100%) !important; color: #ffffff !important; border: none !important; }
  .aig-pr .aig-hero * { color: #ffffff !important; }
  .aig-pr .aig-hero .aig-stat { background: rgba(255,255,255,.16) !important; }
  .aig-pr .aig-hero .aig-stat small { color: rgba(255,255,255,.8) !important; }
  .aig-pr .aig-hero .aig-step.now, .aig-pr .aig-hero .aig-step.now * { background: #ffffff !important; color: #1e3a8a !important; }
  .aig-pr .aig-hero .aig-step.done { background: rgba(34,197,94,.45) !important; }
  /* aig-white-hero */
  .aig-pr .aig-hero.aig-hero { background-color: #ffffff !important; background-image: none !important; color: #0f172a !important; border: 1px solid #e2e8f0 !important; box-shadow: 0 1px 3px rgba(15,23,42,.08) !important; }
  .aig-pr .aig-hero.aig-hero * { color: #0f172a !important; }
  .aig-pr .aig-hero.aig-hero .aig-stat { background: #f1f5f9 !important; border: 1px solid #e2e8f0; }
  .aig-pr .aig-hero.aig-hero .aig-stat small { color: #64748b !important; }
  .aig-pr .aig-hero.aig-hero .aig-pill { background: #eff6ff !important; border: 1px solid #bfdbfe !important; color: #1d4ed8 !important; }
  .aig-pr .aig-hero.aig-hero .aig-step { background: #f1f5f9 !important; color: #475569 !important; }
  .aig-pr .aig-hero.aig-hero .aig-step.done { background: #dcfce7 !important; color: #166534 !important; }
  .aig-pr .aig-hero.aig-hero .aig-step.now { background: #2563eb !important; color: #ffffff !important; }
  .aig-hero-top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .aig-hero-title { font-size: 18px; font-weight: 700; letter-spacing: .01em; }
  .aig-pill { background: rgba(255,255,255,.2); border: 1px solid rgba(255,255,255,.4); border-radius: 999px; padding: 3px 14px; font-size: 12px; font-weight: 600; }
  .aig-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; }
  .aig-stat { background: rgba(255,255,255,.14); border-radius: 12px; padding: 10px 14px; }
  .aig-stat small { display: block; opacity: .8; font-size: 11px; text-transform: uppercase; letter-spacing: .05em; }
  .aig-stat b { font-size: 16px; word-break: break-word; }
  .aig-steps { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 16px; }
  .aig-step { font-size: 11px; padding: 4px 10px; border-radius: 999px; background: rgba(255,255,255,.12); opacity: .75; }
  .aig-step.done { background: rgba(34,197,94,.35); opacity: 1; }
  .aig-step.now { background: #fff; color: #1e3a8a; font-weight: 700; opacity: 1; }
  `;

  function styles(frm) {
    if (!document.getElementById("aig-pr-style")) {
      const st = document.createElement("style");
      st.id = "aig-pr-style";
      st.innerHTML = CSS;
      document.head.appendChild(st);
    }
    $(frm.page.wrapper).addClass("aig-pr");
  }

  function early(frm) {
    return frm.is_new() || !frm.doc.workflow_state || frm.doc.workflow_state === "Draft" || frm.doc.workflow_state === "Rejected";
  }

  function layout(frm) {
    frm.toggle_display(FINANCE, !early(frm));
    if (!early(frm)) { return; }
    // make sure the purpose field and the attachment sections are visible for the requester
    let section = null;
    (frm.meta.fields || []).forEach(df => {
      if (df.fieldtype === "Section Break") { section = df.fieldname; return; }
      if (FINANCE.indexOf(section) >= 0) { return; }
      if (df.fieldname === "payment_purpose" || df.fieldtype === "Attach" || df.fieldtype === "Attach Image") {
        frm.set_df_property(df.fieldname, "hidden", 0);
        if (section) { frm.toggle_display(section, true); }
        frm.toggle_display(df.fieldname, true);
      }
    });
  }

  function states() {
    try {
      const w = (frappe.workflow.workflow_states || {})[DT];
      if (w && w.length) { return w.map(s => s.state); }
    } catch (e) {}
    return [];
  }

  function hero(frm) {
    try { frm.dashboard.clear_headline(); } catch (e) {}
    $(".aig-hero").remove();
    const esc = v => frappe.utils.escape_html(v || "");
    const cur = frm.doc.workflow_state || "New";
    let steps = "";
    const list = states().filter(s => s !== "Rejected");
    const idx = list.indexOf(cur);
    list.forEach((s, i) => {
      const cls = (idx >= 0 && i < idx) ? "done" : (i === idx ? "now" : "");
      steps += "<span class='aig-step " + cls + "'>" + esc(s) + "</span>";
    });
    const html =
      "<div class='aig-hero'>" +
        "<div class='aig-hero-top'><div class='aig-hero-title'>Payment Request</div>" +
        "<span class='aig-pill'>" + esc(cur) + "</span></div>" +
        "<div class='aig-stats'>" +
          "<div class='aig-stat'><small>Supplier</small><b>" + (esc(frm.doc.supplier) || "-") + "</b></div>" +
          "<div class='aig-stat'><small>Purchase Invoice</small><b>" + (esc(frm.doc.purchase_invoice) || "-") + "</b></div>" +
          "<div class='aig-stat'><small>Invoice Outstanding</small><b>" + format_currency(frm.doc.invoice_outstanding_amount || 0) + "</b></div>" +
          "<div class='aig-stat'><small>Requesting</small><b>" + format_currency(frm.doc.requested_amount || 0) + "</b></div>" +
        "</div>" +
        (steps ? "<div class='aig-steps'>" + steps + "</div>" : "") +
      "</div>";
    $(frm.layout.wrapper).prepend(html);
  }

  function ensure_save(frm) {
    if (!(frm.doc.docstatus === 0 && early(frm))) { return; }
    const show = () => {
      try { frm.enable_save(); } catch (e) {}
      frm.page.set_primary_action(__("Save"), () => frm.save());
    };
    show();
    [200, 800, 1800].forEach(ms => setTimeout(show, ms));
  }

  frappe.ui.form.on(DT, {
    setup(frm) {
      frm.set_query("purchase_invoice", () => {
        const f = { docstatus: 1, outstanding_amount: [">", 0] };
        if (frm.doc.supplier) { f.supplier = frm.doc.supplier; }
        return { filters: f };
      });
    },
    refresh(frm) {
      styles(frm);
      layout(frm);
      hero(frm);
      ensure_save(frm);
    },
    purchase_invoice(frm) {
      if (!frm.doc.purchase_invoice) { return; }
      frappe.db.get_value("Purchase Invoice", frm.doc.purchase_invoice, ["supplier", "outstanding_amount"]).then(r => {
        const v = r.message || {};
        frm.set_value("supplier", v.supplier);
        frm.set_value("invoice_outstanding_amount", v.outstanding_amount);
        frm.set_value("requested_amount", v.outstanding_amount);
        hero(frm);
      });
    },
    requested_amount(frm) { hero(frm); },
    validate(frm) {
      const req = flt(frm.doc.requested_amount);
      const out = flt(frm.doc.invoice_outstanding_amount);
      if (req <= 0) { frappe.throw(__("Requested amount must be more than zero.")); }
      if (out && req > out) { frappe.throw(__("Requested amount cannot exceed the invoice outstanding amount.")); }
    }
  });
})();
