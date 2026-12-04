# Fund Monitoring System — Chief Administrative Officer Manual

Dec 4, 2026 · @Redima

**Fund Monitoring System**

**Chief Administrative Officer Manual**

**Manual Version 1.0 · System Version 1.2.9**

**December 2026**

## Contents of This Guide

**1. Introduction**

- A. Overview
- B. Objectives
- C. CAO Role, Access and Permission
- D. System Features

**2. Getting Started**

- I. Log-in / Sign in
- II. The CAO Window
- III. System Navigation

**3. Monitoring**

- IV. Personnel Services
- V. MOOE
- VI. Capital Outlay
- VII. Fund Utilization

**4. Communication and Account**

- VIII. Messages and Notifications
- IX. Account and Logout
- X. Daily Activity

**Appendix A: Approvals**

## INTRODUCTION

### A. Overview

The Fund Monitoring System (FMS) is a Windows desktop application of the Financial Services Division of the National Museum of the Philippines (NMP). It records allotments, earmarks, obligations and disbursements, and shows how each division or office uses its budget.

This manual guides the **Chief Administrative Officer (CAO)** in using FMS. The CAO has a dedicated window, separate from the main FMS window. It shows, at a glance, how the year's allotments for Personnel Services, MOOE and Capital Outlay are being obligated and disbursed, and lets the CAO drill down from any allotment to its earmarks, obligations and disbursements.

The CAO window is for monitoring. It does not add, change or delete any record.

### B. Objectives

The CAO window helps the Chief Administrative Officer to:

- see the obligation and disbursement status of each allotment class without waiting for a printed report;
- spot Capital Outlay projects with low obligation or disbursement;
- trace any allotment down to its earmarks, obligations and disbursements;
- export the figures to Excel when needed;
- message the Budget Section and the Accounting Section directly.

### C. CAO Role, Access and Permission

The CAO window opens for an account that has the **Chief\_Administrative\_Officer** permission ticked. The Super Admin sets this in **Admin › Existing Users**. Accounts without it open the regular FMS main window instead.

In the CAO window, the CAO:

1. **can** view the Personnel Services, MOOE and Capital Outlay summaries;
2. **can** view every allotment by division, with its earmarks, obligations and disbursements;
3. **can** export allotments, obligations and disbursements to Excel;
4. **can** send and receive messages with FSD staff;
5. **cannot** add, edit or delete allotments, earmarks, obligations or disbursements; these are recorded by the Budget and Accounting Sections.

### D. System Features

1. **Allotment Class Summaries.** Charts for Personnel Services (PS, UACS 501), MOOE (UACS 502) and Capital Outlay (CO, UACS 506).
2. **Current-year Figures.** PS, MOOE and Fund Utilization show the current calendar year. Capital Outlay can show all years or one GAA year.
3. **Hover Details.** Pointing at a chart wedge, a bar or a long project name shows the exact amounts or full text.
4. **Drill-down.** From an allotment to its earmarks, then obligations, then disbursements.
5. **Excel Export.** Saves one allotment, or all allotments, with their obligations and disbursements.
6. **Messages and Notifications.** A bell shows new messages; the Messages view groups staff by FSD section.

## E. Getting Started

### I. Log-in / Sign in

1. **Open the application.** Double-click the **FundApp** shortcut on the desktop. FMS checks for a newer version first. If one is available, the **Update Available** message asks whether to install it now. The splash screen then appears.
2. **Enter your Username and Password.** On the **Login – Welcome Back** panel, type your FMS User ID or your PAMANA username in **Username**, and your password in **Password**. If your PAMANA account was activated in FMS, your password is your PAMANA password.
3. **Show Password.** Tick **Show Password** to show or hide what you typed.
4. **Remember Me.** Tick **Remember Me** to keep your username and password filled in on this computer. Leave it unticked on a shared computer.
5. **Click Confirm** to sign in, or **Cancel** to close the window.

If a field is empty, FMS shows *Please enter both username and password*. A wrong username or password shows *Invalid username or password.*

> Figure A – Log-in window (insert screenshot)

### II. The CAO Window

After login, the **Chief Administrative Officer – Fund Monitoring System** window opens in full screen (Figure B).

1. **Top Bar.** Shows *Chief Administrative Officer* on the left; the **🔔** notification bell and the red **Logout** button on the right (Figure B.1).
2. **Sidebar.** The menu on the left (Figure B.2).
3. **Working Area.** The selected view opens here. The **🏠 Home** view opens first and greets you: *Welcome, \<your name>! This is your dedicated CAO workspace.* (Figure B.3).

> Figure B – CAO window (insert screenshot)

### III. System Navigation

The sidebar has two groups (Figure C):

| Group | Button | Use it to |
| --- | --- | --- |
| MAIN | 🏠 Home | Return to the welcome page |
| MONITORING | 📑 Personnel Services | See how much of the PS allotment is obligated |
| MONITORING | 📑 MOOE | See the MOOE allotment, obligations and disbursements |
| MONITORING | 📑 Capital Outlay | Compare Capital Outlay projects |
| MONITORING | 📊 Fund Utilization | Browse allotments by division and drill down to their transactions |
| MONITORING | 📑 Messages | Message FSD staff |

Click a button to open its view; the active button turns green.

Personnel Services, MOOE and Capital Outlay load once, the first time you open them, and keep those figures while the window is open. To see the latest figures, **Logout** and log in again. Fund Utilization and Messages reload each time you open them.

> Figure C – CAO sidebar (insert screenshot)

## IV. Personnel Services

Click **📑 Personnel Services** (Figure D). The **Personnel Services Allotment Overview** pie chart covers PS allotments (UACS 501) of the current year.

1. **Read the chart.** The pie has two parts: **Issued Obligation** (blue) and **Unissued Obligation** (green), each with its percentage of the allotment.
2. **Read the totals.** The top-left corner shows **Total Allotment**, **Total Obligated** and **Remaining Allotment**.
3. **See the amount.** Point at a wedge to see its amount in pesos.

> Figure D – Personnel Services (insert screenshot)

## V. MOOE

Click **📑 MOOE** (Figure E). The **Maintenance and Other Operating Expenses Overview** covers MOOE allotments (UACS 502) of the current year.

1. **Choose the funding source.** Pick one in **Funding Source**, or **All**. The chart redraws.
2. **Read the chart.** The outer ring is the **Allotment**. Inside it, the wedges show:

| Wedge | Meaning |
| --- | --- |
| Disbursed (green) | Already paid out |
| Obligation Issued (purple) | Obligated but not yet disbursed |
| Unissued Obligation (orange) | Allotment not yet obligated |

3. **Read the totals.** The top-left corner shows **Total Allotment**, **Obligation Issued**, **Total Disbursed** and **Unissued Obligation**.
4. **See the rates.** Point at a wedge:
   1. **Disbursed** shows the amount and the **Disbursement Rate** (disbursed ÷ obligated);
   2. **Obligation Issued** shows the total obligated and the **Obligation Rate** (obligated ÷ allotment);
   3. **Unissued Obligation** shows the amount, the **Unutilized Rate**, and the **Ongoing Earmark** (amount earmarked in On-going PRs but not yet obligated).

If there is no MOOE allotment for the year and funding source, the chart shows *No allotment data*.

> Figure E – MOOE (insert screenshot)

## VI. Capital Outlay

Click **📑 Capital Outlay** (Figure F). **Capital Outlay Allotment by Project** shows one bar per CO project (UACS 506).

1. **Choose the year.** Pick **All Years** or one year in **GAA Year**. The year is the year the allotment was recorded.
2. **Read the totals.** **Allotment** and **Obligated** show the totals for the year chosen.
3. **Read the bars.** Each bar's height is the project's allotment, with the amount above it. Inside the bar are the **Obligation Issued**, **Disbursed** and **Undisbursed** percentages of the allotment. Below the bar are the UACS code and project name.
4. **See the details.** Point at a bar to see the **Division**, **Obligation Issued**, **Disbursed**, **Undisbursed** and **Unissued Obligation** amounts.
5. **Move around.** Projects are sorted from the highest obligation rate to the lowest, 6 per page. Use **Previous** and **Next**; the label shows *Page X of Y (N projects)*. Hold **Shift** and turn the mouse wheel to scroll sideways.

Projects at the end of the list have the lowest obligation rate; follow these up with the divisions concerned.

> Figure F – Capital Outlay (insert screenshot)

## VII. Fund Utilization

Click **📊 Fund Utilization** (Figure G). The **Allotment Breakdown** lists the current year's allotments by division.

### 1. Browse the Allotments

1. **Choose the class.** Click **All**, **PS**, **MOOE** or **CO**. **Grand Total** shows the total allotment for the class.
2. **Search.** Type in **Search Division, Project Description or UACS Code...**.
3. **Expand a division.** Divisions are listed from the largest allotment to the smallest, with their total. Click a division to show or hide its allotments: UACS Code, Project Description and Amount.
4. **Read long names.** Point at a project description to see it in full.

### 2. Drill Down to Transactions

Double-click an allotment to open its **Obligations** window. The title is the project name, with its **UACS** and **Total Allotment**.

1. **Summary cards.** **Allotment**, **Ongoing – Earmarked**, **Obligated** and **Disbursed**.
2. **Steps.** The bar *1 Allotment › 2 Earmarks › 3 Obligations › 4 Disbursements* shows where you are.
3. **Earmarks.** The table lists the allotment's earmarks: Date, Earmark No., Requisitionist, Particulars, Amount and Status. Use **◀ Previous** and **Next ▶**.
4. **Obligations.** Click an earmark to list its obligations under **Issued Obligation**: EN No., ORS/BURS No., Date Created, Payee, Particulars and **Remaining Amount** (not yet disbursed). The label shows the **Total Obligation**. Type in **Search** to find an earmark no., ORS/BURS no., date, payee, particulars or amount.
5. **Disbursements.** Click **🔍 View Disbursement** on an obligation. The **Disbursements – \<ORS/BURS No>** window shows **Total Disbursed** and each DV: DV No., Date, Particulars, Amount and Remarks. Type in the search box to find one. If there are none, it shows *No Disbursements Found*.

### 3. Export to Excel

1. In the **Obligations** window, click **📊 Generate Report**.
2. Under *What do you want to export?*, choose:
   1. **Selected only** – this allotment; or
   2. **All** – all allotments, obligations and disbursements.
3. Click **Export** and choose where to save the *Allotment Report* file. FMS shows *Report saved to: ...*

> Figure G – Fund Utilization and the Obligations window (insert screenshot)

## VIII. Messages and Notifications

### 1. Read and Reply to Messages

Click **📑 Messages** (Figure H). The page shows *Messages sent to your section*.

1. **Open a section.** The **FSD Sections** card lists:

| Section | Staff listed |
| --- | --- |
| Budget Section | Budget Staff users |
| Accounting Section | Disbursement Staff users |
| Others | Other users who have messaged you |

Each section shows how many staff it has. Click a section to show or hide its staff (▾ / ▴).

2. **Choose a staff member.** Click a name. The conversation opens, with *From: You* and *To: \<name>*. Until you choose one, the page shows *Select a staff to compose a message*.
3. **Reply.** Type in the **Reply** box and click **Send Reply ▶**. If there are no messages yet, the page shows *No messages yet. Type below and press Send Reply.*

> Figure H – Messages (insert screenshot)

### 2. Notifications

The **🔔** bell on the top bar shows the number of unread messages. It is checked every 5 seconds.

1. Click **🔔** to open **Notifications**.
2. Click a notification to open that conversation.
3. Click **Mark all as read** to clear the count, or **View all notifications** to open **Messages**.

If there is nothing new, the panel shows *No notifications yet*.

## IX. Account and Logout

1. **Log out.** Click the red **Logout** button on the top bar. FMS closes. To work again, start FMS and log in.
2. **No automatic logout.** The CAO window does not log out after a period of inactivity. Log out whenever you leave your computer.
3. **Password.** The CAO window has no Change Password option. To change your password, change it in PAMANA and ask the Super Admin to sync your account, or ask the Administrator.
4. **Up-to-date figures.** Personnel Services, MOOE and Capital Outlay keep the figures loaded when first opened. To see the latest figures, log out and log in again. Fund Utilization and Messages reload each time you open them.

## X. Daily Activity

1. Log in to FMS.
2. Check the **🔔** bell and answer messages from the Budget and Accounting Sections.
3. Review **Personnel Services**, **MOOE** and **Capital Outlay** for the obligation and disbursement rates.
4. In **Fund Utilization**, look into allotments with low utilization; drill down to their earmarks, obligations and disbursements.
5. Click **📊 Generate Report** when an Excel report is needed.
6. Click **Logout** at the end of the day.

## Appendix A: Approvals

The undersigned acknowledge that they have reviewed the User Manual and agree with the information presented within this document. Changes to this User Manual will be coordinated with, and approved by, the undersigned, or their designated representatives.

| Prepared by: | Reviewed by: |
| --- | --- |
| **\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** | **\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** |
| Name, Designation | Name, Designation |
| Financial Services Division | Financial Services Division |

Recommending Approval:

**ATTY. MA. ROSENNE M. FLORES-AVILA** Deputy Director-General for Administration

Approved by:

**JEREMY R. BARNS** Director-General
