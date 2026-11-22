# -*- coding: utf-8 -*-
"""
The documents the AIG manual needs and ERPNext does not ship.

They are created as Custom DocTypes, so the app installs on any site
without developer mode. Everything here is idempotent: running the
installer twice changes nothing the second time.
"""

import frappe

MODULE = "AIG Procurement"

DECISIONS = "\n".join(["", "Approved", "Rejected"])


def f(fieldname, label, fieldtype, **kw):
    field = {"fieldname": fieldname, "label": label, "fieldtype": fieldtype}
    field.update(kw)
    return field


def perms(*roles):
    out = []
    for role in roles:
        out.append(
            {
                "role": role,
                "read": 1,
                "write": 1,
                "create": 1,
                "delete": 0,
                "submit": 1,
                "cancel": 1,
                "amend": 1,
                "report": 1,
                "export": 1,
            }
        )
    out.append({"role": "AIG Internal Auditor", "read": 1, "report": 1, "export": 1})
    return out


def ensure(name, fields, **kw):
    """Create a custom doctype once."""
    if frappe.db.exists("DocType", name):
        return False

    definition = {
        "doctype": "DocType",
        "name": name,
        "module": MODULE,
        "custom": 1,
        "fields": fields,
    }
    definition.update(kw)
    frappe.get_doc(definition).insert(ignore_permissions=True)
    return True


def create_all():
    create_settings()
    create_children()
    create_proforma_analysis()
    create_tender()
    create_model_42()


# ---------------------------------------------------------------------------
# Settings: every number the manual fixes lives here, nowhere else
# ---------------------------------------------------------------------------


def create_settings():
    ensure(
        "AIG Procurement Settings",
        [
            f("limits_section", "Amount limits (ETB)", "Section Break"),
            f("direct_purchase_limit", "Direct Purchase below", "Currency", default="20000",
              description="Bittaa Kallattii: below this amount, buy on receipt"),
            f("proforma_limit", "Proforma up to", "Currency", default="750000",
              description="Bittaa Prifoormaa: from the direct limit up to this amount"),
            f("col_limits", "", "Column Break"),
            f("min_proformas", "Minimum proforma offers", "Int", default="3",
              description="At least three suppliers, per the AIG manual"),
            f("purchase_committee_size", "Purchase committee size", "Int", default="3"),
            f("bid_bond_percent", "Bid bond percent", "Percent", default="2",
              description="Open tender only; a restricted tender asks for none"),

            f("methods_section", "Methods allowed", "Section Break"),
            f("allow_restricted_tender", "Allow Restricted Tender", "Check", default="1",
              description="Caalbaasii Murtaa'aa: tender without a bid bond"),
            f("allow_unlimited_direct", "Allow Unlimited Direct Purchase", "Check", default="0",
              description="Not part of the OCC manual. Switch on only with AIG board approval"),
            f("col_methods", "", "Column Break"),
            f("default_item_group", "Default item group for new items", "Link",
              options="Item Group", default="All Item Groups"),

            f("controls_section", "Controls", "Section Break"),
            f("require_three_way_match", "Require three-way match", "Check", default="1",
              description="Purchase Order, Model 19 and supplier invoice must agree"),
            f("require_model_42", "Require Model 42 before invoice", "Check", default="1"),
            f("rate_tolerance_percent", "Rate tolerance percent", "Percent", default="0"),
            f("col_controls", "", "Column Break"),
            f("check_supplier_licence", "Check supplier licence and tax clearance", "Check",
              default="1"),
            f("licence_warning_days", "Warn before licence expiry (days)", "Int", default="30"),
            f("split_purchase_check_days", "Split purchase look-back (days)", "Int", default="30"),
            f("block_split_purchase", "Block a suspected split purchase", "Check", default="0",
              description="Off: warn only. On: refuse to save"),

            f("tax_section", "Taxes", "Section Break"),
            f("vat_rate", "VAT percent", "Percent", default="15"),
            f("vat_withholding_rate", "VAT withholding percent", "Percent", default="7.5"),
            f("col_tax", "", "Column Break"),
            f("withholding_tax_rate", "Withholding tax percent", "Percent", default="3"),
            f("wht_goods_threshold", "Withholding threshold, goods", "Currency", default="20000"),
            f("wht_services_threshold", "Withholding threshold, services", "Currency",
              default="10000"),
        ],
        issingle=1,
        permissions=[
            {"role": "System Manager", "read": 1, "write": 1, "create": 1},
            {"role": "Procurement and Director", "read": 1},
            {"role": "AIG Internal Auditor", "read": 1},
        ],
    )


# ---------------------------------------------------------------------------
# Child tables
# ---------------------------------------------------------------------------


def create_children():
    ensure(
        "AIG Committee Member",
        [
            f("member", "Member", "Link", options="User", reqd=1, in_list_view=1, columns=3),
            f("member_name", "Name", "Data", fetch_from="member.full_name", read_only=1,
              in_list_view=1, columns=2),
            f("committee_role", "Role", "Select", options="\n".join(
                ["", "Chair", "Member", "Secretary"]), in_list_view=1, columns=2),
            f("decision", "Decision", "Select", options=DECISIONS, in_list_view=1, columns=2,
              permlevel=1),
            f("decided_on", "Decided on", "Datetime", read_only=1),
            f("remark", "Remark", "Small Text", permlevel=1),
        ],
        istable=1,
    )

    ensure(
        "AIG Sourcing Item",
        [
            f("item_code", "Item", "Link", options="Item", reqd=1, in_list_view=1, columns=3),
            f("item_name", "Item name", "Data", in_list_view=1, columns=3),
            f("description", "Specification", "Small Text"),
            f("qty", "Quantity", "Float", reqd=1, in_list_view=1, columns=2),
            f("uom", "UOM", "Link", options="UOM", in_list_view=1, columns=2),
        ],
        istable=1,
    )

    ensure(
        "AIG Proforma Offer",
        [
            f("supplier", "Supplier", "Link", options="Supplier", reqd=1, in_list_view=1,
              columns=3),
            f("offer_no", "Proforma no", "Data", in_list_view=1, columns=2),
            f("offer_date", "Date", "Date"),
            f("amount", "Offered amount", "Currency", reqd=1, in_list_view=1, columns=2),
            f("technically_qualified", "Technically qualified", "Check", in_list_view=1,
              columns=1),
            f("selected", "Selected", "Check", in_list_view=1, columns=1,
              description="Exactly one offer may be selected"),
            f("rank", "Rank by price", "Int", read_only=1, in_list_view=1, columns=1),
            f("remark", "Remark", "Small Text"),
        ],
        istable=1,
    )

    ensure(
        "AIG Tender Bid",
        [
            f("supplier", "Bidder", "Link", options="Supplier", reqd=1, in_list_view=1, columns=3),
            f("bid_amount", "Bid amount", "Currency", reqd=1, in_list_view=1, columns=2),
            f("bid_bond_received", "Bid bond received", "Check", in_list_view=1, columns=1),
            f("technically_qualified", "Technically qualified", "Check", in_list_view=1,
              columns=1),
            f("selected", "Selected", "Check", in_list_view=1, columns=1),
            f("rank", "Rank by price", "Int", read_only=1, in_list_view=1, columns=1),
            f("remark", "Remark", "Small Text"),
        ],
        istable=1,
    )

    ensure(
        "AIG Offer Item Rate",
        [
            f("supplier", "Supplier", "Link", options="Supplier", reqd=1, in_list_view=1,
              columns=3),
            f("item_code", "Item", "Link", options="Item", reqd=1, in_list_view=1, columns=3),
            f("qty", "Quantity", "Float", in_list_view=1, columns=2),
            f("rate", "Rate", "Currency", reqd=1, in_list_view=1, columns=2),
        ],
        istable=1,
    )

    ensure(
        "AIG Model 42 Receipt",
        [
            f("purchase_receipt", "Purchase Receipt", "Link", options="Purchase Receipt", reqd=1,
              in_list_view=1, columns=4),
            f("model_19_no", "Model 19 no", "Data", in_list_view=1, columns=4),
        ],
        istable=1,
    )


# ---------------------------------------------------------------------------
# Bittaa Prifoormaa: the proforma analysis
# ---------------------------------------------------------------------------


def create_proforma_analysis():
    ensure(
        "AIG Proforma Analysis",
        [
            f("naming_series", "Series", "Select", options="AIG-PFA-.YYYY.-", default="AIG-PFA-.YYYY.-",
              reqd=1),
            f("material_request", "Material Request", "Link", options="Material Request", reqd=1,
              in_standard_filter=1),
            f("company", "Company", "Link", options="Company", reqd=1),
            f("col_head", "", "Column Break"),
            f("estimated_total", "Estimated total", "Currency", read_only=1),
            f("required_by", "Required by", "Date"),
            f("minimum_offers", "Minimum offers required", "Int", read_only=1),

            f("items_section", "Requested items", "Section Break"),
            f("items", "Items", "Table", options="AIG Sourcing Item"),

            f("offers_section", "Supplier offers", "Section Break",
              description="At least three proformas, per the AIG manual"),
            f("offers", "Offers", "Table", options="AIG Proforma Offer"),
            f("item_rates", "Rates by item", "Table", options="AIG Offer Item Rate",
              description="Optional: per item prices from each supplier"),

            f("evaluation_section", "Evaluation (Koree Xinxalaa)", "Section Break"),
            f("evaluation_committee", "Evaluation committee", "Table",
              options="AIG Committee Member"),
            f("award_narration", "Award narration", "Small Text",
              description="Why this offer was chosen. Required before an order can be raised"),

            f("committee_section", "Purchase committee (Koree Bittaa)", "Section Break"),
            f("purchase_committee", "Purchase committee", "Table", options="AIG Committee Member"),

            f("status_section", "Status", "Section Break"),
            f("workflow_state", "Workflow state", "Link", options="Workflow State", read_only=1,
              hidden=1, no_copy=1),
            f("amended_from", "Amended from", "Link", options="AIG Proforma Analysis",
              read_only=1, no_copy=1, print_hide=1),
        ],
        autoname="naming_series:",
        is_submittable=1,
        title_field="material_request",
        permissions=perms(
            "Purchaser", "Procurement and Director", "AIG Evaluation Committee",
            "AIG Purchase Committee", "AIG CEO",
        ),
    )


# ---------------------------------------------------------------------------
# Caalbaasii: the tender, open or restricted
# ---------------------------------------------------------------------------


def create_tender():
    ensure(
        "AIG Tender",
        [
            f("naming_series", "Series", "Select", options="AIG-TND-.YYYY.-",
              default="AIG-TND-.YYYY.-", reqd=1),
            f("material_request", "Material Request", "Link", options="Material Request", reqd=1,
              in_standard_filter=1),
            f("company", "Company", "Link", options="Company", reqd=1),
            f("tender_type", "Tender type", "Select", options="\n".join(["Open", "Restricted"]),
              default="Open", reqd=1, in_standard_filter=1,
              description="Restricted follows the same steps as open, without a bid bond"),
            f("restriction_reason", "Reason for restricting", "Small Text",
              depends_on="eval:doc.tender_type=='Restricted'",
              mandatory_depends_on="eval:doc.tender_type=='Restricted'"),
            f("col_head", "", "Column Break"),
            f("estimated_total", "Estimated total", "Currency", read_only=1),
            f("tender_no", "Tender no", "Data"),
            f("publish_date", "Published on", "Date"),
            f("closing_date", "Closing date", "Datetime",
              description="Bids may not be recorded before this moment"),

            f("bond_section", "Bid bond", "Section Break"),
            f("bid_bond_required", "Bid bond required", "Check", default="1"),
            f("bid_bond_percent", "Bid bond percent", "Percent",
              depends_on="bid_bond_required"),
            f("col_bond", "", "Column Break"),
            f("tender_document", "Tender document", "Attach"),

            f("items_section", "Requested items", "Section Break"),
            f("items", "Items", "Table", options="AIG Sourcing Item"),

            f("bids_section", "Bids", "Section Break"),
            f("bids", "Bids", "Table", options="AIG Tender Bid"),
            f("item_rates", "Rates by item", "Table", options="AIG Offer Item Rate"),

            f("evaluation_section", "Evaluation (Koree Caalbaasii)", "Section Break"),
            f("bid_committee", "Bid committee", "Table", options="AIG Committee Member"),
            f("award_narration", "Award narration", "Small Text"),
            f("evaluation_document", "Evaluation document", "Attach"),

            f("status_section", "Status", "Section Break"),
            f("workflow_state", "Workflow state", "Link", options="Workflow State", read_only=1,
              hidden=1, no_copy=1),
            f("amended_from", "Amended from", "Link", options="AIG Tender", read_only=1,
              no_copy=1, print_hide=1),
        ],
        autoname="naming_series:",
        is_submittable=1,
        title_field="material_request",
        permissions=perms(
            "Purchaser", "Procurement and Director", "Tender Committee", "AIG CEO",
        ),
    )


# ---------------------------------------------------------------------------
# Model 42: the handover from procurement to accounts
# ---------------------------------------------------------------------------


def create_model_42():
    ensure(
        "AIG Model 42 Handover",
        [
            f("naming_series", "Series", "Select", options="MOD42-.YYYY.-",
              default="MOD42-.YYYY.-", reqd=1),
            f("purchase_order", "Purchase Order", "Link", options="Purchase Order", reqd=1,
              in_standard_filter=1),
            f("supplier", "Supplier", "Link", options="Supplier", read_only=1),
            f("company", "Company", "Link", options="Company", read_only=1),
            f("col_head", "", "Column Break"),
            f("procurement_method", "Procurement method", "Data", read_only=1),
            f("order_amount", "Order amount", "Currency", read_only=1),
            f("handover_date", "Handover date", "Date", reqd=1),

            f("receipts_section", "Goods receipts (Model 19)", "Section Break"),
            f("receipts", "Receipts", "Table", options="AIG Model 42 Receipt"),

            f("signature_section", "Signatures", "Section Break"),
            f("handed_by", "Handed over by", "Link", options="User"),
            f("col_sign", "", "Column Break"),
            f("received_by", "Received by", "Link", options="User"),

            f("remarks", "Remarks", "Small Text"),
            f("amended_from", "Amended from", "Link", options="AIG Model 42 Handover",
              read_only=1, no_copy=1, print_hide=1),
        ],
        autoname="naming_series:",
        is_submittable=1,
        title_field="purchase_order",
        permissions=perms("Purchaser", "Procurement and Director", "Accounts User"),
    )
