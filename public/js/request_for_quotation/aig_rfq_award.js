// Client Script: AIG RFQ Award (Request for Quotation)
frappe.ui.form.on("Request for Quotation", {
    refresh(frm) {
        if (frm.doc.docstatus !== 1) return;

        // Side-by-side price comparison (information only)
        frm.add_custom_button("Compare Quotations", () => {
            frappe.set_route("query-report", "Supplier Quotation Comparison", {
                company: frm.doc.company,
                request_for_quotation: frm.doc.name
            });
        });

        // Manual award by the purchaser, item by item
        if (!frappe.user.has_role("Purchaser")) return;   // change to your exact purchaser role

        frm.add_custom_button("Select Winning Quotation", () => {
            frappe.call({ method: "aig_rfq_quotes", args: { rfq: frm.doc.name }, freeze: true })
                .then(r => {
                    const items = (r.message && r.message.items) || [];

                    // at least 3 submitted supplier quotations
                    const sqs = {};
                    items.forEach(it => it.offers.forEach(o => { sqs[o.sq] = 1; }));
                    const n = Object.keys(sqs).length;
                    if (n < 3) {
                        frappe.msgprint(`Only ${n} submitted Supplier Quotation(s). At least 3 are needed.`);
                        return;
                    }

                    let html = `<table class="table table-bordered"><thead><tr>
                        <th style="width:22%">Item</th><th style="width:8%">Qty</th>
                        <th style="width:35%">Winning supplier</th>
                        <th>Basis of award (required)</th></tr></thead><tbody>`;

                    items.forEach((it, i) => {
                        let opts = `<option value="">-- choose --</option>`;
                        it.offers.forEach(o => {
                            const low = (o.rate === it.lowest) ? " (lowest)" : "";
                            opts += `<option value="${o.sq_item}">${frappe.utils.escape_html(o.supplier_name)}`
                                  + ` - Br ${format_number(o.rate)} x ${it.qty} = Br ${format_number(o.amount)}${low}</option>`;
                        });
                        html += `<tr>
                            <td>${frappe.utils.escape_html(it.label)}</td>
                            <td>${it.qty} ${frappe.utils.escape_html(it.uom || "")}</td>
                            <td><select class="form-control aig-win" data-i="${i}">${opts}</select></td>
                            <td><textarea class="form-control aig-note" data-i="${i}" rows="2"
                                placeholder="legality, supplier relationship, quality, delivery..."></textarea></td>
                            </tr>`;
                    });
                    html += `</tbody></table>`;

                    const d = new frappe.ui.Dialog({
                        title: "Select Winning Quotation (by item)",
                        size: "extra-large",
                        fields: [
                            { fieldname: "method", label: "Procurement Method", fieldtype: "Select",
                              options: "Proforma\nBulk Tender\nLimited Bulk Tender", default: "Proforma", reqd: 1 },
                            { fieldname: "grid", fieldtype: "HTML" }
                        ],
                        primary_action_label: "Create Purchase Orders",
                        primary_action(values) {
                            const awards = [];
                            const summary = [];
                            for (let i = 0; i < items.length; i++) {
                                const sel = d.$wrapper.find(`.aig-win[data-i="${i}"]`);
                                const sq_item = sel.val();
                                const note = (d.$wrapper.find(`.aig-note[data-i="${i}"]`).val() || "").trim();
                                if (!sq_item) {
                                    frappe.msgprint(`Select a winner for: ${items[i].label}`);
                                    return;
                                }
                                if (!note) {
                                    frappe.msgprint(`Write the basis of award for: ${items[i].label}`);
                                    return;
                                }
                                awards.push({ rfq_item: items[i].rfq_item, sq_item: sq_item, narration: note });
                                const chosen = items[i].offers.find(o => o.sq_item === sq_item);
                                summary.push(`${frappe.utils.escape_html(items[i].label)} &rarr; `
                                    + `${frappe.utils.escape_html(chosen.supplier_name)} (Br ${format_number(chosen.amount)}). `
                                    + `Basis: ${frappe.utils.escape_html(note)}`);
                            }

                            d.hide();
                            frappe.call({
                                method: "aig_award_by_item",
                                args: { rfq: frm.doc.name, method: values.method, awards: JSON.stringify(awards) },
                                freeze: true
                            }).then(res => {
                                const pos = res.message || [];
                                // record the award on the RFQ, as before
                                return frappe.call({
                                    method: "frappe.desk.form.utils.add_comment",
                                    args: {
                                        reference_doctype: "Request for Quotation",
                                        reference_name: frm.doc.name,
                                        content: `Awarded by item:<br>${summary.join("<br>")}<br>`
                                               + `Purchase Orders: ${pos.join(", ")}`,
                                        comment_email: frappe.session.user,
                                        comment_by: frappe.session.user_fullname
                                    }
                                }).then(() => {
                                    const links = pos.map(p =>
                                        `<li><a href="/desk/purchase-order/${p}">${p}</a></li>`).join("");
                                    frappe.msgprint({ title: "Purchase Orders created",
                                        message: `<ul>${links}</ul>`, indicator: "green" });
                                    frm.reload_doc();
                                });
                            });
                        }
                    });
                    d.fields_dict.grid.$wrapper.html(html);
                    d.show();
                });
        });
    }
});
