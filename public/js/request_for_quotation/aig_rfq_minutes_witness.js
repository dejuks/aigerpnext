// Client Script: AIG RFQ Minutes Witness (Request for Quotation)
frappe.ui.form.on("Request for Quotation", {
  refresh(frm) { aig_minutes_watch(); }
});

function aig_minutes_watch() {
  if (window.__aig_minutes_obs) { return; }
  const obs = new MutationObserver(() => {
    $(".modal.show").each(function () {
      const m = $(this);
      const title = m.find(".modal-title").text() || "";
      if (title.indexOf("Select Winning Quotation") === -1) { return; }
      if (m.find(".aig-minutes").length) { return; }
      aig_minutes_build(m);
    });
  });
  obs.observe(document.body, { childList: true, subtree: true });
  window.__aig_minutes_obs = obs;
}

function aig_minutes_build(m) {
  const frm = window.cur_frm;
  if (!frm || frm.doctype !== "Request for Quotation") { return; }
  const btn = m.find(".modal-footer .btn-modal-primary, .modal-footer .btn-primary").first();

  let existing = null;
  try {
    const info = frappe.model.get_docinfo(frm.doctype, frm.docname);
    (info.attachments || []).forEach(a => {
      if ((a.file_name || "").toLowerCase().indexOf("minute") >= 0) { existing = a; }
    });
  } catch (e) {}

  const box = $(
    "<div class='aig-minutes' style='margin-top:18px;padding:16px;border:1px dashed #94a3b8;border-radius:10px;background:#f8fafc'>" +
      "<div style='font-weight:600;margin-bottom:6px'>Committee minutes (witness) <span style='color:#dc2626'>*</span></div>" +
      "<div class='text-muted' style='font-size:12px;margin-bottom:10px'>Attach the signed minutes of the committee meeting that chose the winner.</div>" +
      "<button type='button' class='btn btn-default btn-sm aig-minutes-browse'>Browse file</button> " +
      "<span class='aig-minutes-file' style='margin-left:8px'></span>" +
    "</div>"
  );
  m.find(".modal-body").append(box);

  const show = (name, url) => {
    box.find(".aig-minutes-file").html("<a href='" + url + "' target='_blank'>" + frappe.utils.escape_html(name) + "</a> uploaded");
    btn.prop("disabled", false);
  };

  if (existing) {
    show(existing.file_name, existing.file_url);
  } else {
    btn.prop("disabled", true);
  }

  box.find(".aig-minutes-browse").on("click", () => {
    new frappe.ui.FileUploader({
      doctype: frm.doctype,
      docname: frm.docname,
      frm: frm,
      folder: "Home/Attachments",
      make_attachments_public: false,
      on_success(file_doc) {
        show(file_doc.file_name, file_doc.file_url);
        frm.reload_doc();
      }
    });
  });
}
