// Client Script: AIG MR Bid Document Gate (Material Request)
frappe.ui.form.on('Material Request', {
  refresh(frm) {
    if (frm.is_new()) return;
    const f = (frm.meta.fields || []).find(x => x.label === 'Purchase Method');
    const method = f ? frm.doc[f.fieldname] : '';
    // hide the buttons until we know the user may see them
    const strip = () => {
      $(frm.page.wrapper).find('.inner-group-button, .custom-actions button, .inner-toolbar button').each(function () {
        const t = $(this).text().trim();
        if (t.indexOf('Create') === 0 || t.indexOf('Bid Document') === 0 || t.indexOf('Prepare Bid') === 0) $(this).closest('.inner-group-button, button').remove();
      });
      $(frm.page.wrapper).find('.inner-group-button').filter(function () { return $(this).attr('data-label') === 'Create'; }).remove();
    };
    frappe.call({method: 'aig_mr_gate', args: {mr: frm.doc.name}, callback(r) {
      const g = r.message || {};
      if (!g.can) {
        strip(); setTimeout(strip, 300); setTimeout(strip, 900); setTimeout(strip, 2000); setTimeout(strip, 4000);
        return;
      }
      const bulk = (method === 'Bulk Tender' || method === 'Limited Bulk Tender');
      if (!bulk || frm.doc.docstatus !== 1) return;
      if (!g.bid) {
        frm.add_custom_button(__('Prepare Bid Document'), () =>
          frappe.new_doc('AIG Tender Bid Document', {material_request: frm.doc.name}));
      } else {
        frm.add_custom_button(__('Bid Document: ' + (g.state || 'Draft')), () =>
          frappe.set_route('Form', 'AIG Tender Bid Document', g.bid));
        if (g.state !== 'Bid Published') {
          const rm = () => { frm.remove_custom_button('Register Bidder'); frm.remove_custom_button('Register Bidder', 'Create'); };
          rm(); setTimeout(rm, 400); setTimeout(rm, 1200);
        }
      }
    }});
  }
});
