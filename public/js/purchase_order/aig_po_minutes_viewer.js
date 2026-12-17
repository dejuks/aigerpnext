// Client Script: AIG PO Minutes Viewer (Purchase Order)
frappe.ui.form.on("Purchase Order", {
  refresh(frm) {
    aig_minutes_lock(frm);
    aig_minutes_view(frm);
    setTimeout(() => { aig_minutes_lock(frm); aig_minutes_view(frm); }, 600);
  },
  custom_committee_minutes(frm) { setTimeout(() => aig_minutes_view(frm), 500); }
});

function aig_minutes_locked(frm) {
  const st = frm.doc.workflow_state || "";
  const by_state = /ceo/i.test(st) || ["Approved", "Registered", "Rejected"].indexOf(st) >= 0;
  return by_state && !frappe.user.has_role("System Manager");
}

function aig_minutes_lock(frm) {
  if (!frm.fields_dict.custom_committee_minutes) { return; }
  frm.set_df_property("custom_committee_minutes", "read_only", aig_minutes_locked(frm) ? 1 : 0);
  if (frm.fields_dict.custom_committee_meeting_date) {
    frm.set_df_property("custom_committee_meeting_date", "read_only", aig_minutes_locked(frm) ? 1 : 0);
  }
}

function aig_minutes_view(frm) {
  const fd = frm.fields_dict.custom_committee_minutes;
  if (!fd) { return; }
  const w = fd.$wrapper;
  w.find(".aig-minutes-view").remove();
  const url = frm.doc.custom_committee_minutes;

  if (!url) {
    if (aig_minutes_locked(frm)) {
      w.append("<div class='aig-minutes-view text-muted' style='margin-top:6px'>No committee minutes were attached to this order.</div>");
    }
    return;
  }

  const safe = frappe.utils.escape_html(url);
  const name = frappe.utils.escape_html(decodeURIComponent(url.split("/").pop()));
  const lower = url.toLowerCase();
  const isImage = [".png", ".jpg", ".jpeg", ".gif", ".webp"].some(ext => lower.endsWith(ext));

  let preview = "<p class='text-muted' style='margin-top:8px'>No preview for this file type. Use Open minutes or Download.</p>";
  if (lower.endsWith(".pdf")) {
    preview = "<iframe src='" + safe + "' style='width:100%;height:560px;border:1px solid #e2e8f0;border-radius:10px;margin-top:8px'></iframe>";
  } else if (isImage) {
    preview = "<img src='" + safe + "' style='max-width:100%;max-height:560px;border:1px solid #e2e8f0;border-radius:10px;margin-top:8px'>";
  }

  w.append(
    "<div class='aig-minutes-view' style='margin-top:10px'>" +
      "<a class='btn btn-primary btn-sm' href='" + safe + "' target='_blank'>Open minutes</a> " +
      "<a class='btn btn-default btn-sm' href='" + safe + "' download>Download</a>" +
      "<span class='text-muted' style='margin-left:10px'>" + name + "</span>" +
      preview +
    "</div>"
  );
}
