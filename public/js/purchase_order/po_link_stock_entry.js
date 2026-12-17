// Client Script: PO link Stock Entry (Purchase Order)
frappe.ui.form.on('Purchase Order', {
  refresh(frm) {
    if (frm.doc.docstatus !== 1) return;

    // stop any timer left from a previous refresh
    if (frm._po_btn_timer) clearInterval(frm._po_btn_timer);

    const pr_label = __('Purchase Receipt');

    const has_pr_button = () =>
      frm.page.inner_toolbar &&
      frm.page.inner_toolbar.find(
        '[data-label="' + encodeURIComponent(pr_label) + '"]'
      ).length > 0;

    const ensure_buttons = () => {
      const approved = frm.doc.workflow_state === 'Approved';

      // payment buttons never show on the PO
      frm.remove_custom_button('Payment Request', 'Create');
      frm.remove_custom_button('Payment', 'Create');

      // users who cannot edit the PO do not get Update Items
      if (!frappe.model.can_write('Purchase Order')) {
        frm.remove_custom_button('Update Items');
      }

      if (!approved) {
        // no receiving before the Record Officer approves
        frm.remove_custom_button('Purchase Receipt', 'Create');
        return;
      }

      // approved: add the button only if it is missing
      if (
        !has_pr_button() &&
        flt(frm.doc.per_received) < 100 &&
        frm.doc.status !== 'Closed' &&
        frappe.model.can_create('Purchase Receipt')
      ) {
        frm.add_custom_button(
          pr_label,
          () =>
            frappe.model.open_mapped_doc({
              method:
                'erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt',
              frm: frm,
            }),
          __('Create')
        );
      }
    };

    // check every half second for 10 seconds, so the button survives
    // any toolbar rebuild that ERPNext or the workflow does after load
    let ticks = 0;
    ensure_buttons();
    frm._po_btn_timer = setInterval(() => {
      ensure_buttons();
      if (++ticks >= 20) clearInterval(frm._po_btn_timer);
    }, 500);
  },
});
