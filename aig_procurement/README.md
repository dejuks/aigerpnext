# AIG Procurement

An ERPNext app for Adama Investment Group, built from the AIG standard operating
procedure *Qajeelfama Hojii fi Adeemsa Bittaa*, which follows the Oromia
Construction Corporation (OCC) manual.

No amount is written into the code. Every limit, rate and count lives in
**AIG Procurement Settings**, so a change of policy is a change of setting.

---

## The logic

### Methods and bands

| Method | Oromo | Band | Rule |
|---|---|---|---|
| Direct Purchase | Bittaa Kallattii | below 20,000 | Buy on receipt; Model 19 if goods |
| Proforma | Bittaa Prifoormaa | 20,000 – 750,000 | At least 3 supplier offers, compared on an analysis |
| Open Tender | Caalbaasii Ifaa | above 750,000 | Published, bid bond required |
| Restricted Tender | Caalbaasii Murtaa'aa | any amount | Same as open, **no bid bond**; needs a written restriction reason |
| Unlimited Direct Purchase | — | any amount | **Off by default.** Not in the OCC manual |

The amount decides the method. A mismatch is refused at save with a message
naming the correct method. The two exceptional methods sit outside the bands and
are opened deliberately, not chosen by the purchaser.

### Approval chains

```
Proforma   Evaluation Committee  ->  Purchase Committee (3 signatures)  ->  Enterprise CEO
Tender     Bid Committee         ->  CEO                                ->  Record Office registers
Order      Direct -> Procurement;  everything else -> CEO
                                   (its committee already signed the sourcing document)
Receiving  Store Keeper -> Purchase Receipt = Model 19
Handover   Procurement -> Model 42 -> Accountant
Payment    three-way match -> taxes -> Finance
```

### Controls

- **Three-way match.** A purchase invoice needs a Purchase Order, a Model 19
  goods receipt, and matching quantity and rate. Enforced before submit.
- **Model 42.** No invoice is booked until the document handover exists.
- **Committee decisions belong to their member.** One person cannot sign three rows.
- **One winner, with a reason.** Rank is calculated by price, but the committee
  selects, and an award narration is required. A non-cheapest award is lawful
  when the technical result and the reason are recorded.
- **Bids are locked until the closing date.** Recording a bid early is refused.
- **Restricted tender waives only the bid bond**, and requires a written reason.
- **Supplier compliance.** An expired trade licence or tax clearance blocks the order.
- **Split purchases.** Repeated small requests for the same items by the same
  requester are detected and, optionally, blocked.
- **Direct purchase grounds** are a fixed list: Sole Source, Proprietary,
  Emergency, Repeat Order, Failed Tender. Free text is not accepted.

### Taxes recorded in settings

VAT 15%, VAT withholding 7.5%, withholding tax 3% with thresholds of 20,000 for
goods and 10,000 for services.

---

## What it installs

**Documents:** AIG Procurement Settings, AIG Proforma Analysis, AIG Tender,
AIG Model 42 Handover, and their child tables.

**Fields** on Material Request, Material Request Item, Purchase Order,
Purchase Receipt and Supplier, all prefixed `custom_`.

**Workflows** for Proforma Analysis, Tender and Purchase Order. An existing
active workflow is never replaced: if AIG already has one on a document type,
the new one installs switched off and the installer says so.

**Print formats:** AIG Model 19 (on Purchase Receipt), AIG Model 42.

**Theme:** AIG green and gold across the Desk and the portal, light and dark.

**Roles:** AIG Evaluation Committee, AIG Purchase Committee, AIG Internal
Auditor, plus any of the existing AIG roles that are missing.

---

## Install

```bash
cd ~/frappe-bench
bench get-app /path/to/aig_procurement
bench --site <your-site> install-app aig_procurement
bench build --app aig_procurement
bench --site <your-site> clear-cache
bench restart
```

Inside Docker, run the same commands in the backend container:

```bash
docker compose -f pwd.yml cp aig_procurement backend:/home/frappe/frappe-bench/apps/
docker compose -f pwd.yml exec backend bench --site frontend install-app aig_procurement
docker compose -f pwd.yml exec backend bench build --app aig_procurement
docker compose -f pwd.yml restart backend
```

Re-run the setup at any time without harm:

```bash
bench --site <your-site> execute aig_procurement.setup.install.after_install
```

## First steps after installing

1. Open **AIG Procurement Settings** and confirm the limits against the manual.
2. Assign the roles: Evaluation Committee, Purchase Committee, Tender
   Committee, Record Officer, Store Keeper.
3. Fill the licence and tax clearance expiry dates on each Supplier.
4. Run one purchase per method on a test site before using it live.

## Changing the colours

Edit the five values at the top of
`aig_procurement/public/css/aig.bundle.css`, then `bench build --app aig_procurement`.
