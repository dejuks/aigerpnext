"""Turns the old UI scripts off (or back on) after they were migrated into this app."""

import json
import os

import frappe


def _manifest():
    path = os.path.join(os.path.dirname(__file__), "migration_manifest.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _set(disabled: bool):
    m = _manifest()
    changed = []
    for name in m["server_scripts"]:
        if frappe.db.exists("Server Script", name):
            frappe.db.set_value("Server Script", name, "disabled", 1 if disabled else 0)
            changed.append(("Server Script", name))
    for name in m["client_scripts"]:
        if frappe.db.exists("Client Script", name):
            frappe.db.set_value("Client Script", name, "enabled", 0 if disabled else 1)
            changed.append(("Client Script", name))
    frappe.db.commit()
    frappe.clear_cache()
    return changed


def disable_migrated_scripts():
    """Runs after install. Safe to run again."""
    return _set(True)


@frappe.whitelist()
def enable_migrated_scripts():
    """Rollback: turn the old UI scripts back on (then uninstall the app)."""
    frappe.only_for("System Manager")
    return _set(False)
