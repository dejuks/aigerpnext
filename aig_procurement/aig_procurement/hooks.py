# -*- coding: utf-8 -*-

app_name = "aig_procurement"
app_title = "AIG Procurement"
app_publisher = "Adama Investment Group"
app_description = "Procurement and payment controls for AIG, following the OCC manual"
app_email = "it@aig.et"
app_license = "MIT"
required_apps = ["erpnext"]

# ---------------------------------------------------------------------------
# Look and feel
# ---------------------------------------------------------------------------

app_include_css = "aig.bundle.css"
app_include_js = "aig.bundle.js"
web_include_css = "aig.bundle.css"

app_logo_url = "/assets/aig_procurement/images/aig-logo.svg"

# ---------------------------------------------------------------------------
# Install
# ---------------------------------------------------------------------------

after_install = "aig_procurement.setup.install.after_install"

# ---------------------------------------------------------------------------
# The rules. Each one is explained in aig_procurement/rules.py
# ---------------------------------------------------------------------------

doc_events = {
    "Material Request": {
        "validate": "aig_procurement.rules.material_request_validate",
    },
    "Purchase Order": {
        "validate": "aig_procurement.rules.purchase_order_validate",
        "before_submit": "aig_procurement.rules.purchase_order_before_submit",
    },
    "Purchase Receipt": {
        "on_submit": "aig_procurement.rules.purchase_receipt_on_submit",
    },
    "Purchase Invoice": {
        "before_submit": "aig_procurement.rules.purchase_invoice_before_submit",
    },
    "AIG Proforma Analysis": {
        "validate": "aig_procurement.rules.proforma_analysis_validate",
    },
    "AIG Tender": {
        "validate": "aig_procurement.rules.tender_validate",
    },
}

scheduler_events = {
    "daily": [
        "aig_procurement.rules.daily_checks",
    ],
}

fixtures = [
    {
        "doctype": "Role",
        "filters": [["name", "like", "AIG %"]],
    }
]
