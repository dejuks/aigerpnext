// ==========================================================================
// AIG procurement — the buttons that move a purchase from one step to the next.
//
// The rules live on the server in rules.py; this file only decides which
// button a user sees, and hands the work to the whitelisted methods in api.py.
// ==========================================================================

const AIG = {
  DIRECT: "Direct Purchase",
  PROFORMA: "Proforma",
  OPEN_TENDER: "Open Tender",
  RESTRICTED_TENDER: "Restricted Tender",
  UNLIMITED_DIRECT: "Unlimited Direct Purchase",
};

// --------------------------------------------------------------------------
// Scope: the AIG theme applies to buying pages only. Every other module keeps
// the stock ERPNext look, so nobody is surprised in Accounts or HR.
// --------------------------------------------------------------------------

AIG.SCOPED_DOCTYPES = new Set([
  "Material Request",
  "Request for Quotation",
  "Supplier Quotation",
  "Purchase Order",
  "Purchase Receipt",
  "Purchase Invoice",
  "Supplier",
  "Supplier Group",
  "Supplier Scorecard",
  "AIG Proforma Analysis",
  "AIG Tender",
  "AIG Model 42 Handover",
  "AIG Procurement Settings",
]);

AIG.SCOPED_WORKSPACES = new Set(["Buying", "AIG Procurement", "Payables"]);

AIG.apply_scope = function () {
  const route = (frappe.get_route && frappe.get_route()) || [];
  let on = false;

  if (route[0] === "Workspaces" && AIG.SCOPED_WORKSPACES.has(route[1])) {
    on = true;
  } else if (route[1] && AIG.SCOPED_DOCTYPES.has(route[1])) {
    // List, Form, report, Tree, dashboard-view all put the doctype second
    on = true;
  } else if (route[0] === "Form" && route[1] === "AIG Procurement Settings") {
    on = true;
  }

  document.body.classList.toggle("aig-buying", on);
};

$(document).on("app_ready", function () {
  AIG.apply_scope();
  if (frappe.router && frappe.router.on) {
    frappe.router.on("change", () => AIG.apply_scope());
  }
});

$(document).on("page-change", function () {
  AIG.apply_scope();
});

AIG.settings = null;

AIG.get_settings = function () {
  if (AIG.settings) return Promise.resolve(AIG.settings);
  return frappe.db
    .get_doc("AIG Procurement Settings")
    .then((doc) => {
      AIG.settings = doc;
      return doc;
    })
    .catch(() => ({}));
};

AIG.open = function (doc) {
  const synced = frappe.model.sync(doc)[0];
  frappe.set_route("Form", synced.doctype, synced.name);
};

AIG.call = function (method, args) {
  return frappe.call({ method: `aig_procurement.api.${method}`, args, freeze: true });
};

// --------------------------------------------------------------------------
// Material Request: price the request, then offer only the right next step
// --------------------------------------------------------------------------

frappe.ui.form.on("Material Request", {
  refresh(frm) {
    if (frm.doc.material_request_type !== "Purchase") return;
    if (frm.doc.docstatus !== 1) return;

    const method = frm.doc.custom_procurement_method;
    if (!method) return;

    // Already sourced? Then point at the document instead of making another.
    AIG.existing_source(frm).then((existing) => {
      if (existing) {
        frm.add_custom_button(__("Open {0}", [existing.doctype]), () =>
          frappe.set_route("Form", existing.doctype, existing.name)
        );
        return;
      }
      AIG.add_source_button(frm, method);
    });
  },

  custom_procurement_method(frm) {
    AIG.show_method_hint(frm);
  },

  onload(frm) {
    AIG.show_method_hint(frm);
  },
});

AIG.add_source_button = function (frm, method) {
  const label = {
    [AIG.DIRECT]: __("Direct Purchase Order"),
    [AIG.UNLIMITED_DIRECT]: __("Direct Purchase Order"),
    [AIG.PROFORMA]: __("Proforma Analysis"),
    [AIG.OPEN_TENDER]: __("Open Tender"),
    [AIG.RESTRICTED_TENDER]: __("Restricted Tender"),
  }[method];

  if (!label) return;

  frm
    .add_custom_button(label, () => {
      if (method === AIG.DIRECT || method === AIG.UNLIMITED_DIRECT) {
        AIG.call("make_direct_purchase_order", { source_name: frm.doc.name }).then((r) =>
          AIG.open(r.message)
        );
      } else if (method === AIG.PROFORMA) {
        AIG.call("make_proforma_analysis", { source_name: frm.doc.name }).then((r) =>
          AIG.open(r.message)
        );
      } else {
        const type = method === AIG.RESTRICTED_TENDER ? "Restricted" : "Open";
        AIG.call("make_tender", { source_name: frm.doc.name, tender_type: type }).then((r) =>
          AIG.open(r.message)
        );
      }
    }, __("Create"))
    .addClass("btn-primary");
};

AIG.existing_source = function (frm) {
  const checks = [
    frappe.db.get_value("AIG Proforma Analysis", { material_request: frm.doc.name, docstatus: ["<", 2] }, "name"),
    frappe.db.get_value("AIG Tender", { material_request: frm.doc.name, docstatus: ["<", 2] }, "name"),
  ];

  return Promise.all(checks).then(([analysis, tender]) => {
    if (analysis && analysis.message && analysis.message.name) {
      return { doctype: "AIG Proforma Analysis", name: analysis.message.name };
    }
    if (tender && tender.message && tender.message.name) {
      return { doctype: "AIG Tender", name: tender.message.name };
    }
    return null;
  });
};

AIG.show_method_hint = function (frm) {
  if (frm.doc.material_request_type !== "Purchase") return;

  AIG.get_settings().then((s) => {
    if (!s.direct_purchase_limit) return;
    const total = frm.doc.custom_estimated_total || 0;
    const money = (v) => format_currency(v, frappe.defaults.get_default("currency"));

    let expected;
    if (total < s.direct_purchase_limit) expected = AIG.DIRECT;
    else if (total <= s.proforma_limit) expected = AIG.PROFORMA;
    else expected = AIG.OPEN_TENDER;

    frm.set_df_property(
      "custom_procurement_method",
      "description",
      __("At {0} the manual prescribes: <b>{1}</b>. Bands: under {2} direct, up to {3} proforma, above that tender.", [
        money(total),
        expected,
        money(s.direct_purchase_limit),
        money(s.proforma_limit),
      ])
    );
  });
};

// --------------------------------------------------------------------------
// Proforma Analysis: one winner, written reasoning, then the order
// --------------------------------------------------------------------------

frappe.ui.form.on("AIG Proforma Analysis", {
  refresh(frm) {
    if (frm.doc.docstatus === 1 && frm.doc.workflow_state === "Approved") {
      frm
        .add_custom_button(__("Purchase Order"), () =>
          AIG.call("make_purchase_order_from_analysis", { source_name: frm.doc.name }).then((r) =>
            AIG.open(r.message)
          )
        , __("Create"))
        .addClass("btn-primary");
    }

    AIG.get_settings().then((s) => {
      const have = (frm.doc.offers || []).length;
      const need = s.min_proformas || 3;
      if (have && have < need) {
        frm.dashboard.set_headline(
          __("{0} of {1} required offers recorded.", [have, need]),
          "orange"
        );
      }
    });
  },
});

frappe.ui.form.on("AIG Proforma Offer", {
  selected(frm, cdt, cdn) {
    AIG.single_selection(frm, "offers", cdt, cdn);
  },
});

// --------------------------------------------------------------------------
// Tender: bids locked until closing, one winner, then the order
// --------------------------------------------------------------------------

frappe.ui.form.on("AIG Tender", {
  refresh(frm) {
    if (frm.doc.docstatus === 1 && ["Approved", "Registered"].includes(frm.doc.workflow_state)) {
      frm
        .add_custom_button(__("Purchase Order"), () =>
          AIG.call("make_purchase_order_from_tender", { source_name: frm.doc.name }).then((r) =>
            AIG.open(r.message)
          )
        , __("Create"))
        .addClass("btn-primary");
    }

    if (frm.doc.closing_date && frappe.datetime.now_datetime() < frm.doc.closing_date) {
      frm.dashboard.set_headline(
        __("Bidding is open until {0}. Bids cannot be recorded before then.", [
          frappe.datetime.str_to_user(frm.doc.closing_date),
        ]),
        "blue"
      );
    }
  },

  tender_type(frm) {
    const restricted = frm.doc.tender_type === "Restricted";
    if (restricted) {
      frm.set_value("bid_bond_required", 0);
      frm.set_value("bid_bond_percent", 0);
    }
  },
});

frappe.ui.form.on("AIG Tender Bid", {
  selected(frm, cdt, cdn) {
    AIG.single_selection(frm, "bids", cdt, cdn);
  },
});

AIG.single_selection = function (frm, table, cdt, cdn) {
  const row = locals[cdt][cdn];
  if (!row.selected) return;

  (frm.doc[table] || []).forEach((other) => {
    if (other.name !== row.name && other.selected) {
      frappe.model.set_value(other.doctype, other.name, "selected", 0);
    }
  });

  if (!row.technically_qualified) {
    frappe.msgprint(
      __("This supplier is not marked as technically qualified. Record the technical result before awarding.")
    );
  }
};

// --------------------------------------------------------------------------
// Committee tables: your row is yours alone
// --------------------------------------------------------------------------

frappe.ui.form.on("AIG Committee Member", {
  decision(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    if (row.member && row.member !== frappe.session.user) {
      frappe.model.set_value(cdt, cdn, "decision", "");
      frappe.msgprint(__("Only {0} can record that decision.", [row.member]));
    }
  },
});

// --------------------------------------------------------------------------
// Purchase Order: receive into the store, then hand the papers to accounts
// --------------------------------------------------------------------------

frappe.ui.form.on("Purchase Order", {
  refresh(frm) {
    if (frm.doc.docstatus !== 1) return;

    const registered = frm.doc.workflow_state === "Registered";

    if (registered && frappe.user.has_role("Store Keeper")) {
      frm
        .add_custom_button(__("Receive to Store (Model 19)"), () => {
          frappe.model.open_mapped_doc({
            method: "erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt",
            frm: frm,
          });
        }, __("Create"))
        .addClass("btn-primary");
    }

    if (registered && frm.doc.per_received > 0) {
      frm.add_custom_button(__("Model 42 Handover"), () =>
        AIG.call("make_model_42", { purchase_order: frm.doc.name }).then((r) => AIG.open(r.message))
      , __("Create"));
    }

    if (frm.doc.custom_award_narration) {
      frm.dashboard.add_comment(
        __("Award reason: {0}", [frm.doc.custom_award_narration]),
        "blue",
        true
      );
    }
  },
});
