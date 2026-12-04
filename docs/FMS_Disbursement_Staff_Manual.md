# Fund Monitoring System — Disbursement Staff Manual

Dec 4, 2026 · @Redima

**Fund Monitoring System**

**Disbursement Staff Manual**

**Manual Version 1.0 · System Version 1.2.9**

**December 2026**

## Contents of This Guide

**1. Introduction**

- A. Overview
- B. Objectives
- C. Disbursement Staff Role, Access and Permission
- D. System Features

**2. Getting Started**

- I. Log-in / Sign in
- II. Main Window
- III. System Navigation

**3. Disbursement UI (Disbursement Staff Interface)**

- IV. Disbursements
- V. BFAR1 Disbursement

**4. Other Modules**

- VI. Dashboard
- VII. Division Allotments
- VIII. Messages and Support Inbox
- IX. Account Options
- X. Daily Activity / Notifications

**Appendix A: Approvals**

## INTRODUCTION

### A. Overview

The Fund Monitoring System (FMS) is a Windows desktop application of the Financial Services Division of the National Museum of the Philippines (NMP). It records allotments, earmarks, obligations and disbursements, and shows how each division or office uses its budget.

This manual guides **Disbursement Staff** of the Cashier and Accounting Section in using FMS. It covers logging in, recording disbursement vouchers (DVs) against obligations, checking unpaid obligations, and preparing the Obligations and Disbursement Report and the BFAR 1 Disbursement Summary.

Every disbursement that Disbursement Staff add, edit or delete is written to the Audit Log, so each transaction can be traced.

### B. Objectives

FMS helps the Cashier and Accounting Section to:

- record each disbursement (DV) against the obligation (ORS/BURS) it pays, in the same database the Budget Section uses;
- prevent a disbursement from going over the amount of its obligation;
- see at once the total disbursed and the unpaid balance of each obligation;
- prepare the Obligations and Disbursement Report and the BFAR 1 Disbursement Summary without manual consolidation;
- give divisions, budget staff and management the same up-to-date figures.

### C. Disbursement Staff Role, Access and Permission

Disbursement Staff accounts have the user type **Disbursement Staff**. The tabs a Disbursement Staff user sees depend on the permissions ticked on the account by the Administrator:

| Tab | Permission | What Disbursement Staff do there |
| --- | --- | --- |
| 📊 Disbursement UI | Accounting\_Staff\_Interface | Main work area: disbursements and the BFAR 1 disbursement summary |
| 📊 Dashboard | Fund\_Monitoring | View news, claims' status, office utilization and UACS breakdown |
| 📋 Division Allotments | Allotment\_List | View and export the allotments of each division |
| 💬 Messages | All users | Chat with other FMS users |
| ℹ️ About Us | About\_Us | View system information and the staff directory |

In FMS, Disbursement Staff:

1. **can** add, edit, delete, import and export disbursements under an obligation;
2. **can** view every obligation with its office, funding source, MFO/PAP, UACS, EN No, ORS/BURS No, payee and amount;
3. **can** generate the Obligations and Disbursement Report and the BFAR 1 Disbursement Summary;
4. **can** view the Audit Trail of each disbursement;
5. **cannot** add, edit or delete obligations; these are recorded by Budget Staff;
6. **cannot** change obligation remarks; the remarks window is view-only for Disbursement Staff;
7. **cannot** record disbursements that go over the obligation amount;
8. **cannot** edit or delete records in the Dashboard's Claims' Status (view only).

If you need a tab that you do not see, ask the FMS Administrator to tick the permission on your account.

### D. System Features

1. **Obligation List.** Shows all obligations with filters by date, office, funding source, MFO/PAP and UACS, and a free-text search.
2. **Disbursement Recording.** Records each DV with its date, DV No, particulars, amount and remarks under the selected obligation.
3. **Over-disbursement Check.** Stops a disbursement whose amount would make the total disbursed greater than the obligation.
4. **Footer Totals.** Shows the Total Obligation of the list, and the Total Disbursement per ORS and Unpaid Obligation of the selected obligation.
5. **CSV Import and Export.** Loads and saves disbursements, and exports the obligation list, as CSV files.
6. **Reports.** Produces the Obligations and Disbursement Report (Excel) and the BFAR 1 Disbursement Summary (Excel or PDF).
7. **Audit Trail.** Shows the history and field-by-field changes of each disbursement.
8. **Automatic Refresh.** Every 5 minutes, FMS checks for new obligations and reloads the list, keeping your selected obligation.
9. **Messaging and Support Inbox.** Lets you chat with users and answer concern inquiries.

## E. Getting Started

### I. Log-in / Sign in

1. **Open the application.** Double-click the **FundApp** shortcut on the desktop. FMS checks for a newer version first. If one is available, the **Update Available** message asks whether to install it now. The splash screen *National Museum Fund Monitoring System – Loading, please wait...* then appears.
2. **Enter your Username and Password.** On the **Login – Welcome Back** panel, type your FMS User ID or your PAMANA username in **Username**, and your password in **Password**. If your PAMANA account was activated in FMS, your password is your PAMANA password.
3. **Show Password.** Tick **Show Password** to show or hide what you typed.
4. **Remember Me.** Tick **Remember Me** to keep your username and password filled in on this computer. Untick it on a shared computer.
5. **Click Confirm** to sign in, or **Cancel** to close the window.

If a field is empty, FMS shows *Please enter both username and password*. A wrong username or password shows *Invalid username or password.*

> Figure A – Log-in window (insert screenshot)

### II. Main Window

After login, FMS opens the main window in full screen (Figure B).

1. **Title Bar.** Shows *National Museum of the Philippines – Fund Monitoring System* (Figure B.1).
2. **Notifications Bell.** The red badge shows the number of unread messages and pending support items. Click the bell to open them (Figure B.2).
3. **User Menu.** Click your name at the top right for Dark Mode, View Active Users, Refresh, Support Inbox, Change Password and Logout (Figure B.3).
4. **Welcome Banner.** A scrolling line greets you, for example *Welcome, Juan Dela Cruz! You are now logged in as Disbursement Staff.* (Figure B.4).
5. **Module Tabs.** The tabs allowed for your account: usually 📊 Dashboard, 📊 Disbursement UI, 📋 Division Allotments, 💬 Messages and ℹ️ About Us (Figure B.5).
6. **Working Area.** The selected tab opens here. A tab shows *Loading Please wait...* the first time it is opened (Figure B.6).

> Figure B – Main window (insert screenshot)

### III. System Navigation

Click **📊 Disbursement UI** to open your main work area. The header shows **Welcome** until you choose a view. Its left sidebar, **💼 Menu**, has two views (Figure C):

| Sidebar button | Use it to |
| --- | --- |
| 📘 Disbursements | View obligations and record their disbursements (DVs) |
| 📄 BFAR1 Disbursement | View and export the disbursement summary per UACS and MFO/PAP |

1. **Open a view.** Click a sidebar button. The button turns blue, the header shows its name, and the view opens after *Loading Please Wait.....*
2. **Reload a view.** Click the same sidebar button again to load it fresh.
3. **Collapse the sidebar.** Click **⋮** to hide the sidebar, and **☰** to show it again.
4. **Refresh all tabs.** Click your name, then **🔄 Refresh**.

> Figure C – Disbursement UI sidebar (insert screenshot)

## IV. Disbursements

Disbursements is where DVs are recorded against obligations. It has two linked tables: **📋 Obligations** at the top and **📄 Disbursements** below it. Selecting an obligation lists its disbursements. Click **📊 Disbursement UI**, then **📘 Disbursements** (Figure D).

> Figure D – Disbursements (insert screenshot)

### 1. Find the Obligation

The Obligations table shows Date Created, Office, Funding Source, MFO/PAP, UACS Code/Desc, UACS Description, EN No., ORS/BURS No., Payee, Particulars, Amount and Remarks, 11 rows per page.

1. **Date range.** Set **📅 Date From–To**. It starts at January 1 of the current year up to today.
2. **Column filters.** Type in **🏢 Office**, **💰 Funding Source**, **📝 MFO/PAP** or **📘 UACS Code/Desc**. The UACS box matches both the code and its description.
3. **Search.** Type in **🔍 Search** to find text in the UACS Description, ORS/BURS No., Payee, Particulars or Remarks.
4. **Pages.** Use **◀ Previous** and **Next ▶**.
5. **Refresh.** Click **↻ Refresh** to reload the obligations. FMS also checks for new obligations every 5 minutes and reloads the list by itself, keeping your selected obligation.
6. **Export.** Click **💾 Export** to save all obligations that match the filters as a CSV file (*Obligations Report.csv*).
7. **View obligation details.** Double-click an obligation to open **✏️ Edit Obligation Remarks**. For Disbursement Staff, the obligation details and remarks are read only; click **Close** to return.

Obligations are recorded by Budget Staff in Budget Utilization. If an obligation is missing or wrong, coordinate with the Budget Section.

### 2. Read the Totals

The footer below the tables shows:

| Total | Meaning |
| --- | --- |
| 🧾 Total Obligation | The sum of all obligations that match the filters |
| 💸 Total Disbursement per ORS | The total disbursed under the selected obligation |
| ❗ Unpaid Obligation | The selected obligation's amount less its disbursements |

### 3. Record Disbursements

Click an obligation first. Its disbursements appear in the Disbursements table: Date, DV No., Particulars, Amount, Remarks and Audit Trail.

1. **Add a disbursement.** Click **➕ Add Entry**. In **➕ Add Disbursement**, fill in:
   1. **📅 Date** of the DV;
   2. **📄 DV No.**;
   3. **📋 Particulars** (up to 500 characters);
   4. **💵 Amount \*** (required, greater than zero);
   5. **📝 Remarks** (up to 200 characters).

   Click **💾 Save**, or press **Enter** in DV No. or Amount. **🧹 Clear** empties the form; **❌ Cancel** or **Esc** closes it.
2. **Edit a disbursement.** Double-click it, change the fields in **✏️ Edit Disbursement**, and click **💾 Save**.
3. **Delete a disbursement.** Select it, click **🗑 Delete Selected**, and confirm *Delete selected disbursement?*
4. **Filter the disbursements.** Set **📅 Date Created** from and to, or type in **🔍 Search** to find a DV No., particulars, amount or remarks.
5. **Table height.** Type the number of rows in **Table Height** and click **Apply**.

If no obligation is selected, FMS shows *Please select an obligation before adding a disbursement.* If the amount would make the total disbursed greater than the obligation, the form shows *Exceeds obligation. You can only disburse up to ₱...* with the amount still available.

### 4. Import and Export Disbursements

1. **Import.** Select the obligation, click **📂 Import** and choose a CSV file. The file must have the columns **date\_created** (YYYY-MM-DD), **dv\_no**, **particulars**, **amount** and **remarks**. All rows are added under the selected obligation.
2. **Export.** Select the obligation and click **💾 Export** to save its disbursements as a CSV file with the same columns.

Import does not check the obligation amount. After importing, check that **❗ Unpaid Obligation** is not negative.

### 5. Audit Trail

Click **🕘 View** in the Audit Trail column of a disbursement to open its **Audit Trail**:

1. **History** lists each action with Date/Time, User, Action and Summary.
2. Click a history row to see **What Changed**: each Field with its value Before and After.
3. Click **Close** to return.

### 6. Generate the Obligations and Disbursement Report

1. Set the filters on the Obligations table first; the report uses them. The **To** date becomes the report's *as of* date.
2. Click **↻ Generate Report**.
3. Choose the **Allotment Class**, **Funding Source**, **UACS Code** and **MFO/PAP**, or leave them at **All**.
4. Click **📊 Generate Excel** and choose where to save the *Obligations and Disbursement Report as of ...* file.

If no obligation matches, FMS shows *No filtered obligations to report on.*

## V. BFAR1 Disbursement

BFAR1 Disbursement summarizes disbursements by allotment class, funding source and UACS, with one column per MFO/PAP. Click **📄 BFAR1 Disbursement** (Figure E).

1. **Set the period.** Choose the **From** and **To** dates of the disbursements, and the **Year** of the ORS/BURS No.
2. **Filter.** Choose **Division Office**, **Allotment Class** (PS, MOOE, CO or Others) and **Funding Source**, or type in **Search** to find a funding source, UACS, payee, particulars or MFO/PAP.
3. **Read the table.** Each row shows the Allotment Class, Funding Source, UACS Code and UACS Description, the amount disbursed under each MFO/PAP, and the **Row Total**. Each class ends with a **Subtotal** row, and the last row is the **GRAND TOTAL**.
4. **Export.** Click **Export**, then **Export to Excel** or **Export to PDF**, and save the *BFAR 1 Disbursement Summary* file.

> Figure E – BFAR1 Disbursement (insert screenshot)

## VI. Dashboard

The Dashboard lets Disbursement Staff check the overall status of funds. Click **📊 Dashboard**, then choose a view from the sidebar (Figure F). Disbursement Staff can view these pages but cannot edit or delete records here.

1. **📰 News Feed.** Shows **🆕 Latest Updates** (changes in each FMS version), **📌 Bulletin** (notices) and **🎥 Video** (click **▶ Play Video** to watch a guide).
2. **📄 Claims' Status.** Lists each obligation with its disbursements. Filter by Year, Division/Office, Funding Source and UACS, or choose a field under **Filter by:** (Payee, Obligation Particulars, Disbursement Particulars, Project Description, DV No, EN No or ORS/BURS No) and type the text to find. The page shows **Total Obligations**, **Total Disbursements** and **Unpaid Obligations**. Double-click a row to view the record. Click **⬇️ Export** to save as CSV or Excel.
3. **🏢 Centrally Managed Claims.** The same view, for centrally managed obligations only.
4. **📊 Office Utilization.** A bar chart of Allotments, Obligations, Disbursements and Unutilized per division. Set the Year, **As of** date, Division and Funding Source. Under **Actions**, use **Toggle Orientation**, **Export CSV** or **Export Image**.
5. **📘 UACS Breakdown.** The same four amounts per UACS code, with the same filters and actions, plus a UACS filter and page buttons.

> Figure F – Dashboard (insert screenshot)

## VII. Division Allotments

Division Allotments shows the allotments of each division for a fiscal year. Click **📋 Division Allotments** (Figure G).

1. Choose the **Year**, **Division**, **Funding Source**, **Allotment Class** (Current Year, Continuing Appropriations, or Current Year and Continuing Appropriations) and **UACS**.
2. Review the *Summary of Allotments for FY* table. Use **◀ Previous** and **Next ▶** to move between pages.
3. Click **📤 Export**, then **Generate PDF** or **Generate Excel**, to save the *Allotment Report*.
4. Use the **📁 Menu** to switch to **📊 PPMP Comparisons**.

> Figure G – Division Allotments (insert screenshot)

## VIII. Messages and Support Inbox

### 1. Messages

Click **💬 Messages** to chat with other FMS users (Figure H).

1. Click a chat on the left to open it. Type your message and click **Send ▶**.
2. Click **+ New Chat**, choose **1-on-1** or **Group** (a group needs a name), select the recipients (hold **Ctrl** for several), and click **Create Chat**.
3. Click **👥 Members** to see who is in the chat, or **Add Member** to add people.
4. Type in **🔍 Search chats...** to find a chat, and click **Refresh** to reload.

### 2. Support Inbox

Concern inquiries sent to you arrive in the Support Inbox. Click your name, then **✉ Support Inbox**.

1. Each row shows the Table, Sender, Recipient, Message, Date and Status. Type in **🔍 Filter** to find one.
2. Double-click a row to see the record it refers to and the **Message Thread**.
3. Type in **Your Reply** and click **💬 Reply**.
4. Click **✅ Mark as Resolved** when the concern is settled, or **❌ Close** to close the window.

> Figure H – Messages and Support Inbox (insert screenshot)

## IX. Account Options

Click your name at the top right of the main window:

1. **🌙 Dark Mode** switches between the dark and light theme. FMS remembers your choice on this computer.
2. **👥 View Active Users** lists who is ● Online or ● Offline.
3. **🔄 Refresh** reloads all tabs.
4. **✉ Support Inbox** opens the Support Inbox.
5. **🔒 Change Password** asks for your **Current Password**, **New Password** and **Confirm New Password**. Click **✔ Confirm**. If your account uses your PAMANA password, change it in PAMANA instead and ask the Administrator to sync it.
6. **🚪 Logout** ends your session and returns to the login window.

FMS logs you out after 15 minutes without activity and shows *Session expired due to inactivity.* Save your work before leaving your computer.

## X. Daily Activity / Notifications

A Disbursement Staff user's daily work in FMS usually follows this order:

1. **Check the bell.** The red badge shows unread messages and pending Support Inbox items. Click the bell to open **🔔 Notifications**, then **Open** on an item.
2. **Find the obligation** of each DV in **📘 Disbursements**, by ORS/BURS No., payee or particulars.
3. **Record the disbursement** under that obligation, and check the **❗ Unpaid Obligation**.
4. **Report missing or wrong obligations** to the Budget Section through **💬 Messages**.
5. **Answer concern inquiries** in the **Support Inbox**.
6. **Prepare reports** when due: the Obligations and Disbursement Report and the BFAR 1 Disbursement Summary.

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
