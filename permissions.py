"""Permission query conditions migrated from UI Server Scripts."""

import frappe


# Server Script: Material Request Visibility (Permission Query on Material Request)
def material_request_visibility(user=None):
    user = user or frappe.session.user
    conditions = ""
    # Material Request Visibility (Permission Query)
    # Frappe provides: user  ->  you must set: conditions

    # Roles that see every Material Request
    FULL_VIEW_ROLES = [
        "System Manager",
        "Procurement and Property Director",
        "AIG Property & Procurement Admin",
        "Purchaser",
        "CEO",
        "AIG CEO",
        "Corporate Head",
        "Final Authority",
        "Record Officer",
        "General Store Manager",
        "Enterprise Head",
        "AIG Enterprise Head",
    ]

    # Roles that see their own requests plus those of people under them
    MANAGER_ROLES = [
        "Department Head",
        "AIG Department Head",
        "Team Leader",
        "AIG Project Manager",
    ]

    if user == "Administrator":
        conditions = ""
    else:
        roles = frappe.get_all(
            "Has Role",
            filters={"parent": user, "parenttype": "User"},
            pluck="role",
        )

        see_all = False
        for r in FULL_VIEW_ROLES:
            if r in roles:
                see_all = True

        if see_all:
            conditions = ""
        else:
            allowed_users = [user]

            is_manager = False
            for r in MANAGER_ROLES:
                if r in roles:
                    is_manager = True

            if is_manager:
                me = frappe.db.get_value("Employee", {"user_id": user}, "name")
                if me:
                    # walk down the Employee "Reports To" tree (up to 8 levels)
                    seen = [me]
                    frontier = [me]
                    depth = 0
                    while frontier and depth < 8:
                        rows = frappe.get_all(
                            "Employee",
                            filters={"reports_to": ["in", frontier]},
                            fields=["name", "user_id"],
                        )
                        frontier = []
                        for row in rows:
                            if row.name not in seen:
                                seen.append(row.name)
                                frontier.append(row.name)
                                if row.user_id and row.user_id not in allowed_users:
                                    allowed_users.append(row.user_id)
                        depth = depth + 1

            escaped = []
            for u in allowed_users:
                escaped.append(frappe.db.escape(u))

            conditions = "`tabMaterial Request`.owner in (" + ", ".join(escaped) + ")"
    return conditions
