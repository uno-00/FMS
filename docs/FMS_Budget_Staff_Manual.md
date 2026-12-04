# Fund Monitoring System — Budget Staff Manual

Dec 4, 2026 · @Redima

**Fund Monitoring System**

**Budget Staff Manual**

**Manual Version 1.0 · System Version 1.2.9**

**December 2026**

## Contents of This Guide

**1. Introduction**

- A. Overview
- B. Objectives
- C. Budget Staff Role, Access and Permission
- D. System Features

**2. Getting Started**

- I. Log-in / Sign in
- II. Main Window
- III. System Navigation

**3. Budget UI (Budget Staff Interface)**

- IV. Budget Utilization
- V. Available Fund
- VI. Earmarked PRs Monitoring
- VII. Comparison Forms
- VIII. BFAR Reporting
- IX. Summary Report and Memo
- X. Budget Utilization Rate

**4. Other Modules**

- XI. Dashboard
- XII. Division Allotments
- XIII. Messages and Support Inbox
- XIV. Account Options
- XV. Daily Activity / Notifications

**Appendix A: Approvals**

## INTRODUCTION

### A. Overview

The Fund Monitoring System (FMS) is a Windows desktop application of the Financial Services Division of the National Museum of the Philippines (NMP). It records allotments, earmarks, obligations and disbursements, and shows how each division or office uses its budget.

This manual guides **Budget Staff** in using FMS. It covers logging in, recording allotments and obligations, monitoring available funds and earmarked purchase requests (PRs), and preparing the budget reports: Comparison Forms, BFAR, the Summary Report and Memo, and the Budget Utilization Rate.

Every record that Budget Staff add, change, import or delete is written to the Audit Log, so each transaction can be traced.

### B. Objectives

FMS helps the Budget Section to:

- record allotments and obligations (ORS/BURS) per division, funding source and UACS code in one shared database;
- monitor the available fund of each allotment and the status of earmarked PRs;
- see at once which earmarks are overdue and how much was saved on closed earmarks;
- prepare the BFAR 1 & 1-A, the Summary Report and Memo, and the Budget Utilization Rate without manual consolidation;
- give divisions, accounting staff and management the same up-to-date figures.

### C. Budget Staff Role, Access and Permission

Budget Staff accounts have the user type **Budget Staff**. The tabs a Budget Staff user sees depend on the permissions ticked on the account by the Administrator:

| Tab | Permission | What Budget Staff do there |
| --- | --- | --- |
| 🗂 Budget UI | Budget\_Staff\_Interface | Main work area: allotments, earmarks, obligations and reports |
| 📊 Dashboard | Fund\_Monitoring | View news, claims' status, office utilization and UACS breakdown |
| 📋 Division Allotments | Allotment\_List | View and export the allotments of each division |
| 💬 Messages | All users | Chat with other FMS users |
| ℹ️ About Us | About\_Us | View system information and the staff directory |

In FMS, Budget Staff:

1. **can** add, edit, import and delete allotments and obligations in Budget Utilization;
2. **can** add earmarks and change an earmark's status (On-going, Closed or Cancelled);
3. **can** generate the Available Fund, Earmark and Obligation, BFAR, Summary, Memo and Utilization reports;
4. **can** view the Audit Trail of each allotment, obligation and earmark;
5. **cannot** add obligations from the Available Fund page (obligations are added in Budget Utilization);
6. **cannot** edit or delete records in the Dashboard's Claims' Status (view only);
7. **cannot** change disbursement amounts; disbursements are recorded by Disbursement Staff.

If you need a tab that you do not see, ask the FMS Administrator to tick the permission on your account.

### D. System Features

1. **Allotment Recording.** Records each allotment with its date, division, funding source, project description, UACS code, amount and remarks.
2. **Obligation Recording.** Records each obligation (ORS/BURS) under an allotment, with MFO/PAP, EN No, payee, particulars, amount and whether it is centrally managed.
3. **Earmark Monitoring.** Records earmarks (PRs) against an allotment, tracks their status, and links them to obligations by EN No.
4. **Overdue Earmarks.** Lists On-going earmarks that are 7 or more days old, grouped by aging.
5. **Savings Computation.** Computes the savings of closed earmarks (earmark amount less its obligations).
6. **CSV Import and Export.** Loads and saves allotments and obligations as CSV files.
7. **Reports.** Produces the Available Fund report, the Earmark and Obligations report, BFAR 1 & 1-A, the Summary Report and Memo, and the Budget Utilization Rate, in PDF, Excel or Word.
8. **Audit Trail.** Shows the history and field-by-field changes of each record.
9. **Messaging and Support Inbox.** Lets you chat with users and answer concern inquiries from divisions.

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
4. **Welcome Banner.** A scrolling line greets you, for example *Welcome, Juan Dela Cruz! You are now logged in as Budget Staff.* (Figure B.4).
5. **Module Tabs.** The tabs allowed for your account: usually 📊 Dashboard, 🗂 Budget UI, 📋 Division Allotments, 💬 Messages and ℹ️ About Us (Figure B.5).
6. **Working Area.** The selected tab opens here. A tab shows *Loading Please wait...* the first time it is opened (Figure B.6).

> Figure B – Main window (insert screenshot)

### III. System Navigation

Click **🗂 Budget UI** to open your main work area. Its left sidebar has seven views (Figure C):

| Sidebar button | Use it to |
| --- | --- |
| 📘 Budget Utilization | Record allotments and obligations, and view disbursements |
| 📄 Available Fund | Record earmarks against allotments and check the available fund |
| 📝 Earmarked PRs Monitoring | Monitor earmarks, their obligations, overdue earmarks and savings |
| 📊 Comparison Forms | Keep PPMP revisions and quick access links |
| 📝 BFAR Reporting | Prepare BFAR 1 & 1-A |
| 📝 Summary Report and Memo | Prepare the summary report, memo and Budget Utilization Report |
| ◔ Budget Utilization Rate | See the obligation and disbursement rates per UACS |

1. **Open a view.** Click a sidebar button.
2. **Reload a view.** Double-click a sidebar button to reload it with the latest data.
3. **Collapse the sidebar.** Click **☰** to hide or show the sidebar and get more room for tables.
4. **Refresh all tabs.** Click your name, then **🔄 Refresh**.

> Figure C – Budget UI sidebar (insert screenshot)

## IV. Budget Utilization

Budget Utilization is where allotments and obligations are recorded. It has three linked tables: **Allotment**, **Obligations** and **Disbursements**. Selecting a row in one table shows its related rows in the next. Click **🗂 Budget UI**, then **📘 Budget Utilization** (Figure D).

> Figure D – Budget Utilization (insert screenshot)

### 1. Allotment Table

The table shows Date Created, Division, Funding Source, Project Description, UACS Code, UACS Description, Amount, Remarks and Audit Trail.

1. **Filter.** Set **Date From** and **Date To**, or type in the box above any column. Click **🧹 Clear Filters** to show all allotments again.
2. **Add an allotment.** Click **➕ Add Allotment**. Fill in Date Created, Division, Funding Source, UACS Code, UACS Description, Amount, Project Description and Remarks, then click **Save**. Division, Funding Source and UACS Code are chosen from the Data Lists.
3. **Edit an allotment.** Double-click the row, change the **Allotment Details**, and click **Save**.
4. **Delete allotments.** Select one or more rows, click **🗑️ Delete Selected**, and confirm. An allotment that already has obligations cannot be deleted; FMS shows *Cannot delete: Obligations exist for this Allotment.*
5. **Import.** Click **📂 Import** and choose a CSV file. The file must have the columns Date Created, Division, Funding Source, Project Description, UACS Code, UACS Description, Amount and Remarks.
6. **Export.** Click **💾 Export** to save the allotments as a CSV file.
7. **Generate Report.** Click **📊 Generate Report**. Choose **Excel (.xlsx)** or **PDF (.pdf)** and click **Next ▶**. Under **📊 Report Filters**, set 📅 From, 📅 To, 🏢 Division, 💰 Funding Source, Allotment Class and UACS Code, then click **✔ Generate Report** and choose where to save the *Status of Fund* report.
8. **Refresh.** Click **🔄 Refresh** to reload the data.

### 2. Obligations Table

Click an allotment to list its obligations. The table shows Obligation Date, MFO/PAP, EN No, ORS/BURS No, Payee, Obligation Particulars, Obligation Amount, Obligation Remarks, Centrally Managed and Audit Trail.

1. **Add an obligation.** Select the allotment first, then click **➕ Add Obligation**. Fill in Obligation Date, MFO/PAP, EN No, ORS/BURS No, Payee, Obligation Particulars, Obligation Amount and Obligation Remarks. Set **Centrally Managed** to **Yes** if the obligation is centrally managed. Click **Save**.
2. **Duplicate an obligation.** Select an obligation and click **Duplicate Obligation**. FMS opens *Add Obligation (Duplicate)* with the same details filled in. Change what is different, for example the ORS/BURS No or amount, and click **Save**.
3. **Edit an obligation.** Double-click the row, change the **Obligation Details** and click **Save**.
4. **Delete, import and export.** Use **🗑️ Delete Selected**, **📂 Import** and **💾 Export**. The import file is a CSV with the columns Obligation Date, MFO\_PAP, EN No, ORS/BURS No, Payee, Obligation Particulars, Obligation Amount, Obligation Remarks and Centrally Managed.
5. **Pages.** Use **◀ Previous** and **Next ▶**.

The **EN No** links an obligation to its earmark in Available Fund and Earmarked PRs Monitoring. Enter it exactly as the earmark number.

### 3. Disbursements Table

Click an obligation to list its disbursements: Date Created, DV No, Particulars, Amount and Remarks. Disbursements are recorded by Disbursement Staff. Budget Staff can double-click a disbursement to update its **Remarks** only; the window shows *Limited access: remarks only*.

### 4. Audit Trail

Click **🕘 View** in the Audit Trail column of an allotment or obligation to open its **Audit Trail**:

1. **History** lists each action with Date/Time, User, Action and Summary.
2. Click a history row to see **What Changed**: each Field with its value Before and After.
3. Click **Close** to return.

## V. Available Fund

Available Fund shows how much of each allotment is still free after earmarks and obligations. Click **📄 Available Fund** in the Budget UI sidebar (Figure E).

> Figure E – Available Fund (insert screenshot)

### 1. Find the Allotment

1. The **ALLOTMENT TABLE** lists Date Created, Division Office, Funding Source, Project Description, UACS Code, UACS Description, Allotment Amount and Remarks.
2. Type in **🔍 Search by Project Description or UACS Code** to find an allotment. Use **◀ Previous** and **Next ▶** to move between pages.
3. Double-click the allotment and choose:
   1. **📂 View Earmarks and Obligations** to work with its earmarks; or
   2. **👁 View Allotment Details** to see the allotment record.

### 2. Record Earmarks

The earmarks window shows the **EARMARKS TABLE** and the **OBLIGATIONS TABLE** of the selected allotment.

1. **Add an earmark.** Click **➕ Add Earmark**. Fill in Date Created, Earmark No, Requisitionist, Particulars, Amount, Remarks and Status, then click **Add**.
2. **Edit an earmark.** Double-click it, change the details in **Edit Earmark**, and click **Save**.
3. **Delete an earmark.** Select it, click **🗑️ Delete Selected**, and confirm *Delete earmark #...?*
4. **See its obligations.** Click an earmark to list the obligations whose EN No matches its Earmark No. Click **📋 Show All Obligations** to list every obligation of the allotment.
5. **Read the totals.** The footer shows:

| Total | Meaning |
| --- | --- |
| 💰 Allotment Amount | The amount of the selected allotment |
| 📑 Total Obligations | All obligations recorded under the allotment |
| 📊 Total Earmarks Balances | The part of all earmarks not yet obligated |
| 🔻 Selected Earmark Balances | The part of the selected earmark not yet obligated |
| 🏦 Available Allotment | What is left of the allotment for new earmarks |

Obligations are added in **Budget Utilization**, not here. Use the earmark's number as the obligation's **EN No** so that FMS links them.

### 3. Generate the Available Fund Report

1. Click **🧾 Generate Available Fund Report**.
2. Set the **Date Range** (From and To), **Division**, **Funding Source**, **UACS Code**, **Allotment Class** and **Earmark Status**.
3. Tick the allotments to include, or click **Select All**.
4. Choose the **File Format**: **PDF** or **Excel**, then click **Generate** and choose where to save the *Allotment and Earmark Summary Report*.

The From date cannot be later than the To date, and at least one allotment must be selected.

## VI. Earmarked PRs Monitoring

Earmarked PRs Monitoring follows every earmark from creation to closing. Click **📝 Earmarked PRs Monitoring** (Figure F).

> Figure F – Earmarked PRs Monitoring (insert screenshot)

### 1. Filter the Earmarks

1. Set **Year**, **From** and **To**, then click **Apply**.
2. Choose **Division**, **Funding Source**, **Allotment Class** and **Status** (All, On-going, Closed or Cancelled).
3. Type in **Search**, and use **Sort By Amount** to order the list.

### 2. Review Earmarks and Obligations

1. The **Earmarks Table** lists the earmarks that match the filters, with **Total Earmarks** below it.
2. Click an earmark to list its obligations in the **Obligations Table**, with its **Obligation Amount** and **Remaining Balance**.
3. Use **◀ Previous** and **Next ▶** to move between pages.

### 3. Update the Earmark Status

1. Double-click an earmark to open **Earmark Details**.
2. Review the details and choose the new **Status**:

| Status | Use when |
| --- | --- |
| On-going | The PR is still being processed |
| Closed | The PR is completed and fully obligated |
| Cancelled | The PR will not push through |

3. Click **Save**.

### 4. Overdue Earmarks

Click **Overdue Earmarks** to list On-going earmarks that were created 7 or more days ago and still have no obligation. Each is grouped by aging: 1 Week, 2 Weeks, 3 Weeks, 1 Month, 2 Months or 3+ Months. Click **Export**, then **📄 Export as PDF** or **📊 Export as Excel**, to save the *Overdue Earmarks Report*.

Follow up these earmarks with the requesting division, then obligate, close or cancel them.

### 5. Compute Savings

Set **Status** to **Closed** (or All), then click **Compute Savings**. The **Savings Summary** shows, for each closed earmark, the earmark amount less the obligations recorded under it. Savings cannot be computed for On-going or Cancelled earmarks.

### 6. Reports

1. Click **Generate Report**, choose the **Division** and **Earmark Status**, then click **Generate PDF** or **Generate Excel** to save the *Earmark Report* with its obligations.
2. Click **Export Excel** to save the Earmarks Table as it is shown.

## VII. Comparison Forms

Comparison Forms keeps the **PPMP Revisions & Quick Access Links** of each division. Click **📊 Comparison Forms** (Figure G).

1. **Add an entry.** Click **➕ Add**, fill in the Year, Division/Office and Links, and click **Save**.
2. **Edit an entry.** Double-click the row, update the fields in **Edit Entry**, and click **Save**.
3. **Delete an entry.** Select it and click **🗑️ Delete**.
4. **Find an entry.** Type in **🔍 Filter**. Use **◀ Previous** and **Next ▶** to move between pages.

> Figure G – Comparison Forms (insert screenshot)

## VIII. BFAR Reporting

BFAR Reporting prepares the **Budget and Financial Accountability Report (BFAR) 1 & 1-A**. Click **📝 BFAR Reporting**, then choose a page from its menu (Figure H).

| Page | Use it to |
| --- | --- |
| 📊 Allotments | Record the agency's budget allotments for BFAR by PAP/MFO and UACS |
| 🧾 Obligations | Review obligations with their MFO/PAP and correct them |
| 💸 Disbursements | Review each obligation with its disbursements |
| 📑 Allotments Summary | Summarize allotments for the period |
| 📑 Obligations Summary | Summarize obligations for the period |
| 📑 Allotment Balances | Show the unobligated balance of the allotments |
| 📑 Disbursements Summary | Summarize disbursements for the period |

> Figure H – BFAR Reporting (insert screenshot)

### 1. Allotments

The BFAR allotments are kept separately from the division allotments in Budget Utilization. The table shows Date, Reference ID, Allotment Class, Funding Source, PAP/MFO, UACS Code, UACS Description, Amount and Status.

1. **Add.** Click **➕ Add**, fill in the **Add Budget Allotment** form, and set **Status** to **Original** or **Adjustment**. Click **Save**.
2. **Edit.** Double-click a row, update the fields in **Edit Budget Allotment**, and click **Save**.
3. **Delete.** Select rows and click **🗑 Delete Selection**.
4. **Filter.** Set **Year**, **From** and **To**, then click **Apply Date Filter**. Choose **Allotment Class**, **Funding Source** and **Status**, or type in **🔍 Filter**. **Total Amount** shows the sum of the rows shown.
5. **Import and export.** **📂 Import** loads a CSV file; **💾 Export** saves the table as a CSV file.

### 2. Obligations and Disbursements

1. **Obligations** lists obligations with **Total Obligations**. Double-click a row to open **Edit Obligation Record**, correct the obligation details or MFO/PAP, and click **Save**.
2. **Disbursements** lists each obligation with its disbursements. Double-click a row to view the **Obligation & Disbursement Record**.

### 3. Summary Pages

On Allotments Summary, Obligations Summary, Allotment Balances and Disbursements Summary:

1. Set **From** and **To**, **Funding Source** and **Allotment Class** (and **Status** where shown). Type in **Search** if needed.
2. Click **Export**, then **Export to Excel** or **Export to PDF**, and choose where to save.

## IX. Summary Report and Memo

The Summary Report and Memo prepares the documents sent to each division about its budget use. Click **📝 Summary Report and Memo** (Figure I).

1. **Set the filters.** Under **Filter Options**, choose the **Year**, **As of Date**, **Division**, **Funding Source** and **UACS Code**.
2. **Enter the signatories.** Type **Signatory 1 (Section Head)** and **Signatory 2 (Division Head)**.
3. **Preview.** Click **Generate Summary** to show the figures.
4. **Export.** Click one of the following and select the folder to save to:
   1. **Export Summary Report** – the summary of allotments, obligations and disbursements;
   2. **Create Memo** – the memo to the division, saved as Word and PDF;
   3. **Export Budget Utilization Rate** – the Budget Utilization Report (BUR), saved as Word and PDF.

FMS shows **Export Complete** when the files are saved. Files are named by division and date, for example *Memo\_… as of ….pdf*.

> Figure I – Summary Report and Memo (insert screenshot)

## X. Budget Utilization Rate

Budget Utilization Rate shows how much of each UACS allotment was obligated and disbursed. Click **◔ Budget Utilization Rate** (Figure J).

1. **Set the filters.** Choose the **Year**, **As of** date, **Division**, **Funding Source** and **Allotment Class**.
2. **Read the table.** The columns are UACS Code, UACS Description, Allotment, Obligation, Disbursement, Unutilized, Obligation Rate and Disbursement Rate.
3. **Read the colors.** Each row is colored by the lower of its Obligation Rate and Disbursement Rate:

| Color | Meaning |
| --- | --- |
| Red | Low: less than 80% used |
| Orange | Fair: 80% to 89% used |
| Green | Good: 90% or more used |
| Gray | No allotment yet |

4. **Save the report.** Click **Generate Report**, choose the **Allotment Class**, click **Generate**, and save the *Utilization Report*.

> Figure J – Budget Utilization Rate (insert screenshot)

## XI. Dashboard

The Dashboard lets Budget Staff check the overall status of funds. Click **📊 Dashboard**, then choose a view from the sidebar (Figure K). Budget Staff can view these pages but cannot edit or delete records here.

1. **📰 News Feed.** Shows **🆕 Latest Updates** (changes in each FMS version), **📌 Bulletin** (notices) and **🎥 Video** (click **▶ Play Video** to watch a guide).
2. **📄 Claims' Status.** Lists each obligation with its disbursements. Filter by Year, Division/Office, Funding Source and UACS, or choose a field under **Filter by:** (Payee, Obligation Particulars, Disbursement Particulars, Project Description, DV No, EN No or ORS/BURS No) and type the text to find. The page shows **Total Obligations**, **Total Disbursements** and **Unpaid Obligations**. Double-click a row to view the record. Click **⬇️ Export** to save as CSV or Excel.
3. **🏢 Centrally Managed Claims.** The same view, for centrally managed obligations only.
4. **📊 Office Utilization.** A bar chart of Allotments, Obligations, Disbursements and Unutilized per division. Set the Year, **As of** date, Division and Funding Source. Under **Actions**, use **Toggle Orientation**, **Export CSV** or **Export Image**.
5. **📘 UACS Breakdown.** The same four amounts per UACS code, with the same filters and actions, plus a UACS filter and page buttons.

> Figure K – Dashboard (insert screenshot)

## XII. Division Allotments

Division Allotments shows the allotments of each division for a fiscal year. Click **📋 Division Allotments** (Figure L).

1. Choose the **Year**, **Division**, **Funding Source**, **Allotment Class** (Current Year, Continuing Appropriations, or Current Year and Continuing Appropriations) and **UACS**.
2. Review the *Summary of Allotments for FY* table. Use **◀ Previous** and **Next ▶** to move between pages.
3. Click **📤 Export**, then **Generate PDF** or **Generate Excel**, to save the *Allotment Report*.
4. Use the **📁 Menu** to switch to **📊 PPMP Comparisons**.

> Figure L – Division Allotments (insert screenshot)

## XIII. Messages and Support Inbox

### 1. Messages

Click **💬 Messages** to chat with other FMS users (Figure M).

1. Click a chat on the left to open it. Type your message and click **Send ▶**.
2. Click **+ New Chat**, choose **1-on-1** or **Group** (a group needs a name), select the recipients (hold **Ctrl** for several), and click **Create Chat**.
3. Click **👥 Members** to see who is in the chat, or **Add Member** to add people.
4. Type in **🔍 Search chats...** to find a chat, and click **Refresh** to reload.

### 2. Support Inbox

Divisions send concern inquiries about their allotments and obligations from the Client UI. They arrive in the Support Inbox. Click your name, then **✉ Support Inbox**.

1. Each row shows the Table, Sender, Recipient, Message, Date and Status. Type in **🔍 Filter** to find one.
2. Double-click a row to see the record it refers to and the **Message Thread**.
3. Type in **Your Reply** and click **💬 Reply**.
4. Click **✅ Mark as Resolved** when the concern is settled, or **❌ Close** to close the window.

> Figure M – Messages and Support Inbox (insert screenshot)

## XIV. Account Options

Click your name at the top right of the main window:

1. **🌙 Dark Mode** switches between the dark and light theme. FMS remembers your choice on this computer.
2. **👥 View Active Users** lists who is ● Online or ● Offline.
3. **🔄 Refresh** reloads all tabs.
4. **✉ Support Inbox** opens the Support Inbox.
5. **🔒 Change Password** asks for your **Current Password**, **New Password** and **Confirm New Password**. Click **✔ Confirm**. If your account uses your PAMANA password, change it in PAMANA instead and ask the Administrator to sync it.
6. **🚪 Logout** ends your session and returns to the login window.

FMS logs you out after 15 minutes without activity and shows *Session expired due to inactivity.* Save your work before leaving your computer.

## XV. Daily Activity / Notifications

A Budget Staff user's daily work in FMS usually follows this order:

1. **Check the bell.** The red badge shows unread messages and pending Support Inbox items. Click the bell to open **🔔 Notifications**, then **Open** on an item.
2. **Record new allotments and obligations** in **Budget Utilization**.
3. **Record new earmarks** in **Available Fund**.
4. **Review Overdue Earmarks** in **Earmarked PRs Monitoring**, follow them up, and update their status.
5. **Answer concern inquiries** in the **Support Inbox**.
6. **Prepare reports** when due: BFAR, Summary Report and Memo, and Budget Utilization Rate.

## Appendix A: Approvals

The undersigned acknowledge that they have reviewed the User Manual and agree with the information presented within this document. Changes to this User Manual will be coordinated with, and approved by, the undersigned, or their designated representatives.

| Prepared by: | Reviewed by: |
| --- | --- |
| **\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** | **\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_** |
| Name, Designation | Name, Designation |
| Financial Services Division | Financial Services Division |

Recommending Approval:

**ATTY. MA. ROSENNE M. FLORES-AVILA** Deputy Director-General for Administration

Approved by:

**JEREMY R. BARNS** Director-General
