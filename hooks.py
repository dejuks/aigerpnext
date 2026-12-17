app_name = "aig_procurement"
app_title = "AIG Procurement"
app_publisher = "Future Software Solutions"
app_description = "Adama Investment Group procurement and buying module for ERPNext"
app_email = "info@example.com"
app_license = "mit"

required_apps = ["erpnext"]

# Client scripts (were UI Client Scripts)
doctype_js = {
    "Bulk Tender": [
        "public/js/bulk_tender/aig_bulk_tender_buttons.js"
    ],
    "Material Request": [
        "public/js/material_request/aig_hide_create_for_director.js",
        "public/js/material_request/aig_material_request.js",
        "public/js/material_request/aig_mr_bid_document_gate.js",
        "public/js/material_request/aig_mr_change_method.js",
        "public/js/material_request/aig_mr_method_visibility.js",
        "public/js/material_request/aig_mr_purchaser_next_action.js",
        "public/js/material_request/aig_mr_show_item_column.js",
        "public/js/material_request/aig_mr_tender_bidders.js",
        "public/js/material_request/aig_purchaser_list.js",
        "public/js/material_request/material_request_rejection.js",
        "public/js/material_request/po_direct_purchase_and_unlimeted.js",
        "public/js/material_request/po_ecost.js"
    ],
    "AIG Payment Request": [
        "public/js/aig_payment_request/aig_payment_request.js",
        "public/js/aig_payment_request/aig_payment_request_flow.js",
        "public/js/aig_payment_request/aig_payment_request_net_tile.js",
        "public/js/aig_payment_request/aig_payment_request_purpose_visible.js",
        "public/js/aig_payment_request/aig_payment_request_ui.js"
    ],
    "Payment Request": [
        "public/js/payment_request/aig_payment_request_menu.js",
        "public/js/payment_request/payment_request_client.js"
    ],
    "Purchase Order": [
        "public/js/purchase_order/aig_po_create_menu.js",
        "public/js/purchase_order/aig_po_from_request.js",
        "public/js/purchase_order/aig_po_minutes_viewer.js",
        "public/js/purchase_order/committee_approval.js",
        "public/js/purchase_order/po_link_stock_entry.js",
        "public/js/purchase_order/receive_to_store.js"
    ],
    "Purchase Receipt": [
        "public/js/purchase_receipt/aig_purchase_receipt_invoice_button.js"
    ],
    "Request for Quotation": [
        "public/js/request_for_quotation/aig_rfq_award.js",
        "public/js/request_for_quotation/aig_rfq_minutes_witness.js"
    ],
    "AIG Quotation Evaluation": [
        "public/js/aig_quotation_evaluation/aig_quotation_evaluation.js"
    ],
    "Payment Order": [
        "public/js/payment_order/payment_order_client.js"
    ],
    "Purchase Invoice": [
        "public/js/purchase_invoice/purchase_invoice.js"
    ]
}

# Server scripts of type DocType Event (were UI Server Scripts)
doc_events = {
    "Material Request": {
        "validate": [
            "aig_procurement.doc_events.material_request.aig_mr_estimated_cost_and_tier",
            "aig_procurement.doc_events.material_request.aig_mr_purchase_method",
            "aig_procurement.doc_events.material_request.aig_mr_stock_qty_sync",
            "aig_procurement.doc_events.material_request.re_material_request"
        ],
        "before_update_after_submit": [
            "aig_procurement.doc_events.material_request.aig_mr_allow_edit_after_submit",
            "aig_procurement.doc_events.material_request.aig_mr_stock_qty_sync_after_submit"
        ],
        "before_validate": [
            "aig_procurement.doc_events.material_request.aig_mr_default_warehouse",
            "aig_procurement.doc_events.material_request.aig_mr_hidden_placeholder_item"
        ],
        "on_update_after_submit": [
            "aig_procurement.doc_events.material_request.aig_mr_recalc_after_submit_edit"
        ],
        "on_update": [
            "aig_procurement.doc_events.material_request.aig_mr_total_after_save"
        ],
        "on_submit": [
            "aig_procurement.doc_events.material_request.aig_mr_total_after_submit"
        ]
    },
    "AIG Tender Bid Document": {
        "before_validate": [
            "aig_procurement.doc_events.aig_tender_bid_document.aig_bid_doc_prepare"
        ]
    },
    "AIG Tender Bidder": {
        "before_validate": [
            "aig_procurement.doc_events.aig_tender_bidder.aig_bidder_needs_published_bid",
            "aig_procurement.doc_events.aig_tender_bidder.aig_tender_bidder_check"
        ]
    },
    "Bulk Tender": {
        "before_submit": [
            "aig_procurement.doc_events.bulk_tender.aig_bulk_tender_award"
        ],
        "validate": [
            "aig_procurement.doc_events.bulk_tender.bulk_tender_one_per_request"
        ]
    },
    "Item": {
        "validate": [
            "aig_procurement.doc_events.item.aig_item_approval_guard"
        ],
        "before_insert": [
            "aig_procurement.doc_events.item.aig_item_new_is_pending"
        ],
        "after_insert": [
            "aig_procurement.doc_events.item.aig_item_notify_approvers"
        ]
    },
    "AIG Payment Request": {
        "before_validate": [
            "aig_procurement.doc_events.aig_payment_request.aig_payment_request_fill_requester"
        ]
    },
    "Purchase Order": {
        "before_submit": [
            "aig_procurement.doc_events.purchase_order.aig_po_block_unapproved_items"
        ],
        "validate": [
            "aig_procurement.doc_events.purchase_order.aig_po_committee_head_from_request",
            "aig_procurement.doc_events.purchase_order.aig_po_lowest_quotation_rule",
            "aig_procurement.doc_events.purchase_order.aig_po_minutes_from_rfq_before_save",
            "aig_procurement.doc_events.purchase_order.aig_po_minutes_lock_before_save",
            "aig_procurement.doc_events.purchase_order.aig_po_vote_time_before_save",
            "aig_procurement.doc_events.purchase_order.assigning_purchaser_committee"
        ],
        "before_validate": [
            "aig_procurement.doc_events.purchase_order.aig_po_default_warehouse"
        ],
        "on_update": [
            "aig_procurement.doc_events.purchase_order.aig_po_minutes_file_access_after_save"
        ],
        "on_update_after_submit": [
            "aig_procurement.doc_events.purchase_order.aig_po_minutes_file_access_after_save_submitted_document"
        ],
        "before_update_after_submit": [
            "aig_procurement.doc_events.purchase_order.aig_po_minutes_from_rfq_before_save_submitted_document",
            "aig_procurement.doc_events.purchase_order.aig_po_minutes_lock_before_save_submitted_document",
            "aig_procurement.doc_events.purchase_order.aig_po_vote_time_before_save_submitted_document"
        ]
    },
    "AIG Procurement Request": {
        "validate": [
            "aig_procurement.doc_events.aig_procurement_request.aig_procurement_request"
        ]
    },
    "AIG Quotation Evaluation": {
        "validate": [
            "aig_procurement.doc_events.aig_quotation_evaluation.aig_quotation_evaluation_check"
        ]
    },
    "Purchase Receipt": {
        "on_submit": [
            "aig_procurement.doc_events.purchase_receipt.aig_receipt_notice"
        ],
        "before_validate": [
            "aig_procurement.doc_events.purchase_receipt.purchase_receipt"
        ]
    },
    "Request for Quotation": {
        "before_validate": [
            "aig_procurement.doc_events.request_for_quotation.aig_rfq_block_bulk_tender"
        ],
        "before_insert": [
            "aig_procurement.doc_events.request_for_quotation.aig_rfq_purchaser_only"
        ],
        "before_submit": [
            "aig_procurement.doc_events.request_for_quotation.aig_rfq_three_suppliers"
        ]
    },
    "Payment Entry": {
        "before_submit": [
            "aig_procurement.doc_events.payment_entry.payment_entry_approval"
        ],
        "validate": [
            "aig_procurement.doc_events.payment_entry.payment_entry_script"
        ]
    },
    "Payment Order": {
        "before_submit": [
            "aig_procurement.doc_events.payment_order.payment_order_approval_before_submit"
        ],
        "validate": [
            "aig_procurement.doc_events.payment_order.payment_order_approval_validation"
        ]
    }
}

# Server scripts of type Permission Query
permission_query_conditions = {
    "Material Request": "aig_procurement.permissions.material_request_visibility"
}

# Server scripts of type API: the old method names keep working, so no client code changes
override_whitelisted_methods = {
    "aig_award_by_item": "aig_procurement.api.aig_award_by_item",
    "aig_can_make_rfq": "aig_procurement.api.aig_can_make_rfq",
    "aig_cast_vote": "aig_procurement.api.aig_cast_vote",
    "aig_get_purchasers": "aig_procurement.api.aig_get_purchasers",
    "aig_make_stock_items": "aig_procurement.api.aig_make_stock_items",
    "aig_mr_gate": "aig_procurement.api.aig_mr_gate",
    "aig_po_from_mr": "aig_procurement.api.aig_po_from_mr",
    "aig_pr_info": "aig_procurement.api.aig_pr_info",
    "aig_rfq_quotations": "aig_procurement.api.aig_rfq_quotations",
    "aig_rfq_quotes": "aig_procurement.api.aig_rfq_quotes",
    "aig_set_purchase_method": "aig_procurement.api.aig_set_purchase_method",
    "reject_material_request": "aig_procurement.api.reject_material_request"
}

# Disables the old UI scripts once, so nothing runs twice
after_install = "aig_procurement.migration.disable_migrated_scripts"
