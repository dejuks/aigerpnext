# -*- coding: utf-8 -*-
"""
Installer. Builds everything the AIG manual needs, and is safe to run again.

    bench --site <site> install-app aig_procurement
    bench --site <site> execute aig_procurement.setup.install.after_install
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from aig_procurement.rules import DIRECT_REASONS, METHODS
from aig_procurement.setup import doctypes, print_formats, roles, workflows

ROLES = [
    "AIG Evaluation Committee",
    "AIG Purchase Committee",
    "AIG Internal Auditor",
    "Purchaser",
    "Procurement and Director",
    "Tender Committee",
    "AIG CEO",
    "AIG Enterprise Head",
    "Record Officer",
    "Store Keeper",
]

METHOD_OPTIONS = "\n".join([""] + METHODS)
REASON_OPTIONS = "\n".join([""] + DIRECT_REASONS)


def after_install():
    create_roles()
    doctypes.create_all()
    create_fields()
    report = workflows.create_all()
    print_formats.create_all()
    roles.apply_all()
    seed_settings()
    frappe.db.commit()
    announce(report)


def create_roles():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc(
                {"doctype": "Role", "role_name": role, "desk_access": 1}
            ).insert(ignore_permissions=True)


def seed_settings():
    """Write the AIG manual's numbers once; later changes are the user's."""
    settings = frappe.get_single("AIG Procurement Settings")
    if settings.get("direct_purchase_limit"):
        return

    settings.update(
        {
            "direct_purchase_limit": 20000,
            "proforma_limit": 750000,
            "min_proformas": 3,
            "purchase_committee_size": 3,
            "bid_bond_percent": 2,
            "allow_restricted_tender": 1,
            "allow_unlimited_direct": 0,
            "require_three_way_match": 1,
            "require_model_42": 1,
            "rate_tolerance_percent": 0,
            "check_supplier_licence": 1,
            "licence_warning_days": 30,
            "split_purchase_check_days": 30,
            "block_split_purchase": 0,
            "vat_rate": 15,
            "vat_withholding_rate": 7.5,
            "withholding_tax_rate": 3,
            "wht_goods_threshold": 20000,
            "wht_services_threshold": 10000,
        }
    )
    settings.save(ignore_permissions=True)


# ---------------------------------------------------------------------------
# Fields added to the standard documents
# ---------------------------------------------------------------------------


def create_fields():
    create_custom_fields(FIELDS, ignore_validate=True, update=True)


FIELDS = {
    "Material Request": [
        {
            "fieldname": "aig_section",
            "label": "AIG procurement",
            "fieldtype": "Section Break",
            "insert_after": "schedule_date",
            "depends_on": "eval:doc.material_request_type=='Purchase'",
        },
        {
            "fieldname": "custom_procurement_method",
            "label": "Procurement method",
            "fieldtype": "Select",
            "options": METHOD_OPTIONS,
            "insert_after": "aig_section",
            "allow_on_submit": 1,
            "in_standard_filter": 1,
        },
        {
            "fieldname": "custom_estimated_total",
            "label": "Estimated total",
            "fieldtype": "Currency",
            "insert_after": "custom_procurement_method",
            "read_only": 1,
            "allow_on_submit": 1,
        },
        {
            "fieldname": "custom_assigned_purchaser",
            "label": "Assigned purchaser",
            "fieldtype": "Link",
            "options": "User",
            "insert_after": "custom_estimated_total",
            "allow_on_submit": 1,
            "permlevel": 1,
        },
        {
            "fieldname": "aig_col",
            "fieldtype": "Column Break",
            "insert_after": "custom_assigned_purchaser",
        },
        {
            "fieldname": "custom_direct_reason",
            "label": "Ground for direct purchase",
            "fieldtype": "Select",
            "options": REASON_OPTIONS,
            "insert_after": "aig_col",
            "allow_on_submit": 1,
            "permlevel": 1,
            "depends_on": "eval:doc.custom_procurement_method=='Unlimited Direct Purchase'",
        },
        {
            "fieldname": "custom_justification",
            "label": "Justification",
            "fieldtype": "Small Text",
            "insert_after": "custom_direct_reason",
            "allow_on_submit": 1,
            "permlevel": 1,
            "depends_on": "eval:doc.custom_procurement_method=='Unlimited Direct Purchase'",
        },
        {
            "fieldname": "custom_restriction_reason",
            "label": "Reason for restricting the tender",
            "fieldtype": "Small Text",
            "insert_after": "custom_justification",
            "allow_on_submit": 1,
            "permlevel": 1,
            "depends_on": "eval:doc.custom_procurement_method=='Restricted Tender'",
        },
        {
            "fieldname": "custom_budget_narration",
            "label": "Narration on budget",
            "fieldtype": "Small Text",
            "insert_after": "custom_restriction_reason",
            "allow_on_submit": 1,
            "permlevel": 1,
        },
    ],
    "Material Request Item": [
        {
            "fieldname": "custom_item_specification",
            "label": "Item specification",
            "fieldtype": "Small Text",
            "insert_after": "item_name",
            "in_list_view": 1,
        },
        {
            "fieldname": "custom_estimated_unit_price",
            "label": "Estimated unit price",
            "fieldtype": "Currency",
            "insert_after": "custom_item_specification",
            "in_list_view": 1,
        },
    ],
    "Purchase Order": [
        {
            "fieldname": "aig_section",
            "label": "AIG procurement",
            "fieldtype": "Section Break",
            "insert_after": "company",
        },
        {
            "fieldname": "custom_procurement_method",
            "label": "Procurement method",
            "fieldtype": "Select",
            "options": METHOD_OPTIONS,
            "insert_after": "aig_section",
            "reqd": 1,
            "in_standard_filter": 1,
        },
        {
            "fieldname": "custom_material_request",
            "label": "Material Request",
            "fieldtype": "Link",
            "options": "Material Request",
            "insert_after": "custom_procurement_method",
            "read_only": 1,
        },
        {
            "fieldname": "custom_proforma_analysis",
            "label": "Proforma Analysis",
            "fieldtype": "Link",
            "options": "AIG Proforma Analysis",
            "insert_after": "custom_material_request",
            "depends_on": "eval:doc.custom_procurement_method=='Proforma'",
        },
        {
            "fieldname": "custom_tender",
            "label": "Tender",
            "fieldtype": "Link",
            "options": "AIG Tender",
            "insert_after": "custom_proforma_analysis",
            "depends_on": "eval:['Open Tender','Restricted Tender'].includes(doc.custom_procurement_method)",
        },
        {"fieldname": "aig_col", "fieldtype": "Column Break", "insert_after": "custom_tender"},
        {
            "fieldname": "custom_direct_reason",
            "label": "Ground for direct purchase",
            "fieldtype": "Select",
            "options": REASON_OPTIONS,
            "insert_after": "aig_col",
            "depends_on": "eval:doc.custom_procurement_method=='Unlimited Direct Purchase'",
        },
        {
            "fieldname": "custom_justification",
            "label": "Justification",
            "fieldtype": "Small Text",
            "insert_after": "custom_direct_reason",
            "depends_on": "eval:doc.custom_procurement_method=='Unlimited Direct Purchase'",
        },
        {
            "fieldname": "custom_award_narration",
            "label": "Award narration",
            "fieldtype": "Small Text",
            "insert_after": "custom_justification",
            "read_only": 1,
        },
    ],
    "Purchase Receipt": [
        {
            "fieldname": "custom_model_19_no",
            "label": "Model 19 no",
            "fieldtype": "Data",
            "insert_after": "status",
            "read_only": 1,
            "allow_on_submit": 1,
            "in_standard_filter": 1,
        }
    ],
    "Supplier": [
        {
            "fieldname": "aig_section",
            "label": "AIG compliance",
            "fieldtype": "Section Break",
            "insert_after": "supplier_group",
        },
        {
            "fieldname": "custom_trade_licence_no",
            "label": "Trade licence no",
            "fieldtype": "Data",
            "insert_after": "aig_section",
        },
        {
            "fieldname": "custom_trade_licence_expiry",
            "label": "Trade licence expiry",
            "fieldtype": "Date",
            "insert_after": "custom_trade_licence_no",
        },
        {"fieldname": "aig_col", "fieldtype": "Column Break",
         "insert_after": "custom_trade_licence_expiry"},
        {
            "fieldname": "custom_vat_reg_no",
            "label": "VAT registration no",
            "fieldtype": "Data",
            "insert_after": "aig_col",
        },
        {
            "fieldname": "custom_tax_clearance_expiry",
            "label": "Tax clearance expiry",
            "fieldtype": "Date",
            "insert_after": "custom_vat_reg_no",
        },
    ],
}


def announce(report):
    lines = ["AIG Procurement installed."]
    for doctype, result in (report or {}).items():
        if result == "created-inactive":
            lines.append(
                "  Workflow for {0} was installed SWITCHED OFF, because an active "
                "workflow already exists there. Compare the two, then activate one.".format(doctype)
            )
        elif result == "exists":
            lines.append("  Workflow for {0} was already present; left alone.".format(doctype))
    lines.append("  Set your limits in: AIG Procurement Settings.")
    print("\n".join(lines))
