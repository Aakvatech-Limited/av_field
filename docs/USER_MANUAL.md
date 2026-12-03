# AV Field user manual

AV Field lets sales teams follow assigned routes, record customer visits and capture order requests on a phone. Prepare the phone online before the first trip. It can then save work offline and upload it to ERPNext when the connection returns.

- [Screenshot guide](#screenshot-guide)
- [Field agents](#field-agents)
- [Field managers](#field-managers)
- [Troubleshooting](#troubleshooting)

## Screenshot guide

The following screenshots were captured on **demo16** using a test customer and item. They illustrate the field agent workflow; screen details may differ depending on roles and site configuration.

| Step | Screenshot | What to check |
| --- | --- | --- |
| 1 | [Sign in](images/demo16-sign-in.jpg) | Use the account assigned the Field Agent role. |
| 2 | [Record a visit](images/demo16-visit.jpg) | Choose the customer, enter visit notes, and optionally capture location. |
| 3 | [Capture an order](images/demo16-order.jpg) | Select the customer, item and stock-unit quantity before saving locally. |
| 4 | [Verify sync](images/demo16-activity.jpg) | Check that Activity shows **Synced** and exposes **Open in ERPNext**. |

These four screenshots demonstrate sign-in, form entry and synchronization. Route publishing, individual route outcomes, offline reconnection, Geoapify optimization and draft Sales Order conversion are described below but **not shown as verified demo16 screenshots**.

## Field agents

### Prepare your phone

1. While online, open `/field` on your ERPNext site. In Desk, you can also use **AV Field → Open Offline App**.
2. Sign in with your Field Agent account. Open **Sync** and tap **Sync now**. Keep the app open until it confirms the download. Check that you can see the customers, items and published routes you need.
3. Use your browser's **Install app** or **Add to Home Screen** option if available. Open the installed app once while online, then verify that it reopens in airplane mode. Use the installed app offline. The `/field` redirect itself requires a connection.

![Demo16 ERPNext sign-in screen with email and password fields](images/demo16-sign-in.jpg)

*Demo16 sign-in screen opened from AV Field.*

### Work through a route

1. Open **Routes**, find the plan for your route date and follow the numbered stops.
2. Use **Open ordered directions** for a group of stops or **Navigate to outlet** for one stop. The downloaded plan works offline. Google Maps directions require a connection.
3. At the stop, tap **Record outcome** and choose the result below. You can also add the action taken, the next action and its date, or capture GPS.
4. Tap **Save outcome offline**. Check that the stop shows the result. The result reaches Desk after a successful sync.

| Stop status | When to use it | Required detail |
| --- | --- | --- |
| Pending | The stop is waiting for an outcome | None |
| Done | You completed the visit | Outcome |
| Skipped | You chose to bypass the stop | Reason |
| Not Done | You could not complete the visit | Reason |
| Postponed | The visit should move to another date | Reason and postponed date |

Tell your manager about postponed stops so they can add them to another plan. Use **Visit** if you also need a separate Field Visit record and **Order** if the customer asks to place an order.

### Record a visit or order request

#### Record a visit

1. Open **Visit**, select the customer, and add notes about the discussion or next step.
2. To attach GPS, tap **Capture current location**. Tap **Save visit on this device** when the record is ready.

![AV Field visit form filled in for a test customer on demo16](images/demo16-visit.jpg)

*Demo16 Visit form: select the customer, record the discussion, and save the visit on the device.*

#### Capture an order request

1. Open **Order** and select the customer.
2. Add items and enter quantities in each item's stock unit. Combine duplicate items on one line.
3. Add delivery instructions under **Order notes**, then tap **Save order on this device**.

![AV Field order request form with a test item and quantity on demo16](images/demo16-order.jpg)

*Demo16 Order form: enter item quantities and order notes before saving the request on the device.*

A saved order request goes to your manager after sync. The manager creates and reviews the draft Sales Order in ERPNext, which calculates prices and taxes.

### Sync and check your work

1. Reconnect, keep AV Field open and tap **Sync → Sync now**. The app also attempts to sync while open when connectivity returns.
2. Open **Activity**. **Pending** records are waiting to upload. **Synced** records have been acknowledged by ERPNext. **Rejected** records show a reason to resolve before using **Retry sync**.
3. Use **Open in ERPNext** when available. Access to the record depends on your ERPNext permissions.

![AV Field Activity showing a test visit and order request marked synced, with links to ERPNext](images/demo16-activity.jpg)

*Demo16 Activity after both test records synced to ERPNext.*

**Sync → Export device records** downloads a JSON copy of your local activity. Keep it in an approved location because it can contain customer information. AV Field cannot import the export. On a trusted device, use **Clear this account’s device data** only after all records have synced and you have exported any copy you need. Clearing browser storage through the browser can erase work that has yet to upload.

## Field managers

Open the **AV Field** workspace in Desk. Ask your ERPNext administrator to give field users the **Field Agent** role and read access to the Customers, Items and Addresses they need. Managers use **Field Manager** and their usual ERPNext User Permissions. People who convert order requests also need Sales Order creation and relevant master access.

### Set up route masters

1. In **Route Masters**, create a **Route Zone** if you group routes by sales area.
2. Open **Customers / Assigned Salespeople**. Set **Field Salesperson (User)** to the agent's login and set **Field Visit Frequency (Days)**. Use zero to disable the repeat-visit interval.
3. Open **Customer Visit Addresses**. Link each physical Address to its Customer, enable **Include in Field Sales Routes**, and place one point under **Field Sales Location**. Add visit duration, preferred hours, priority and instructions as needed. A customer can have multiple addresses.

### Plan, publish and review routes

| Planning method | What to do |
| --- | --- |
| One-off plan | Open **Daily Route Plans**, create a **Field Route Plan**, select the route date and assigned user, and add Customer and Address stops in sequence. Set **Plan Status** to **Published** when ready and save. |
| Recurring route | Open **Recurring Call Cycles**, create or open a **Field Call Cycle**, and maintain its weekday stops and sequence. Save, choose **Generate Daily Route**, select the date and use **Publish to Salesperson** when ready. |
| Geoapify | Set up **Geoapify Optimization Settings** with a server-side API key, starting Address, workday hours, stop limit and baseline credit budget. From **Daily Route Plans**, choose **Generate Optimized Route** and pick the salesperson and date. Add **Selected Addresses** for a smaller route or leave it empty to consider all eligible due stops. Review the sequence, estimated arrivals, distance and driving time before publishing. |

Call cycles and Geoapify use recent **Done** outcomes to determine whether stops are due again. Existing call cycles can still reference legacy outlets. Agents need to sync after you publish. For deeper configuration, see [Sales route planning](sales-route-planning.md) and [Geoapify setup](geoapify-mvp.md).

Use **Daily Route Plans** to review stop status and **Visit Outcome Log** to see the recorded reason, actions and follow-up date. Add postponed visits to a subsequent plan when appropriate. The **Operations Dashboard** shows activity and route counts and trends. Outcome totals include skipped and postponed visits.

### Convert an order request

1. In **Field Order Requests**, open the synced request and review the customer, items, stock-unit quantities and notes.
2. Choose **Create Draft Sales Order**, select the company and delivery date, then choose **Create Draft**.
3. Review the resulting draft in ERPNext, including its rates, taxes, terms and delivery details. Submit it through the usual ERPNext approval process. If the request already has a Sales Order, open the linked order.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| No customers, items or routes | Sync online using the correct account. Ask your manager to confirm access to the relevant masters and that the route is published and assigned to you. |
| The offline app will not reopen | Reconnect, open `/field` and wait for the offline shell and initial sync to finish. Reopen the installed app before going offline again. |
| Sign-in expired or the wrong account is shown | Sign in to ERPNext with the original account and reopen AV Field. Each account has its own device data. |
| Activity shows Rejected | Read the reason, ask your manager to fix the relevant permission or setup, then use **Retry sync**. For a stop that someone already resolved, contact your manager before recording anything else. |
| Geoapify could not optimize the route | Check the enabled Address points, visit windows, workday and budget. Retry with fewer **Selected Addresses**, or publish a manual route when needed. |
| Draft Sales Order creation reports a missing rate or validation error | Check company selling defaults, the item selling price and Sales Order permissions. Ask your ERPNext administrator to resolve any validation error before retrying. |
