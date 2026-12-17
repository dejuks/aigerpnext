// Client Script: Receive to Store (Purchase Order)
frappe.ui.form.on("Purchase Order", {
    refresh(frm) {
        const is_store = frappe.user.has_role("Store keeper") || frappe.user.has_role("AIG Store Keeper");
        if (!is_store) return;
        if (frm.doc.docstatus !== 1 || frm.doc.custom_received) return;
        if (!["Registered", "Approved"].includes(frm.doc.workflow_state)) return;
        frm.add_custom_button(__("Receive to Store (Purchase Receipt)"), () => aig_receive_dialog(frm))
            .addClass("btn-primary");
    }
});

function aig_receive_dialog(frm) {
    const rows = (frm.doc.items || []).map(it => ({
        po_item: it.name,
        description: it.description || it.item_name,
        qty: it.qty, uom: it.uom,
        item_code: "", new_name: "", item_group: "", brand: "", has_serial_no: 0, spec: ""
    }));

    const d = new frappe.ui.Dialog({
        title: __("Register received items"),
        size: "extra-large",
        fields: [
            { fieldtype: "HTML", fieldname: "help",
              options: "<p class='text-muted'>For each line choose an <b>existing stock item</b>, or type the "
                     + "<b>new item name</b> (full device name and model). Open a row (pencil) to add brand, "
                     + "specification and serial-number tracking.</p>" },
            { fieldname: "warehouse", fieldtype: "Link", options: "Warehouse", label: "Target Warehouse", reqd: 1 },
            { fieldname: "lines", fieldtype: "Table", label: "Items", cannot_add_rows: 1, cannot_delete_rows: 1,
              in_place_edit: true, data: rows, get_data: () => rows,
              fields: [
                { fieldname: "description", fieldtype: "Data", label: "Requested (as written)", read_only: 1, in_list_view: 1, columns: 2 },
                { fieldname: "qty", fieldtype: "Float", label: "Qty", read_only: 1, in_list_view: 1, columns: 1 },
                { fieldname: "item_code", fieldtype: "Link", options: "Item", label: "Existing stock item", in_list_view: 1, columns: 2,
                  get_query: () => ({ filters: { is_stock_item: 1 } }) },
                { fieldname: "new_name", fieldtype: "Data", label: "OR new item name", in_list_view: 1, columns: 3 },
                { fieldname: "item_group", fieldtype: "Link", options: "Item Group", label: "Item group", in_list_view: 1, columns: 2 },
                { fieldname: "brand", fieldtype: "Link", options: "Brand", label: "Brand" },
                { fieldname: "has_serial_no", fieldtype: "Check", label: "Has serial number" },
                { fieldname: "spec", fieldtype: "Small Text", label: "Specification / model details" },
                { fieldname: "po_item", fieldtype: "Data", label: "PO row", hidden: 1 },
                { fieldname: "uom", fieldtype: "Data", label: "UOM", hidden: 1 }
              ] }
        ],
        primary_action_label: __("Create Purchase Receipt"),
        primary_action(values) {
            const lines = values.lines || [];
            for (let i = 0; i < lines.length; i++) {
                if (!lines[i].item_code && !(lines[i].new_name || "").trim()) {
                    frappe.msgprint(__("Row {0}: choose an existing stock item or type a new item name.", [i + 1]));
                    return;
                }
                if (!lines[i].item_code && !lines[i].item_group) {
                    frappe.msgprint(__("Row {0}: choose the item group for the new item.", [i + 1]));
                    return;
                }
            }
            frappe.call({
                method: "aig_make_stock_items",
                args: { po: frm.doc.name, lines: JSON.stringify(lines) },
                freeze: true,
                callback() {
                    d.hide();
                    frappe.call({
                        method: "erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt",
                        args: { source_name: frm.doc.name },
                        freeze: true,
                        callback(r) {
                            const doc = r.message;
                            doc.set_warehouse = values.warehouse;
                            (doc.items || []).forEach(it => { it.warehouse = values.warehouse; });
                            frappe.model.sync(doc);
                            frappe.set_route("Form", doc.doctype, doc.name);
                        }
                    });
                }
            });
        }
    });
    d.show();
}
