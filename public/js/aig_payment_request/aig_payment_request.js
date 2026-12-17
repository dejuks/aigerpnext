// Client Script: AIG Payment Request (AIG Payment Request)
frappe.ui.form.on("AIG Procurement Request Item", {
	qty: function (frm, cdt, cdn) {
		calculate_row_amount(frm, cdt, cdn);
	},
	rate: function (frm, cdt, cdn) {
		calculate_row_amount(frm, cdt, cdn);
	},
	items_remove: function (frm) {
		calculate_total(frm);
	},
	items_add: function (frm, cdt, cdn) {
		calculate_row_amount(frm, cdt, cdn);
	}
});

function calculate_row_amount(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	row.amount = flt(row.qty) * flt(row.rate);
	frm.refresh_field("items");
	calculate_total(frm);
}

function calculate_total(frm) {
	let total = 0;
	(frm.doc.items || []).forEach(function (row) {
		total += flt(row.amount);
	});
	frm.set_value("total_amount", total);
}

frappe.ui.form.on("AIG Procurement Request", {
	refresh: function (frm) {
		calculate_total(frm);
	},
	items_on_form_rendered: function (frm) {
		calculate_total(frm);
	}
});
