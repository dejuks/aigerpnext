# -*- coding: utf-8 -*-
"""
Who may touch which document.

The actors come straight from the AIG manual. Each one gets exactly the
documents its step of the process needs, and nothing else:

    Seektara / Requester      raises the need
    Garee Bittaa              runs the sourcing and drafts the order
    Koree Xinxalaa            evaluates the proformas
    Koree Bittaa (3)          approves the proforma award
    Koree Caalbaasii          evaluates the bids
    CEO Interpriizii          approves
    Kusaa Ragaa               registers
    Store Keeper              receives the goods, issues Model 19
    Accountant / Finance      books the invoice and pays
    Internal Auditor          reads everything, changes nothing

Permission level 1 holds the committee decision columns, so a member can
sign their own row while the purchaser cannot touch any of them.
"""

import frappe
from frappe.permissions import add_permission, update_permission_property

READ = {"read": 1}
WRITE = {"read": 1, "write": 1}
CREATE = {"read": 1, "write": 1, "create": 1}
SUBMIT = {"read": 1, "write": 1, "create": 1, "submit": 1}
CANCEL = {"read": 1, "write": 1, "create": 1, "submit": 1, "cancel": 1, "amend": 1}
AUDIT = {"read": 1, "report": 1, "export": 1}

PROFORMA = "AIG Proforma Analysis"
TENDER = "AIG Tender"
MODEL42 = "AIG Model 42 Handover"
SETTINGS = "AIG Procurement Settings"

# role -> list of (doctype, permissions, permlevel)
MATRIX = {
    "Purchaser": [
        ("Material Request", READ, 0),
        (PROFORMA, SUBMIT, 0),
        (TENDER, SUBMIT, 0),
        (MODEL42, SUBMIT, 0),
        ("Purchase Order", SUBMIT, 0),
        ("Request for Quotation", SUBMIT, 0),
        ("Supplier Quotation", SUBMIT, 0),
        ("Supplier", WRITE, 0),
        (SETTINGS, READ, 0),
    ],
    "Procurement and Director": [
        ("Material Request", CANCEL, 0),
        (PROFORMA, CANCEL, 0),
        (TENDER, CANCEL, 0),
        ("Purchase Order", CANCEL, 0),
        ("Supplier", CREATE, 0),
        (SETTINGS, READ, 0),
        # opens the exceptional methods on the request
        ("Material Request", WRITE, 1),
    ],
    "AIG Evaluation Committee": [
        (PROFORMA, WRITE, 0),
        (PROFORMA, WRITE, 1),      # may sign their own decision row
        ("Supplier", READ, 0),
    ],
    "AIG Purchase Committee": [
        (PROFORMA, WRITE, 0),
        (PROFORMA, WRITE, 1),
        ("Supplier", READ, 0),
    ],
    "Tender Committee": [
        (TENDER, WRITE, 0),
        (TENDER, WRITE, 1),
        ("Supplier", READ, 0),
    ],
    "AIG CEO": [
        ("Material Request", READ, 0),
        (PROFORMA, SUBMIT, 0),
        (TENDER, SUBMIT, 0),
        ("Purchase Order", SUBMIT, 0),
        ("Purchase Invoice", READ, 0),
        (SETTINGS, READ, 0),
    ],
    "AIG Enterprise Head": [
        ("Material Request", WRITE, 0),
        ("Purchase Order", READ, 0),
    ],
    "Record Officer": [
        ("Material Request", READ, 0),
        (PROFORMA, WRITE, 0),
        (TENDER, WRITE, 0),
        ("Purchase Order", WRITE, 0),
    ],
    "Store Keeper": [
        ("Purchase Order", READ, 0),
        ("Purchase Receipt", SUBMIT, 0),
        ("Stock Entry", CREATE, 0),
        (MODEL42, READ, 0),
    ],
    "Accounts User": [
        ("Purchase Order", READ, 0),
        ("Purchase Receipt", READ, 0),
        (MODEL42, WRITE, 0),
        (PROFORMA, READ, 0),
        (TENDER, READ, 0),
    ],
    "AIG Internal Auditor": [
        ("Material Request", AUDIT, 0),
        (PROFORMA, AUDIT, 0),
        (TENDER, AUDIT, 0),
        (MODEL42, AUDIT, 0),
        ("Purchase Order", AUDIT, 0),
        ("Purchase Receipt", AUDIT, 0),
        ("Purchase Invoice", AUDIT, 0),
        ("Supplier", AUDIT, 0),
        (SETTINGS, AUDIT, 0),
    ],
}

# Role profiles bundle the roles a person actually holds, so onboarding
# someone is one field instead of ten checkboxes.
PROFILES = {
    "AIG Requester": ["Employee"],
    "AIG Purchaser": ["Purchaser", "Purchase User"],
    "AIG Procurement Head": ["Procurement and Director", "Purchase Manager", "Purchase User"],
    "AIG Evaluation Committee Member": ["AIG Evaluation Committee"],
    "AIG Purchase Committee Member": ["AIG Purchase Committee"],
    "AIG Tender Committee Member": ["Tender Committee"],
    "AIG Executive": ["AIG CEO", "Purchase Manager"],
    "AIG Record Office": ["Record Officer"],
    "AIG Store": ["Store Keeper", "Stock User"],
    "AIG Finance": ["Accounts User"],
    "AIG Audit": ["AIG Internal Auditor"],
}


def apply_all():
    apply_matrix()
    create_profiles()


def apply_matrix():
    for role, entries in MATRIX.items():
        if not frappe.db.exists("Role", role):
            continue

        for doctype, rights, level in entries:
            if not frappe.db.exists("DocType", doctype):
                continue

            try:
                add_permission(doctype, role, level)
                for right, value in rights.items():
                    update_permission_property(doctype, role, level, right, value)
            except Exception:
                frappe.log_error(
                    title="AIG permissions",
                    message="Could not set {0} on {1} for {2}".format(level, doctype, role),
                )


def create_profiles():
    for name, roles in PROFILES.items():
        existing = [r for r in roles if frappe.db.exists("Role", r)]
        if not existing:
            continue

        if frappe.db.exists("Role Profile", name):
            continue

        frappe.get_doc(
            {
                "doctype": "Role Profile",
                "role_profile": name,
                "roles": [{"role": r} for r in existing],
            }
        ).insert(ignore_permissions=True)


# ---------------------------------------------------------------------------
# Optional: one test user per role, for walking a purchase end to end
#
#   bench --site <site> execute aig_procurement.setup.roles.seed_users
#
# Never run this on the live site. The password is the same for all of them.
# ---------------------------------------------------------------------------

TEST_USERS = [
    ("requester@aig.test", "Abebe", "Requester", "AIG Requester"),
    ("purchaser@aig.test", "Chaltu", "Purchaser", "AIG Purchaser"),
    ("procurement@aig.test", "Dereje", "Procurement", "AIG Procurement Head"),
    ("eval1@aig.test", "Eval One", "Committee", "AIG Evaluation Committee Member"),
    ("buy1@aig.test", "Buy One", "Committee", "AIG Purchase Committee Member"),
    ("buy2@aig.test", "Buy Two", "Committee", "AIG Purchase Committee Member"),
    ("buy3@aig.test", "Buy Three", "Committee", "AIG Purchase Committee Member"),
    ("tender1@aig.test", "Tender One", "Committee", "AIG Tender Committee Member"),
    ("ceo@aig.test", "Gemechu", "CEO", "AIG Executive"),
    ("record@aig.test", "Hawi", "Record", "AIG Record Office"),
    ("store@aig.test", "Ibsa", "Store", "AIG Store"),
    ("accounts@aig.test", "Jiregna", "Accounts", "AIG Finance"),
    ("audit@aig.test", "Kuma", "Audit", "AIG Audit"),
]

DEFAULT_PASSWORD = "AigTest@2026"


def seed_users(password=None):
    """Create one user per role, so each step can be tested as the right person."""
    password = password or DEFAULT_PASSWORD
    created = []

    for email, first, last, profile in TEST_USERS:
        if frappe.db.exists("User", email):
            continue

        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first,
                "last_name": last,
                "send_welcome_email": 0,
                "new_password": password,
                "user_type": "System User",
            }
        )

        if frappe.db.exists("Role Profile", profile):
            user.role_profile_name = profile

        user.insert(ignore_permissions=True)
        created.append(email)

    frappe.db.commit()

    print("Created {0} test users, password: {1}".format(len(created), password))
    for email in created:
        print("  " + email)

    return created
