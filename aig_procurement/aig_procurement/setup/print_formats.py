# -*- coding: utf-8 -*-
"""
The two government forms the AIG manual names by number.

Model 19  the goods receiving note signed when the store accepts delivery
Model 42  the handover that moves the document set to the Accountant
"""

import frappe

STYLE = """
<style>
  .aig-form { font-family: Arial, Helvetica, sans-serif; color: #111; font-size: 12px; }
  .aig-form h2 { margin: 0; font-size: 17px; letter-spacing: .3px; }
  .aig-form .sub { color: #555; font-size: 11px; margin-top: 2px; }
  .aig-head { border-bottom: 2px solid #0f6b4f; padding-bottom: 8px; margin-bottom: 14px;
              display: flex; justify-content: space-between; align-items: flex-end; }
  .aig-no { text-align: right; font-size: 12px; }
  .aig-no b { font-size: 15px; color: #0f6b4f; }
  .aig-meta { width: 100%; margin-bottom: 14px; }
  .aig-meta td { padding: 3px 6px; vertical-align: top; }
  .aig-meta .k { color: #555; width: 120px; }
  table.aig-items { width: 100%; border-collapse: collapse; margin-bottom: 18px; }
  table.aig-items th { background: #f1f5f3; border: 1px solid #ccd5d1; padding: 6px;
                       text-align: left; font-size: 11px; }
  table.aig-items td { border: 1px solid #ccd5d1; padding: 6px; }
  .num { text-align: right; }
  .aig-sign { width: 100%; margin-top: 26px; }
  .aig-sign td { padding-top: 28px; border-top: 1px solid #888; width: 30%; font-size: 11px;
                 color: #555; }
  .aig-sign .gap { border: 0; width: 5%; }
</style>
"""

MODEL_19 = STYLE + """
<div class="aig-form">
  <div class="aig-head">
    <div>
      <h2>MODEL 19 &mdash; GOODS RECEIVING NOTE</h2>
      <div class="sub">Adama Investment Group &middot; {{ doc.company }}</div>
    </div>
    <div class="aig-no">
      Model 19 No<br><b>{{ doc.custom_model_19_no or doc.name }}</b>
    </div>
  </div>

  <table class="aig-meta">
    <tr>
      <td class="k">Supplier</td><td><b>{{ doc.supplier_name or doc.supplier }}</b></td>
      <td class="k">Received on</td><td>{{ frappe.utils.formatdate(doc.posting_date) }}</td>
    </tr>
    <tr>
      <td class="k">Purchase Order</td>
      <td>{% for row in doc.items %}{% if loop.first %}{{ row.purchase_order or "-" }}{% endif %}{% endfor %}</td>
      <td class="k">Store</td><td>{{ doc.set_warehouse or "-" }}</td>
    </tr>
  </table>

  <table class="aig-items">
    <thead>
      <tr>
        <th style="width:5%">#</th>
        <th style="width:45%">Item and specification</th>
        <th style="width:10%">UOM</th>
        <th style="width:10%" class="num">Qty</th>
        <th style="width:15%" class="num">Rate</th>
        <th style="width:15%" class="num">Amount</th>
      </tr>
    </thead>
    <tbody>
      {% for row in doc.items %}
      <tr>
        <td>{{ loop.index }}</td>
        <td><b>{{ row.item_name }}</b>{% if row.description and row.description != row.item_name %}
            <br><span style="color:#666">{{ row.description }}</span>{% endif %}</td>
        <td>{{ row.uom }}</td>
        <td class="num">{{ row.qty }}</td>
        <td class="num">{{ frappe.utils.fmt_money(row.rate, currency=doc.currency) }}</td>
        <td class="num">{{ frappe.utils.fmt_money(row.amount, currency=doc.currency) }}</td>
      </tr>
      {% endfor %}
      <tr>
        <td colspan="5" class="num"><b>Total</b></td>
        <td class="num"><b>{{ frappe.utils.fmt_money(doc.grand_total, currency=doc.currency) }}</b></td>
      </tr>
    </tbody>
  </table>

  <table class="aig-sign">
    <tr>
      <td>Received by (Store Keeper)</td>
      <td class="gap"></td>
      <td>Checked by (Procurement)</td>
      <td class="gap"></td>
      <td>Delivered by (Supplier)</td>
    </tr>
  </table>
</div>
"""

MODEL_42 = STYLE + """
<div class="aig-form">
  <div class="aig-head">
    <div>
      <h2>MODEL 42 &mdash; DOCUMENT HANDOVER</h2>
      <div class="sub">Procurement to Accounts &middot; Adama Investment Group</div>
    </div>
    <div class="aig-no">
      Model 42 No<br><b>{{ doc.name }}</b>
    </div>
  </div>

  <table class="aig-meta">
    <tr>
      <td class="k">Purchase Order</td><td><b>{{ doc.purchase_order }}</b></td>
      <td class="k">Method</td><td>{{ doc.procurement_method }}</td>
    </tr>
    <tr>
      <td class="k">Supplier</td><td>{{ doc.supplier }}</td>
      <td class="k">Order amount</td>
      <td><b>{{ frappe.utils.fmt_money(doc.order_amount) }}</b></td>
    </tr>
    <tr>
      <td class="k">Handover date</td><td>{{ frappe.utils.formatdate(doc.handover_date) }}</td>
      <td class="k">Company</td><td>{{ doc.company }}</td>
    </tr>
  </table>

  <table class="aig-items">
    <thead>
      <tr>
        <th style="width:8%">#</th>
        <th style="width:46%">Purchase Receipt</th>
        <th style="width:46%">Model 19 No</th>
      </tr>
    </thead>
    <tbody>
      {% for row in doc.receipts %}
      <tr>
        <td>{{ loop.index }}</td>
        <td>{{ row.purchase_receipt }}</td>
        <td><b>{{ row.model_19_no or "-" }}</b></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>

  {% if doc.remarks %}<p><b>Remarks:</b> {{ doc.remarks }}</p>{% endif %}

  <p style="font-size:11px;color:#555">
    Documents handed over: Purchase Order, Model 19 goods receiving note, supplier invoice
    and the approved sourcing file. Finance checks the three-way match before payment.
  </p>

  <table class="aig-sign">
    <tr>
      <td>Handed over by (Procurement)</td>
      <td class="gap"></td>
      <td>Received by (Accountant)</td>
      <td class="gap"></td>
      <td>Finance Head</td>
    </tr>
  </table>
</div>
"""


def ensure(name, doctype, html):
    if frappe.db.exists("Print Format", name):
        return
    frappe.get_doc(
        {
            "doctype": "Print Format",
            "name": name,
            "doc_type": doctype,
            "module": "AIG Procurement",
            "custom_format": 1,
            "print_format_type": "Jinja",
            "standard": "No",
            "html": html,
        }
    ).insert(ignore_permissions=True)


def create_all():
    ensure("AIG Model 19", "Purchase Receipt", MODEL_19)
    ensure("AIG Model 42", "AIG Model 42 Handover", MODEL_42)
