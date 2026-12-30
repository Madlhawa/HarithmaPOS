# Harithma POS user guide

Harithma POS runs the counter at Harithma Service Center: it tracks every vehicle from arrival to "Done", bills customers, keeps stock, records money in and out, and handles staff attendance and payroll.

This guide explains every page, button and field. If you are new, read **Getting started** and **A typical day** first, then look pages up as you need them.

*Written for the version running at https://harithma.lk in December 2026.*

---

## Contents

1. [Getting started](#1-getting-started)
2. [A typical day](#2-a-typical-day)
3. [Dashboard](#3-dashboard)
4. [Service invoice screen](#4-service-invoice-screen)
5. [Service invoices list](#5-service-invoices-list)
6. [Item invoices (counter sales)](#6-item-invoices-counter-sales)
7. [Customers and vehicles](#7-customers-and-vehicles)
8. [Payments](#8-payments)
9. [Items (services and stock)](#9-items-services-and-stock)
10. [Purchase orders](#10-purchase-orders)
11. [Suppliers](#11-suppliers)
12. [Staff: attendance, payroll, advances, employees](#12-staff)
13. [Reports: Sales and Staff](#13-reports-sales)
14. [Setup: checklist, importing, wash bays, vehicle types, users, settings, audit log](#14-setup)
15. [Your account](#15-your-account)
16. [What customers see](#16-what-customers-see)
17. [How money and stock are worked out](#17-how-money-and-stock-are-worked-out)
18. [Common tasks and questions](#18-common-tasks-and-questions)
19. [Glossary](#19-glossary)

---

## 1. Getting started

### Signing in

Open **https://harithma.lk** and click **Staff sign in** (at the bottom of the page), or go straight to https://harithma.lk/app/login.

| Field | What to enter |
|---|---|
| Email | The email address your owner set up for you. |
| Password | Your password (at least 8 characters). |
| Keep me signed in for 30 days | Tick only on your own phone or computer: you stay signed in for 30 days. Leave it unticked on the counter computer and any other shared one: you are signed out when the browser closes, or after an hour with no page opened or button pressed (owners change the hour in Settings → General; 0 switches it off). The screen then goes back to sign-in by itself. |

**Forgot password?** Click it on the sign-in page, enter your email and press **Send reset link**. The email has a link that works for 30 minutes; it opens **Set a new password**, where you type the new password twice.

If your account has been switched off you will see a message saying so; ask an owner.

### Two kinds of users

| | Counter staff | Owner |
|---|---|---|
| Dashboard, service invoices, item sales | Yes | Yes |
| Move vehicles between stages, send SMS, print receipts | Yes | Yes |
| Add and edit customers and vehicles | Yes | Yes |
| Record money coming in | Yes | Yes |
| See items and prices | Yes (no cost price or margin) | Yes, with cost and margin |
| Void invoices, sales and orders; refund customers; archive customers, items and suppliers; delete vehicles | No | Yes |
| Record money going out, or reverse a payment | No | Yes |
| Items (add/change), purchase orders, suppliers | No | Yes |
| Staff (attendance, payroll, advances, employees) | No | Yes |
| Sales report, wash bays, users, settings | No | Yes |

Owners see extra sections in the menu. If a staff member opens an owner-only page they see "You don't have access", and an owner-only button simply isn't shown.

### The screen

- **Menu (left).** Grouped as *Counter*, *Stock*, *Staff*, *Reports* and *Setup*. On a phone it is behind the **Menu** button at the top.
- **Your name (bottom of the menu)** with your role, plus **Account** and **Sign out**.
- **Messages** appear at the top of the page after you save something: green = done, yellow = warning, red = not saved (the message says why).

### Typing conventions

- **Money** can be typed with or without commas: `2500`, `2,500` and `2500.00` are the same. Amounts are in rupees (Rs.).
- **Phone numbers** can be typed any way: `077 123 4567`, `0771234567` or `+94 77 123 4567`. They are stored as 9 digits and shown as `077 123 4567`.
- **Vehicle numbers** (plates) are up to 8 characters, e.g. `CAB-1234`. They show as yellow number plates throughout the app.
- **Search boxes** with a list underneath (vehicle, customer, item, employee, bay): start typing and **pick from the list**. Typing a name without picking it is not enough; the form will ask you to choose from the list.
- **Times** are Sri Lanka time.

---

## 2. A typical day

1. **Open the dashboard** and leave it open on the counter. It updates by itself within a few seconds of any change.
2. **A car arrives.**
   - First visit: **New customer and vehicle** → fill in name, phone and plate → **Save and start a service**.
   - Returning customer: **New service** → type the plate, owner name or phone and pick the vehicle.
3. **Choose the employee and wash bay** if you know them (both can wait until the vehicle goes in), type the mileage if you have it, note **what the customer asked for** (one request per line), and press **Open the invoice**.
4. **Add what you will charge for**: type "body wash", pick it from the list, press **Add**. Repeat for every service or item.
5. **Text the customer** (optional): **Text: started** sends them a link to follow the job.
6. **Move the car along** on the dashboard: **Start vacuuming → Start washing → Start polishing**.
7. **When it's finished:** click **Bill and finish** (or open the invoice), enter what the customer handed over in **Received now** and choose **Paid by**, and press **Complete and print receipt**. Press **Text: ready** first if you want to tell the customer.
8. **Counter sales** (a bottle of shampoo, no service): **Item sale** on the dashboard.
9. **Owners, end of day:** mark the **Attendance register**, glance at **Sales**, check **Items running low**.

---

## 3. Dashboard

*Menu → Dashboard.* The home page after signing in. It shows what is happening in the station right now and updates live: when anyone moves a vehicle, takes a payment or ticks a request (here, on the floor board or another computer), the board changes within a few seconds without reloading the page.

### Buttons at the top

| Button | What it does |
|---|---|
| **New service** | Opens the *New service* form (below) to start a job for a vehicle that is already registered. |
| **New customer and vehicle** | Registers a first-time customer and their vehicle, then opens *New service* with that vehicle already chosen. |
| **Item sale** | Starts a walk-in counter sale straight away (see [Item invoices](#6-item-invoices-counter-sales)). |
| **Floor board** | Opens the [floor board](#floor-board-supervisors-phone), the phone-friendly page for the supervisor on the floor. |
| **Record payment** | Records money in (or, for owners, out) that isn't from completing an invoice. Same form as on the [Payments](#8-payments) page. |

### Finish setting up

Shown only until the station has at least one wash bay, one employee and one item. Each link takes an owner to the page where they add it, and **Open the setup checklist** shows everything there is to set up (see [Setup](#14-setup)).

### Today's numbers

| Figure | Meaning |
|---|---|
| In the station now | Vehicles not yet Done. |
| Finished today | Vehicles marked Done today. |
| Collected today | Money in recorded today. |
| Paid out today *(owners)* | Money out recorded today. |
| Unpaid on finished jobs | What customers still owe on completed (billed) invoices. Click it to see those invoices. |
| Items running low | Stock items at or below the "running low" level (Settings → General). Click to see them. |

### On the floor

One column per stage: **Waiting, Vacuuming, Washing, Polishing** and **Done today**. Each card shows:

- the **number plate** (click it to open the invoice);
- the **time since it arrived**, which turns red after 2 hours (Done cards show the invoice number instead);
- customer, wash bay and employee;
- the bill so far;
- a button to move it on: **Start vacuuming**, **Start washing**, **Start polishing**, and in the Polishing column **Bill and finish**, which opens the invoice to take payment;
- in **Done today**, the amount (or how much is still unpaid) and **Open**.

### Wash bays

Each bay shows the vehicle in it and its stage, or **Free** with a **Start a service here** button that opens *New service* with that bay chosen.

### New service form

| Field | What to enter |
|---|---|
| Vehicle | Type the plate, owner's name or phone, then pick the vehicle. "First visit?" links to *New customer and vehicle*. |
| Employee doing the job | Optional. Pick from the list (click the box to see everyone), or leave it for later. |
| Wash bay | Optional. Pick from the list, or leave it for later. The job can't move to *Vacuuming* or *Washing* until it has a bay and an employee, or to *Polishing* until it has an employee. |
| Mileage now (km) | The odometer reading. Leave empty if you don't have it. |
| What the customer asked for | Optional. One request per line, for example *Full wash and vacuum*, *Check the AC smell*. Each line becomes a [checklist item](#customer-asked-for) on the invoice. |

**Open the invoice** creates the invoice in *Waiting* and opens the [service invoice screen](#4-service-invoice-screen). **Cancel** closes the form.

### New customer and vehicle form

| Field | What to enter |
|---|---|
| Customer name | Required. |
| Phone | Needed for SMS updates. |
| Vehicle number | Required, up to 8 characters, e.g. `CAB-1234`. |
| Vehicle type | Car, van, SUV and so on. It decides the price of services charged differently by type. |
| Make, Model, Year | Optional, e.g. Toyota, Axio, 2016. |

**Save and start a service** saves both and opens *New service* with the vehicle filled in.

### Floor board (supervisor's phone)

*Menu → Floor board*, or **Floor board** on the dashboard. A full-screen page for the person running the floor, built for a phone held in one hand; on a tablet or computer it shows all four columns side by side. Any signed-in user can use it. It updates live, within a few seconds of any change made anywhere, and keeps the tab you are on; the **↻** button at the top right reloads it at once. **‹** goes back to the dashboard.

The top bar shows how many vehicles are in the station and how many bays are free. On a phone, four tabs switch between the sections; the number on each tab is how many vehicles it holds. The phone remembers the last tab you used.

| Tab | What it shows |
|---|---|
| **Queue** | Vehicles waiting, oldest first, with **Bring into** *bay*. A vehicle with no bay or nobody assigned shows **Choose bay and bring in** instead, which opens the change sheet to pick them. |
| **Bays** | Each wash bay and the vehicle in it (vacuuming or washing). A free bay shows **Bring in** with the next waiting vehicle (one booked for that bay first, else the first in the queue), or **Start a vehicle here** when no one is waiting. |
| **Polishing** | Vehicles being polished, with **Ready to collect**. |
| **Ready** | Vehicles finished today, marked **To bill** (not completed at the counter yet), **To pay** or **Paid**. Tap one to open its invoice. |

**Each vehicle card** shows the plate, the time it has been in its current stage (red after 20 minutes waiting or 45 minutes in any other stage), the owner and vehicle, the stage, the bay, who is working on it and, when the customer asked for things, how many are ticked off (for example **1/3**). The big button moves it to the next stage in one tap: **Bring into** *bay* → **Start washing** → **Start polishing** → **Ready to collect**.

**Tap the card itself** (anywhere above the big button) to open the change sheet:

| Field | What it does |
|---|---|
| **Stage** | Any stage, including going back one if a button was pressed by mistake. **Ready** means finished. |
| **Wash bay** | Moves the vehicle to another bay. |
| **Working on it** | Changes the employee. The small number is how many vehicles that person already has on the floor. |
| **Customer asked for** | The customer's requests, if any. Tick each one when it's done; **Save** stores the ticks. |
| **Open invoice** | Opens the full service invoice (to add services and items, bill and complete). |
| **Save** | Saves the changes. |

**Add vehicle** (the round button, bottom right) opens the add sheet:

| Field | What it does |
|---|---|
| **Vehicle number** | Type the plate. Registered plates that match are listed: tap one. A plate typed in full is picked automatically. |
| **Owner's name, Phone** | Appear when the plate is new. Fill in the name (the phone is optional) and the customer and vehicle are registered at the same time. |
| **Wash bay** | The first free bay is chosen for you; **free** marks the empty ones. |
| **Who will work on it** | Needed only for **Start now**; **Later** leaves it empty for a queued vehicle. The number shows how many vehicles each person already has. |
| **Mileage now (km)** | Optional. |
| **What the customer asked for** | Optional. One request per line; each becomes a checklist item. |
| **Add to queue** | Puts it in the queue (Waiting). The bay and the person can be left as **Later** and chosen when it goes in. |
| **Start now** | Puts it straight into the chosen bay (Vacuuming). Refused if that bay already has a vehicle. |

Rules the board keeps:

- A bay holds one vehicle at a time. Bringing a vehicle into a busy bay is refused with a message naming the vehicle already there; move that one on, or choose another bay.
- A vehicle can only be on the floor once. Adding a plate that already has an open job shows where it is instead.
- **Ready to collect** asks first if any of the customer's requests are not ticked off, and lists them.
- **Ready to collect** does not bill the customer. The invoice still has to be completed and paid at the counter, which is why the Ready tab marks it **To bill** until then.
- The board never sends SMS. Texts go only from the buttons on the invoice screen.

---

## 4. Service invoice screen

Opened from a plate, **Open**, **Bill and finish**, or the [Service invoices list](#5-service-invoices-list). Everything about one visit is here.

**Header:** the number plate, customer and phone, invoice number (such as `INV-HW1-2701-00012` once completed; a draft shows `#` and a temporary number), when it was opened and how long ago, and the current stage. **Print** opens the print window for the invoice (LQ-350 layout) without leaving the page.

Adding, removing or changing the quantity of a line, and ticking customer requests, update that part of the page in place: the page doesn't reload or jump back to the top, and the bill totals on the right follow. The same goes for purchase order lines, the dashboard's stage buttons and the floor board.

### Customer asked for

The checklist at the top of the left side: what the customer asked for when the vehicle came in, so nothing is missed at handover.

- **Tick** the box next to a request when it's done (tick again to undo). It shows when it was done and by whom.
- **Add** a request with the box at the bottom, for example when the customer phones with something extra.
- **✕** removes a request that was noted by mistake.
- The heading shows how many are done; **All done** when every request is ticked. While some are open the panel has an amber edge.
- **Complete and print receipt** asks first if any request is not ticked off, and lists them.

### Kind of vehicle

The bar above the items shows which vehicle type's prices are used. If it asks **What kind of vehicle is it?**, tap the right one: it is saved on the vehicle for next time. Changing it on an open bill gives the items already added the price for the new type (only those with prices by vehicle type). A completed bill never changes.

### Adding services and items (left)

| Field | What to enter |
|---|---|
| Add a service or item | Type part of the name, e.g. "wash" or "oil", and pick it. |
| Quantity | Defaults to 1. Decimals are allowed for things like litres. The unit is shown next to it. |
| Extra discount | Optional amount off this line, on top of any automatic discount the item has. |

**Add** puts the line on the invoice. Stock items come off stock straight away; if there isn't enough in stock you get a message and nothing is added.

The table lists each line: item, quantity with **−** (one less) and **+** (one more), unit price, discount and amount. The bin button removes the line (after asking) and puts the stock back.

**Earlier visits of this vehicle** lists previous invoices with date, mileage and total; click a number to open it.

### Job panel (right)

| Field / button | What it does |
|---|---|
| Status | The stage: Waiting, Vacuuming, Washing, Polishing or Done. Change it and press **Save**. |
| Employee | Who is doing the job. |
| Wash bay | Which bay it is in. |
| Mileage now (km) | Odometer reading at this visit. |
| Next service in (km) | e.g. 5000. Shows "Next service due at …" once both mileages are filled in, for the service sticker. |
| **Text: started** | Sends the "service started" SMS with a link to the [customer status page](#16-what-customers-see). Changes to *Start SMS sent* once sent. |
| **Text: ready** | Sends the "service finished" SMS. Changes to *Ready SMS sent*. |

The SMS buttons are greyed out if the customer has no phone number or that text was already sent. If SMS is switched off or not set up in Settings, pressing one shows a message saying the text was not sent. SMS are only sent when you press these buttons, never automatically.

### Bill panel (right)

| Field / button | What it does |
|---|---|
| Subtotal / Discounts / Total | Worked out from the lines and the bill discount. |
| Paid / Balance to collect / Overpaid | Paid is the total of the payments recorded on the invoice. *Settled* means paid exactly; *Overpaid* means a refund is due (owners can refund it). |
| Bill discount | An amount off the whole bill. |
| Received now | What the customer hands over. Recorded only when you press **Complete**: if they give Rs. 5,000 for a Rs. 4,300 bill, type 5000 and the app records Rs. 4,300, notes the 5,000 handed over and tells you to give back Rs. 700 change. Leave it empty if they will pay later. **Save** never records money. |
| Paid by | Cash, Card, Bank Transfer or QR. (There is no *Credit*: an unpaid bill simply has a balance.) |
| **Complete and print receipt** | Completes the bill (and marks the job Done if it isn't yet), records the money received on the Payments page, and returns you to the dashboard with the print window open for the invoice (choose the LQ-350 and print). The message says how much change to give and anything still to pay. |
| **Save** | Saves the job and bill panels without completing. |
| **Void this invoice** *(owners)* | See [draft, completed and void](#draft-completed-and-void). |

### Taking a payment later

Once an invoice is completed, the **Received now** box and the **Complete** button are replaced by a list of **Payments** made on it. If money is still owed, a **Record payment** button appears:

1. Press **Record payment**. The amount is filled in with the balance; change it for a part payment.
2. Choose **Paid by** and, if you like, add a **Note** (a cheque number, say).
3. Press **Record payment**. The payment appears in the list, on the Payments page and in today's figures, and the balance goes down. When nothing is left, the bill shows *Settled* and the button goes away.

You cannot pay more than the balance: give change from the till. While a job is still in progress there is no **Record payment** button: enter the money in **Received now** and press **Complete**.

Owners also see **Refund** on a completed bill with money paid: it records money given back to the customer (money out), up to what was paid.

A payment recorded by mistake is put right on the Payments page with **Reverse** (owners).

### Draft, completed and void

Every service invoice, item sale and purchase order is in one of three states, shown as a tag next to its number and in the lists:

| State | What it means | What can change |
|---|---|---|
| **Draft** | Being put together. A job on the floor is a draft until the counter completes the bill, even once it is *Done*. | Everything: lines, quantities, discounts, customer or supplier. |
| **Completed** | Billed, by **Complete**. Shows who completed it and when. Money is taken against it with **Record payment**. | Only the job details (employee, bay, mileage, texts) and a supplier's invoice number. Items, prices and discounts are fixed. |
| **Void** | Cancelled by an owner, with a reason. It stays on record (invoice numbers never go missing) but counts nowhere: not on the boards, in Unpaid, or in reports. Its items went back into stock (a purchase order's came back off). | Nothing. |

**A completed bill is wrong** (wrong item, a discount forgotten): an owner voids it and a new one is made. **Void this invoice** (at the bottom of the right-hand side) asks why. If money has been paid on it, first **Refund** it (money really given back) or, for a payment entered by mistake, **Reverse** it on the Payments page; then void.

Nothing is ever deleted: drafts that are not needed are voided too ("customer left").

### Bill numbers

A bill gets its number when it is **completed**, for example `INV-HW1-2701-00012`:

- `HW1` is the **branch code** (Settings → Business details, owners). Changing it affects new bills only.
- `2701` is the year and month it was completed: January 2027.
- `00012` is the running number. It starts at 1 each month and has no gaps. Service invoices and item sales share it.

Until then a bill is a draft with a temporary number such as `#57`. A voided bill keeps its number. In the search boxes, type the whole number, `2701-12`, or just `12` (number 12 of any month).

### Two people on the same bill

If someone else changes a bill while you have it open, saving keeps both sets of changes. Only when you both changed **the same box** is your save refused: the page names the box and shows their change, so you can decide. **Complete** is also refused if the items changed since you opened the page: check the total and press it again.


---

## 5. Service invoices list

*Menu → Service invoices.* Every visit, newest first.

| Control | What it does |
|---|---|
| **New service** | Opens the full-page *New service* form (same fields as on the dashboard). |
| Search | Vehicle number, customer name or invoice number. |
| **All / In progress / To bill / Completed / Unpaid / Void** | Filters the list. *In progress* = job still on the floor; *To bill* = job finished but the bill not completed; *Unpaid* = completed with money still owed. The *Bill* column shows Draft, Completed or Void. |

Columns: number, plate, customer (with employee and bay), date, stage, total, and balance (red if owed, otherwise *Paid*). Click the number or plate to open it.

---

## 6. Item invoices (counter sales)

*Menu → Item invoices.* Sales of stock without a service, such as a bottle of oil.

| Button | What it does |
|---|---|
| **Walk-in sale** | Starts a sale with no named customer (shown as *Walk-in*) and opens it straight away. Also on the dashboard as **Item sale**. |
| **Sale to a customer** | Choose the **Customer** (name or phone) and press **Start the sale**. Useful when you want the sale on their record or they will pay later. |
| Search | Customer name or invoice number. |

The list shows number, customer, date and time, number of lines, total and balance.

### Item sale screen

The same **Add a service or item / Quantity / Extra discount / Add** row and lines table as the [service invoice](#4-service-invoice-screen), plus a **Bill** panel:

| Field / button | What it does |
|---|---|
| Customer | Optional. Pick a customer or leave empty for a walk-in. |
| Bill discount, Received now, Paid by | As on a service invoice. |
| **Complete and print receipt** | Records the payment and opens the print window for the 80 mm receipt. |
| **Record payment** | On a completed sale with money still owed: take the rest, in full or in part. See [taking a payment later](#taking-a-payment-later). |
| **Save** | Saves without completing. |
| **Print** | Opens the print window for the receipt without leaving the page. |
| **Void this sale** *(owners)* | See [draft, completed and void](#draft-completed-and-void). Once completed, the bill can't change. |

---

## 7. Customers and vehicles

*Menu → Customers.*

| Control | What it does |
|---|---|
| **Add customer** | Name (required), Phone, Email, Address. |
| Search | Name, phone or vehicle number. |
| Plate buttons | Each of the customer's vehicles. Click one to **edit the vehicle**, **Start a service** for it, or (owners) **Delete vehicle**. |
| **Add vehicle** | Adds a vehicle to that customer. |
| Pencil | Edit the customer. |
| Archive box *(owners)* | Archive the customer: they leave the list and search, and their invoices, payments and vehicles are kept. **Archived** at the top shows them, with **Restore**. Starting a job, a sale or a vehicle for them brings them back by itself. |

**Vehicle fields:** **Owner** (pick a customer, which also moves a vehicle to a new owner), **Vehicle number** (required, up to 8 characters), **Vehicle type** (decides prices), **Year**, **Make**, **Model**.

**Import** *(owners)* adds many customers and vehicles from a spreadsheet: see [Setup](#14-setup).

The special customer *Walk-in* is used for anonymous counter sales and cannot be archived.

---

## 8. Payments

*Menu → Payments.* The money ledger: every rupee in and out, newest first. Counter staff see customer payments and other income only.

Most entries are made for you: completing or paying an invoice, item sale or purchase order; paying a payslip; giving a salary advance. Each entry shows when and who recorded it, what it was for, its type and how it was paid. Cash handed over with change is shown under the entry.

**Entries are never edited or deleted.** A mistake is put right with a reversal: a new entry for the same amount the other way, so both stay on record and cancel out. Then record the right payment if needed.

| Control | What it does |
|---|---|
| **Record money in or out** (staff: **Record other income**) | For money that isn't an invoice, order or wage: see below. |
| **All / Money in / Money out**, **Every type** *(owners)* | Filter the list. |
| **Reverse** *(owners)* | Asks why, then adds the reversing entry. The original shows *Reversed by #…* and the reversal *Reverses #…*. If it was for an invoice or order, its balance goes back up; a reversed wage payment makes the payslip unpaid again; a reversed salary advance removes the advance (refused once payroll has taken it back: reopen that month first). A reversal can't itself be reversed. |

### Record money in or out

| Field | What to enter |
|---|---|
| What kind | *Expense* (money out, e.g. the electricity bill), *Other income* (money in that isn't a sale), *Owner withdrawal* or *Owner deposit*. Staff can record *Other income* only. |
| Amount (Rs.) | Required, above 0. |
| Paid by | Cash, Card, Bank Transfer or QR. |
| What was it for? | Required. |

Customer payments are taken on the invoice (**Complete**, **Record payment**), supplier payments on the purchase order, wages and advances under **Staff**, so balances, payslips and advances stay right.

**Types in the ledger:** Customer payment, Refund to customer, Supplier payment, Refund from supplier, Wages, Salary advance, Expense, Other income, Owner withdrawal, Owner deposit. *Collected* on the dashboard and in Sales is customer payments less refunds and reversals; *Paid out* is suppliers, wages, advances, expenses and withdrawals, less their refunds and reversals.

---

## 9. Items (services and stock)

*Menu → Items.* The price list: services (labour) and stock you sell.

| Control | What it does |
|---|---|
| **Add item** *(owners)* | Opens the item form. |
| **Import** *(owners)* | Adds many items from a spreadsheet: see [Setup](#14-setup). |
| Search | By name. |
| **All / Running low / Services** | Filters. *Running low* = stock at or below the level set in Settings. |
| Pencil / archive box *(owners)* | Edit, or archive: the item leaves the list and search and can't be sold or bought, while old invoices and its stock history are kept. **Archived** (next to *Services*) shows archived items, with **Restore**. |

Columns: item (with description and unit), **In stock** (red when low; *Service* for things without stock; click the figure to see the item's stock history), cost and margin *(owners only)*, price, and automatic discount.

### Item form

| Field | What to enter |
|---|---|
| Name | Required, e.g. "Engine oil 5W-30 (4 L)" or "Full wash and vacuum". |
| Description | Brand, grade or size. |
| Unit | Piece, Job, Litre, Bottle and so on. Use **Job** for services. |
| Keep count of stock (untick for services) | Tick for things on the shelf; untick for services. |
| Quantity in stock | How many you have now. Only for stock items. |
| Cost | What it costs you (labour/material estimate for services). Used for gross profit. |
| Price | What the customer pays. |
| Price by vehicle type | Optional, one box per type. Fill in only the types charged differently; empty means the normal price. Used on service invoices, never on item sales. |
| Discount % | Optional automatic discount on every sale, e.g. 10. |

Stock changes automatically: down when added to an invoice or sale, back up when a line is removed or an invoice is cancelled, and up when added to a purchase order. Editing the quantity here sets it directly (use this after a stock count). Stock can never go below zero: taking back a delivery that has partly been sold is refused until the count is corrected.

### Stock history

*Items → click a stock figure.* Every change to that item's stock, newest first: when, what happened (*Sold*, *Sale taken back*, *Bought in*, *Purchase taken back*, *Voided*, *Stock count*, *Opening stock*), with a link to the invoice, sale or purchase order, the change, the stock left after it, and who did it. A stock count shows the difference between what the system had and what you typed. History starts on 16 November 2026, with each item's stock on that day as its opening stock.

---

## 10. Purchase orders

*Menu → Purchase orders (owners).* Deliveries from suppliers. Adding items here increases stock.

| Control | What it does |
|---|---|
| **New purchase order** | Choose the **Supplier**, optionally type **Supplier's invoice no.**, press **Create purchase order**. |
| Search | Supplier, supplier invoice or order number. |

### Purchase order screen

| Field / button | What it does |
|---|---|
| Add an item, Quantity, Unit cost | Add what was delivered. Leave Unit cost empty to use the item's current cost, or type the price on the supplier's invoice; a new price also becomes the item's cost from then on. **Add** raises stock immediately. |
| − / + / bin | Change the quantity or remove a line (stock follows). |
| Supplier, Supplier's invoice no. | Can be changed. |
| Cost of items / Discount / To pay / Paid / Balance | The bill from the supplier. |
| Discount % | A discount the supplier gave on the whole order. |
| Paid now, Paid by | What you are paying the supplier now. Recorded only when you press **Complete**, and never more than the order total. |
| **Complete** | Saves and records **Paid now** as a supplier payment (money out). |
| **Pay supplier** | On a completed order with money still owed: shows the payments made so far and records another one (money out), in full or in part. It works like [taking a payment later](#taking-a-payment-later) on an invoice. |
| **Save** | Saves without recording payment. |
| **Void this purchase order** | See [draft, completed and void](#draft-completed-and-void); its items come back off stock. Once completed, only the supplier's invoice number can change. |

---

## 11. Suppliers

*Menu → Suppliers (owners).* Where you buy stock. **Add supplier** asks for Name (required), Phone and Address. The **Orders** column counts purchase orders; click it to see them. The archive box hides a supplier you no longer use (their orders are kept); **Archived** shows them, with **Restore**, and a new purchase order for them restores them by itself.

---

## 12. Staff

All staff pages are for owners. They live under **Staff** in the menu.

### 12.1 Attendance register

*Staff → Attendance.* One row per employee for one day. Mark it every day, ideally at closing time.

**Moving between days:** **‹ previous day**, the date box, **next day ›** and **Today**. Future days can't be marked. **Month view** opens the month grid. The line on the right shows the working hours and rules in use, with a **change** link to Settings.

| Column | What to enter |
|---|---|
| Status | **Not marked**, **Present**, **Half day**, **Leave**, **Absent** or **Day off**. |
| Leave type | For Leave and Half day: **Annual**, **Casual**, **Sick** or **No-pay**. A half day with no leave type is half no-pay. |
| In | Arrival time. Required for Present. |
| Out | Leaving time. Can be left empty until they go home; fill it in later and save again. |
| Worked out as | After saving: **Late …**, **Left … early**, **Overtime …** or *On time*. |
| Note | Anything worth remembering, e.g. "bus breakdown". |

- **Mark the rest present, 07:30–17:30** fills every *Not marked* row as Present with normal hours. Adjust any times, then **Save register**.
- Choosing **Leave, Absent or Day off** clears and greys out the time boxes.
- Setting a saved row back to **Not marked** and saving removes it.

**How the register works things out** (numbers from Settings → Staff and payroll):

- **Late:** arrived after work start plus the grace period. A 07:55 arrival with a 07:30 start and 10 minutes' grace is 25 minutes late.
- **Left early:** left before work end.
- **Overtime:** stayed at least the overtime minimum past work end; then all the minutes past work end count.
- **Lateness, leaving early and short leaves are recorded for your information only. They do not reduce pay.**

**Short leaves** (bottom of the page): time away during the day, e.g. 11:00–12:15 to the bank. Pick the **Employee**, **Left at**, **Back at** and an optional **Reason**, then **Add short leave**. The list shows each one with its length; the bin removes it.

### 12.2 Month view

*Attendance → Month view.* One row per employee, one square per day:

| Square | Meaning |
|---|---|
| **P** green | Present |
| **½** teal | Half day |
| **L** blue | Leave (hover for the type) |
| **A** red | Absent |
| **–** grey | Day off |
| Dashed outline | Not marked |
| Faded | A future day, or before the employee joined |
| Small orange dot | Late or left early that day |

Hover a square for times and details; click it to open that day's register. The right-hand columns total **Worked**, **Paid leave**, **No-pay**, **Late** (count and total time), **Short leaves** and **Overtime**. "N not marked" under a name shows days still to fill in. Use **‹ / ›** to change month.

### 12.3 Payroll

*Staff → Payroll.* One month at a time; it opens on last month. Use **‹ / ›** to change month.

**Draft (before finalising).** Nothing is saved until you finalise. Each employee has a card:

- **Left:** days worked, paid leave, no-pay days, not-marked days, late arrivals, short leaves and overtime for the month.
- **Middle (you can change):**

  | Field | What to enter |
  |---|---|
  | Allowances (Rs.) | Extra pay this month, e.g. an incentive. Counts towards EPF. |
  | Other deductions (Rs.) | Anything else to take off, e.g. a breakage. |
  | Note on payslip | Printed on the payslip. |
  | Take back advances | Each open salary advance, ticked by default. Untick to leave it for a later month. |

- **Right:** the payslip so far, showing salary or days × day rate, no-pay, overtime, allowances, gross, EPF 8%, advances, other deductions, **Net pay**, and the employer's EPF 12% + ETF 3%.

Warnings at the top tell you if register days are **not marked** (unmarked days are not paid to daily staff and not deducted from monthly staff) or if the month isn't over yet.

| Button | What it does |
|---|---|
| **Recalculate** | Updates every card with the amounts you typed. Saves nothing. |
| **Finalise payroll** | Saves the payslips (after asking). Ticked advances are marked as taken back. Refused if anyone's net pay would be below zero. |

**Finalised.** The page shows totals (net pay to hand over and how much is still to pay, gross, EPF to send, ETF to send, advances taken back) and one row per employee:

| Button | What it does |
|---|---|
| **Pay** (with Paid by) | Records the net pay as a wage payment (money out) after asking. The row then shows *Paid* and the date. |
| **Payslip** | Opens the printable A5 payslip in a new tab. |
| **Reopen as draft** | Only while nobody is paid: removes the payslips so you can change and finalise again. Advances it took back become open again. |

To change a month after paying someone: reverse their wage payment on the Payments page (the payslip becomes unpaid), then reopen.

Who is on a month's payroll: employees marked *Working here* who have a salary or day rate set (or have register entries), and who had joined by the end of that month.

### 12.4 Payslip

A printable A5 page with the business name, employee details and EPF number, attendance (days worked, paid leave, no-pay, late arrivals, short leaves, overtime), earnings, deductions, **net pay**, the employer's EPF and ETF, the note, which advances were taken back, the payment date, and signature lines. Use **Print**, then **Close**.

### 12.5 Salary advances

*Staff → Salary advances.* Money given before payday.

| Field | What to enter |
|---|---|
| Employee | Who received it. |
| Amount (Rs.) | Required. |
| Date | When it was given (not in the future). |
| Paid by | Cash, Card, Bank Transfer or QR. |
| Note | Optional. |

**Record advance** saves it and records the money out on the Payments page. **Not yet taken back** shows what each person still owes. The list (**Open** or **All, including taken back**) shows each advance with its status. *Taken back, Oct 2026* links to the payslip that recovered it. An open advance can be deleted with the bin, which also deletes its payment.

### 12.6 Employees

*Staff → Employees.* **Working here / Everyone** filters out people who have left. Click a name (or the person icon) to open their page; the pencil edits; the door icon marks someone as left. Nobody is deleted: their invoices, attendance and pay stay on record, and they drop out of the employee pickers. If they come back, tick *Active* on the edit form.

| Field | What to enter |
|---|---|
| Name | Required. |
| Designation | e.g. Washer, Detailer. |
| Phone | Optional. |
| Joined date | Payroll ignores months before this and pro-rates the first month. |
| Paid | **Monthly salary** or **Daily wage**. |
| Monthly salary or day rate (Rs.) | The salary, or the rate per day worked. |
| EPF number | Printed on payslips. |
| Pay EPF and ETF | Untick for casual workers who aren't registered. |
| Working here | Untick when someone leaves. Keeps their history and removes them from the register and payroll. |
| Address | Optional. |

### 12.7 Employee page

Shows the pay set-up and five summary tiles: pay, this month so far, late this month, overtime this month, and advances still to take back (with a **Give an advance** link). Below that:

- **Leave in this year:** annual and casual leave used against the allowance, with days left, plus sick and no-pay days taken.
- **Last 14 register entries:** each links to that day's register.
- **Salary advances:** with status.
- **Payslips:** each month, gross, net and whether it's paid.

**Register** opens today's register; **Edit details** opens the Employees list filtered to this person.

---

## 13. Reports: Sales

*Reports → Sales (owners).*

**Period:** **Today, Last 7 days, Last 30 days, This month, Last month, Last 90 days**, or pick **From** and **To** dates and press **Show**. Every number is compared with the period of the same length just before. Changes show in green (better) or red (worse); for money owed, discounts and time per job, going down counts as better. Very large jumps show as "×N".

| Tile | Meaning |
|---|---|
| Revenue | Sales after discounts: finished services plus item sales. The bar splits services from item sales. |
| Gross profit | Revenue minus the cost of what was sold (not wages or bills), with the margin %. |
| Jobs done | Finished services, plus the number of counter sales. |
| Average job | Revenue per finished service. |
| Collected | Money actually received in the period (including for older sales). |
| Still owed | Unpaid on the period's sales. |
| Customers | How many were served, how many were new, and the share who came back. |
| Average time per job | From arrival to Done. |
| Discounts given | Total discounts and their share of the price before discounts. |

**Charts and tables:**

- **Revenue by day / by week** (weekly for periods over 9 weeks): services and item sales stacked. Hover a column for the figures; **Show as a table** lists every value.
- **What earned the money:** services and items ranked by revenue (hover for quantity, share and profit).
- **How customers paid:** share by payment method.
- **When vehicles arrive:** day-of-week × hour heatmap; darker means busier (average per week for longer periods). Use it for staffing.
- **Staff:** jobs, revenue and average time per employee.
- **Wash bays:** jobs, revenue and share per bay.
- **Top customers:** the top 10 by spend, with visits and last visit.
- **Still owed:** the oldest unpaid sales; click to open them.

### Staff report

*Reports → Staff (owners).* How the team is doing over any period, for **Everyone** or one employee (pick in the box next to the dates, or click a name in the scorecard). The period buttons, dates and "vs previous" comparisons work as on the Sales report.

| Tile | Meaning |
|---|---|
| Attendance rate | Days worked ÷ working days marked (days off don't count; a half day is 0.5). The bar splits worked, leave and absent. |
| Punctuality | Arrivals within the grace period ÷ all arrivals with a time. |
| Late arrivals | How many, and the total time; also how often people left early. |
| Absences | Days absent without leave. |
| Leave taken | Days of leave, split into paid and no-pay. |
| Short leaves | How many, and the total time away. |
| Overtime | Total overtime in the period. |
| Jobs done | Finished services assigned to staff, with revenue per day worked. |
| Advances given | Salary advances in the period, and how much is still to take back. |

A yellow warning appears if register days are **not marked**: those days are left out of every rate, so fill them in first for a true picture.

- **Who was in:** a column per day (per week for long periods) stacked by Present, Half day, Leave and Absent. Hover for numbers, or open **Show as a table**.
- **When people arrive:** how early or late arrivals are, against the start time. Late bands are orange.
- **Late arrivals by weekday:** the share of each weekday's arrivals that were late; the worst day is orange.
- **Scorecard:** one row per employee, covering attendance and punctuality (with small bars), late arrivals, absences, leave, short leaves, overtime, jobs, revenue, revenue per day worked, average job time and advances still owed. Click a name to see the report for just that person.
- **Staff cost by month:** gross pay plus employer EPF and ETF for the last six months, from finalised payrolls only.
- **Leave used this year:** annual and casual leave used against the allowance, plus sick and no-pay days, for everyone working here.
- **Salary advances given in this period,** with whether each has been taken back.

---

## 14. Setup

### Checklist

*Setup → Checklist (owners).* Everything to set up, with what is done, what is **Needed** before the first bill (wash bays, employees, services with prices) and what is optional.

### Importing from a spreadsheet

*Checklist → Import a spreadsheet, or **Import** on the Items and Customers pages (owners).*

1. **Download the template** (Excel). Fill in its first sheet; the second has examples. Yellow headings are needed.
   - **Items:** one row each. Leave *Quantity in stock* empty for a service. There is a *Price for …* column for each vehicle type.
   - **Customers:** one row per vehicle. For someone with two, repeat the name and phone.
2. Choose the file and press **Check the file**. Nothing is saved; it says what would be added, or lists every row to fix.
3. Choose it again and press **Import**.

If any row has a problem, nothing is saved. Items and vehicles already in the system are left exactly as they are, so sending a file twice does no harm. Up to 2,000 rows at a time, .xlsx or .csv.

### Vehicle types

*Setup → Vehicle types (owners).* The kinds of vehicle you charge differently for. It starts with Motorbike, Three-wheeler, Car, Van and SUV: rename, add or delete to match your price list. A type in use by a vehicle or a price can't be deleted. The prices themselves are on each item.

### Wash bays

*Setup → Wash bays (owners).* **Add wash bay**: Name (required, e.g. "Bay 1" or "Lift"), Capacity (tons), Remarks. Bays appear on the dashboard and in every *Wash bay* list.

### Users

*Setup → Users (owners).* Who can sign in. The table shows name, role, status and when they were added; the pencil edits. The box at the bottom explains what each role can do.

**Add user:** Name, Email, Password and Confirm password (at least 8 characters), **Role** (*Counter staff* or *Owner*), then **Add user**.

**Edit user:** Name, Email, Role, **Can sign in** (untick to switch an account off; they are signed out on their next click), and optionally a **New password** with confirmation (leave empty to keep the current one). There must always be at least one active owner, and you can't switch yourself off.

### Settings

*Setup → Settings (owners).* Each section has its own **Save** button. Values that were never saved here come from the server's configuration, and the page says so.

**Business details:** Business name, Address and Phone, as shown on receipts, payslips, the customer status page and SMS texts.

**Email** (used for password-reset emails): SMTP server, Port (usually 587 for STARTTLS, 465 for SSL), Security, Username, Password (saved encrypted; leave empty to keep it, tick **Remove it** to clear it), Send from. **Send a test email** checks the saved settings.

**SMS (notify.lk):**

| Field | What it does |
|---|---|
| Send SMS to customers | The main switch. Off = the Text buttons are disabled. |
| notify.lk user ID, notify.lk API key | From your notify.lk account. The key is saved encrypted. |
| Sender ID | The name customers see (approved on notify.lk, up to 11 characters). |
| Service started text, Service finished text | The messages. You can use `{customer}`, `{vehicle}`, `{business}` and `{link}`. |

**Send a test SMS** sends one text to the number you type (uses one credit).

**Receipt printing:** *Open the print window when an invoice is completed* (on by default). Switch it off if invoices are usually completed on a phone or tablet away from the printers; **Print** on the invoice still works. See [receipt printing](#receipt-printing).

**Staff and payroll:**

| Setting | Default | Meaning |
|---|---|---|
| Work starts / Work ends | 07:30 / 17:30 | Normal hours, used for late, early and overtime. |
| Grace period (minutes) | 10 | Arrivals within this aren't late. |
| Overtime starts after (minutes) | 30 | Staying on less than this isn't overtime. |
| Annual leave / Casual leave (days a year) | 14 / 7 | Allowances shown on the employee page. |
| Monthly salary per day: divide by | 30 | A no-pay day takes salary ÷ this. |
| Monthly salary per hour: divide by | 240 | Hourly rate for monthly staff overtime. Daily staff: day rate ÷ normal hours. |
| Overtime pay rate (%) | 150 | 150 = time and a half. |
| EPF from the employee / employer (%) | 8 / 12 | |
| ETF from the employer (%) | 3 | |

**General:** **Running low at** (the stock level that counts as low) and **Customer status link works for (hours)** (how long the link in the "started" SMS keeps working).

### Receipt printing

Receipts print from the browser on the counter computer, through Chrome's print window. There are two printers:

| What | Printer | Paper |
|---|---|---|
| Service invoices | Epson LQ-350 (dot matrix) | Continuous paper. Choose its paper size in the print window. |
| Item sales | Xprinter (80 mm thermal) | 80 mm roll. |

- **Complete and print receipt** opens the print window straight away; so does **Print** on an invoice. Choose the printer and press **Print**. Chrome remembers the last printer chosen, so check it when switching between a service invoice and an item sale.
- In the print window, under *More settings*, set **Margins** to *Default* and turn off **Headers and footers** once; Chrome remembers both.
- Invoices completed on a phone open the print window on that phone. Reprint from the counter computer with **Print**, or switch the window off in Settings.

### Audit log

*Menu → Setup → Audit log* (owners only). A record of every change to money and access: who made it, when, and what it was before.

| Tab | What is recorded |
|---|---|
| **Prices** | An item's price, cost, discount % or name changed; items added (with their price) or archived. |
| **Discounts** | Bill discounts on service invoices and item sales, discount % on purchase orders, and extra discounts on lines (when added or changed). |
| **Payments** | Every payment and reversal added, with its amount, direction, method and type (payments can't be changed or deleted). |
| **Deletions** | Voided invoices, item sales and purchase orders (with the reason), lines removed from drafts, and anything deleted: users and salary advances, with what they held. |
| **Staff and pay** | An employee's pay rate, monthly/daily, EPF or active status; salary advances; allowances and other deductions on payslips. |
| **Users and settings** | User roles, active status and email; every Settings change. Passwords and API keys show only as *(hidden)*. |

- Each row shows when, who (*System* for changes made by the server itself), what (a link opens it while it still exists), and the change: the old value struck through and the new one in bold.
- Search by invoice number, item name or amount, and pick one person under **Anyone** to see only their changes.
- Rows can't be edited or deleted from the app. Changes made before 15 November 2026 were not recorded.

---

## 15. Your account

*Account* (under your name at the bottom of the menu). Change your **Name**, **Email**, **Profile picture** (JPG or PNG) and **Theme** (*Light* or *Dark*), then **Save account**. Owners also see **Manage users**. **Sign out** is next to Account.

---

## 16. What customers see

- **Home page (https://harithma.lk):** the public website with services, how it works, contact details and a map. Contact details come from Settings → Business details.
- **Status page:** the link in the "started" SMS. It shows the vehicle plate, where it is (Waiting → Vacuuming → Washing → Polishing → Done, updating every minute) and the bill so far. The link stops working after the number of hours set in Settings.
- **Service invoice** (LQ-350): business details, invoice number and date, customer and phone, vehicle, current mileage and the mileage for the next service, the numbered lines with discounts, totals, what was paid, and the balance or change.
- **Item sale receipt** (80 mm): business details, sale number and date, customer, the lines, totals, what was paid and change.

---

## 17. How money and stock are worked out

**Invoice totals**
- Line amount = quantity × unit price − the item's automatic discount % − any extra discount.
- **Rounding:** every amount is rounded to the cent when it is worked out, halves up (2.345 → 2.35): each line's price, discount and cost, each payroll figure, each payment. Totals add up those rounded amounts, so a bill always adds up on paper.
- **Total** = sum of lines − bill discount.
- **Paid** = the invoice's payments, less refunds and reversals. Nothing else changes it.
- **Balance** = total − paid. Positive means still to collect; negative means overpaid (refund due).
- Money handed over above the balance is change: only the balance is recorded, and the amount handed over is noted on the payment.

**Stock**
- Goes down when a stock item is added to an invoice or sale, and back up when removed or cancelled.
- Goes up when added to a purchase order, and down when removed from one.
- You can't sell more than you have; the app says how many are left.

**Payroll** (with the default settings)
- **Monthly staff:** salary − salary ÷ 30 per no-pay day. The month they join is pro-rated by calendar days.
- **Daily staff:** day rate × days worked (half days count 0.5). Leave is not paid to daily staff.
- **No-pay days:** absent days, no-pay leave, and the unpaid half of a half day without a paid leave type.
- **Overtime:** hours × hourly rate × 150%.
- **EPF and ETF:** worked out on salary − no-pay + allowances (not overtime). Employee EPF 8% comes off pay; employer EPF 12% and ETF 3% are on top.
- **Net pay** = gross − EPF 8% − advances taken back − other deductions.
- **Lateness and short leaves never change pay.**

---

## 18. Common tasks and questions

**A customer will pay later.** Complete the invoice with **Received now** empty (or what they paid now). It shows under *Unpaid on finished jobs* and in **Service invoices → Unpaid**. When they pay, open the invoice and press **Record payment**.

**A payment was entered wrongly.** Owners: Payments → **Reverse** on that entry, say why, then record the right one.

**I added the wrong item.** Use the bin on that line, or **−** to reduce the quantity. Stock is put back.

**The customer's vehicle has a new owner.** Customers → click the plate → change **Owner** → **Save vehicle**.

**Refund.** Owners: record a payment, **Money out**, linked to the invoice, with a note.

**A staff member forgot to clock out.** Open that day's register, fill in **Out**, and **Save register**.

**Someone has left.** Employees → pencil → untick **Working here**. Users → edit → untick **Can sign in** if they had an account.

**Payroll is wrong after finalising.** If nobody is paid yet, **Reopen as draft**. If someone is paid, reverse their wage payment on Payments first, then reopen.

**Prices changed.** Items → pencil → change **Price**, the prices by vehicle type, and **Cost**. Existing invoices keep the old prices.

**The SMS buttons are greyed out.** The customer has no phone number (add one on the Customers page), or that text was already sent. If a text fails, the message at the top says why: often SMS is switched off or not set up in Settings.

**The receipt didn't print.** Check the right printer was chosen in the print window and that it is on and has paper, then press **Print** on the invoice. If no print window opened after Complete, the setting may be off (Settings → Receipt printing).

**I can't see a page my colleague can.** It is owner-only. Ask an owner.

**Something says "Choose … from the list".** Type in the box and click an entry in the list that appears.

---

## 19. Glossary

| Term | Meaning |
|---|---|
| Service invoice | One visit of a vehicle, from arrival to Done. |
| Item invoice / item sale | A counter sale of stock without a service. |
| Walk-in | A counter sale with no named customer. |
| Stage / status | Waiting, Vacuuming, Washing, Polishing, Done. |
| On the floor | Vehicles currently in the station. |
| Gross / net (invoices) | In the database "gross price" is what the customer owes after discounts. |
| Gross pay / net pay | Pay before / after deductions. |
| No-pay day | A day not paid to monthly staff (absent, no-pay leave). |
| Short leave | Time away during a working day; tracked, not deducted. |
| Salary advance | Money given before payday, taken back on payroll. |
| EPF / ETF | Employees' Provident Fund (8% employee + 12% employer) and Employees' Trust Fund (3% employer). |
| Purchase order | A delivery from a supplier; it adds stock. |
| Running low | A stock item at or below the level in Settings. |
