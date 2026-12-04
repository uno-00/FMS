# Fund Monitoring System — Admin Manual

Dec 4, 2026 · @Redima

**Fund Monitoring System**

**Admin Manual**

**Manual Version 1.0 · System Version 1.2.9**

**December 2026**

## Contents of This Guide

**1. Introduction**

- A. Overview
- B. Objectives
- C. User's Role, Access and Permission
- D. System Features

**2. Getting Started**

- I. Log-in / Sign in
- II. Main Window
- III. System Navigation

**3. Fund Monitoring System Modules**

- IV. Dashboard (News Feed, Claims' Status, Centrally Managed Claims, Office Utilization, UACS Breakdown)
- V. Budget UI (Budget Staff Interface)
- VI. Disbursement UI (Accounting Staff Interface)
- VII. Client UI
- VIII. Division Allotments
- IX. Data Lists
- X. User Management
- XI. Admin (Super Admin): Roles, Existing Users, Audit Log, Pamana User List
- XII. Messages and Support Inbox
- XIII. About Us
- XIV. Account Options and Settings
- XV. Daily Activity / Notifications

**Appendix A: Approvals**

## INTRODUCTION

### A. Overview

The Fund Monitoring System (FMS) is a Windows desktop application of the Financial Services Division of the National Museum of the Philippines (NMP). It records and monitors allotments, earmarks, obligations and disbursements, and shows how each division or office uses its budget.

FMS replaces spreadsheet-based tracking with one shared database. Each user sees only the tabs that their permissions allow, and every change to a record is written to the Audit Log.

This manual guides Admin users (Administrator and Super Admin). It covers logging in, the main window, each module, user and role management, the Audit Log, messages, and account options.

### B. Objectives

FMS gives the Financial Services Division one place to manage, monitor and report the status of funds. It aims to:

- show the current allotment, obligations, disbursements and unpaid obligations of every division or office;
- reduce manual encoding and spreadsheet consolidation;
- give budget, accounting and client users the views and reports that their work needs;
- keep a clear audit trail of every record that is created, changed, imported, exported or deleted.

### C. User's Role, Access and Permission

FMS has the following user types. The tabs a user sees depend on the permissions ticked on the account, not on the user type alone.

1. **Super Admin** has the highest access. Only this user type sees the **Admin** tab, where roles, permissions, existing users, PAMANA accounts and the Audit Log are managed.
2. **Administrator** manages users in **User Management**, maintains the **Data Lists**, and can edit or delete records in Claims' Status. Administrators also post News Feed updates, edit About Us information, and reply to the Support Inbox.
3. **Moderator** can post and edit News Feed bulletins and videos, edit the About Us staff directory, and edit records in Claims' Status.
4. **Budget Staff** use the **Budget UI** to record allotments and obligations, monitor available funds and earmarked PRs, and prepare BFAR and summary reports.
5. **Disbursement Staff** use the **Disbursement UI** to record disbursements (DVs) against obligations and to prepare the BFAR1 disbursement report.
6. **Client User** is a division or office user. A Client User sees only the data of their own division or office in the **Client UI** and the Dashboard.

The eight tab permissions are: Fund\_Monitoring, User\_Management, Data\_Lists, Budget\_Staff\_Interface, Accounting\_Staff\_Interface, Client\_User\_Interface, Allotment\_List and About\_Us. The **Messages** tab is shown to every user.

### D. System Features

1. **Dashboard (Fund Monitoring).** Shows the News Feed, the status of claims, centrally managed claims, office utilization, and the UACS breakdown.
2. **Allotment and Obligation Recording.** Lets Budget Staff record allotments and obligations (ORS/BURS) per division, funding source and UACS code.
3. **Available Fund and Earmark Monitoring.** Tracks purchase requests (earmarks) against the available allotment and links them to obligations.
4. **Disbursement Recording.** Lets Disbursement Staff record disbursement vouchers (DVs) against obligations.
5. **Reports.** Produces Comparison Forms, BFAR reports, the Summary Report and Memo, and the Budget Utilization Rate.
6. **Export.** Exports tables to CSV and Excel.
7. **Data Lists.** Maintains the master lists used across the system: Division/Offices, UACS, Funding Source, PAP/MFO and Payee/Creditors, with Excel import and export.
8. **User Management.** Creates, edits and deletes user accounts, sets their user type, office and tab permissions, and stores an optional photo.
9. **Role-Based Access Control.** Shows each user only the tabs that their permissions allow, and limits editing by user type.
10. **PAMANA Account Linking.** Lets the Super Admin activate PAMANA accounts so that users log in to FMS with their PAMANA username and password.
11. **Audit Trail.** Records each create, update, delete, import and export in the Audit Log, with the old and new values.
12. **Messaging and Support Inbox.** Provides chat between users and a Support Inbox for help requests.
13. **Notifications.** The bell icon shows unread messages and open support items.
14. **Session Security.** Logs a user out after 15 minutes without activity and shows who is online under View Active Users.
15. **Dark Mode.** Lets each user switch between light and dark themes; the choice is remembered on that computer.

## E. Getting Started

### I. Log-in / Sign in

1. **Open the application.** Double-click the **FundApp** shortcut on the desktop. FMS checks for a newer version first. If one is available, the **Update Available** message asks whether to download and install it now. The splash screen *National Museum Fund Monitoring System – Loading, please wait...* then appears.
2. **Enter your Username and Password.** The login window shows the NMP seal, *Fund Monitoring System* and *Financial Services Division* on the left, and the **Login – Welcome Back** panel on the right. Type your FMS User ID or your PAMANA username in **Username**, and your password in **Password**. If your PAMANA account was activated in FMS, your password is your PAMANA password.
3. **Show Password.** Tick **Show Password** to show or hide what you typed.
4. **Remember Me.** Tick **Remember Me** to keep your username and password filled in on this computer. Untick it on a shared computer.
5. **Click Confirm** to sign in, or **Cancel** to close the login window.

If a field is empty, FMS shows *Please enter both username and password*. A wrong username or password shows *Invalid username or password.*

> Figure A – Log-in window (insert screenshot)

### II. Main Window

After login, FMS opens the main window in full screen. The window title shows the system version (for example, *Fund Monitoring System v 1.2.9*). The main window has the following parts:

1. **Title Bar.** Shows *National Museum of the Philippines – Fund Monitoring System* on the left (Figure B.1).
2. **Notifications Bell.** The bell icon at the top right shows a red badge with the number of unread messages and pending support items. Click it to open the Notifications panel (Figure B.2).
3. **User Menu.** Your name with a ▾ arrow at the top right opens the user menu: Dark Mode, View Active Users, Refresh, Support Inbox, Change Password and Logout (Figure B.3).
4. **Welcome Banner.** A scrolling line greets you, for example *Welcome, Juan Dela Cruz! You are now logged in as Administrator.* (Figure B.4).
5. **Module Tabs.** The row of tabs under the banner opens each module. Only the tabs allowed for your account are shown (Figure B.5).
6. **Working Area.** The selected module opens below the tabs. A tab shows *Loading Please wait...* the first time it is opened, then stays loaded for faster switching (Figure B.6).

> Figure B – Main window (insert screenshot)

### III. System Navigation

FMS is organized into tabs. Most tabs have a left sidebar with the views of that module (Figure C).

1. **Module Tabs.** Click a tab to open a module. The tabs appear in this order, depending on your permissions:

| Tab | Permission | Opens |
| --- | --- | --- |
| 📊 Dashboard | Fund\_Monitoring | News Feed, Claims' Status, Centrally Managed Claims, Office Utilization, UACS Breakdown |
| 👥 User Management | User\_Management | User accounts and tab permissions |
| 📄 Data Lists | Data\_Lists | Division/Offices, UACS, Funding Source, PAP/MFO, Payee/Creditors |
| 🗂 Budget UI | Budget\_Staff\_Interface | Budget Staff Interface |
| 📊 Disbursement UI | Accounting\_Staff\_Interface | Disbursements and BFAR1 Disbursement |
| 📁 Client UI | Client\_User\_Interface | Budget Utilization, Available Fund, Earmarked PRs for one division |
| 📋 Division Allotments | Allotment\_List | Allotment list per division |
| 💬 Messages | All users | Chats with other FMS users |
| ℹ️ About Us | About\_Us | System information and staff directory |
| Admin | Super Admin user type | Roles, Existing Users, Audit Log, Pamana User List |

2. **Sidebar.** Inside a module, click a sidebar button to open a view. Click **☰** to collapse or expand the sidebar.
3. **Reload a view.** In the Dashboard and Budget UI, double-click a sidebar button to reload that view with the latest data.
4. **Refresh all tabs.** Click your name, then **🔄 Refresh**, to rebuild all tabs. Use this after your permissions are changed.

> Figure C – Module tabs and sidebar (insert screenshot)

## IV. Dashboard (Fund Monitoring)

The Dashboard tab is the main monitoring view of FMS. Click **📊 Dashboard**, then choose a view from the left sidebar: 📰 News Feed, 📄 Claims' Status, 🏢 Centrally Managed Claims, 📊 Office Utilization or 📘 UACS Breakdown. The News Feed opens first.

### 1. News Feed

The News Feed shows system announcements in three panels (Figure D):

1. **🆕 Latest Updates.** Lists the changes in each FMS version, with the version number, the features and the release date. Use **Filter by Version** and **⇅ Sort Version** to find an update. Administrators can click **➕ Add What's New**, then enter the Version, Feature and Release Date and click **Save**. Each entry has **✏️ Edit** and **🗑 Delete**.
2. **📌 Bulletin.** Shows posted notices with the date and time posted. Administrators and Moderators can click **➕ Add**, type the **Bulletin Message** and click **Save**, or edit and delete a bulletin. Use **⬅ Previous** and **Next ➡** to move between pages.
3. **🎥 Video.** Shows training and guide videos. Click **▶ Play Video** to watch one. Administrators and Moderators can click **➕ Add Video** and enter the Title, Description and Video Link, or edit and delete a video.

> Figure D – News Feed (insert screenshot)

### 2. Claims' Status

Claims' Status shows each obligation together with its disbursements, so you can see what is already paid and what is still unpaid (Figure E).

1. **Filter the records.** At the top, choose the **Year**, Division/Office, Funding Source and **UACS**. A Client User sees only their own division.
2. **Search a field.** Under **Filter by:**, choose Payee, Obligation Particulars, Disbursement Particulars, Project Description, DV No, EN No or ORS/BURS No, then type the text to find.
3. **Review the table.** The columns are Division Office, Funding Source, Project Description, UACS Code, UACS Description, Obligation Date Created, EN No, ORS/BURS No, Payee, Obligation Particulars, Obligation Amount, Disbursement Date Created, DV No, Disbursement Particulars and Disbursement Amount. Point at a long Payee or Particulars cell to see its full text.
4. **Review the totals.** The bottom of the page shows **Total Obligations**, **Total Disbursements** and **Unpaid Obligations** for the filtered records.
5. **Move between pages.** Click **◀ Previous** and **Next ▶**.
6. **Open a record.** Double-click a row to open **Edit Record**. The allotment details are read-only. Administrators and Moderators can change the obligation and disbursement fields and click **💾 Save Changes**, or click **🗑 Delete Record**. Budget Staff, Disbursement Staff and Client Users can only view the record.
7. **Export.** Click **⬇️ Export**, then **📤 Export as CSV** or **📊 Export as Excel**. Click **🔄 Refresh** to reload the data.

> Figure E – Claims' Status (insert screenshot)

### 3. Centrally Managed Claims

Centrally Managed Claims has the same layout as Claims' Status, but lists only the obligations marked as centrally managed. Use the same filters, search, totals, paging and export. Double-click a row to open **📄 Record Details**; this view is read-only.

### 4. Office Utilization

Office Utilization compares the budget use of each division as a bar chart (Figure F).

1. **Set the filters.** Choose the **Year**, the **As of** date, the **Division** (or All) and the **Funding Source**. The chart updates when a filter changes.
2. **Read the chart.** Each division shows four bars: **Allotments**, **Obligations**, **Disbursements** and **Unutilized** (in red).
3. **Actions.** Click **Actions**, then **Toggle Orientation** to switch between vertical and horizontal bars, **Export CSV** to save the figures, or **Export Image** to save the chart as a picture.

> Figure F – Office Utilization (insert screenshot)

### 5. UACS Breakdown

UACS Breakdown shows the same four amounts per UACS code (Figure G).

1. **Set the filters.** Choose the **Year**, **As of** date, **Division**, **Funding Source** and **UACS**. A Client User sees only their own division.
2. **Read the chart.** The heading shows the office, funding source and period. Each UACS code shows Allotments, Obligations, Disbursements and Unutilized.
3. **Move between pages.** Click **Previous** and **Next**.
4. **Actions.** Use **Toggle Orientation**, **Export CSV** or **Export Image**. For Export Image, choose **All Pages** or **Specific Page**, then click **Export** and select a folder.

> Figure G – UACS Breakdown (insert screenshot)

## V. Budget UI (Budget Staff Interface)

The Budget UI is where allotments, earmarks and obligations are recorded and where the budget reports are prepared. Click **🗂 Budget UI**, then choose a view from the left sidebar.

### 1. Budget Utilization

Budget Utilization holds three linked tables: Allotments, Obligations and Disbursements (Figure H).

1. **Allotment table.** Shows Date Created, Division, Funding Source, Project Description, UACS Code, UACS Description, Amount and Remarks. Filter it with **Date From**, **Date To** and the boxes above each column. Click **🧹 Clear Filters** to reset.
2. **Add an allotment.** Click **➕ Add Allotment**, fill in the Allotment Details and click **Save**. Double-click an allotment to edit it.
3. **Obligations.** Click an allotment to list its obligations: Obligation Date, MFO/PAP, EN No, ORS/BURS No, Payee, Obligation Particulars, Obligation Amount, Obligation Remarks and Centrally Managed. Click **➕ Add Obligation** to add one, or **Duplicate Obligation** to copy the selected one. Double-click an obligation to edit it.
4. **Disbursements.** Click an obligation to list its disbursements: Date Created, DV No, Particulars, Amount and Remarks.
5. **Audit Trail.** Click **🕘 View** in the Audit Trail column of a row to see its History (date and time, user, action, summary) and What Changed (field, before, after).
6. **Other actions.** **🗑️ Delete Selected** deletes the selected rows. **📂 Import** loads allotments, obligations or disbursements from Excel. **💾 Export** saves the table. **📊 Generate Report** builds a report from the filtered data. **🔄 Refresh** reloads the data.

> Figure H – Budget Utilization (insert screenshot)

### 2. Available Fund

Available Fund tracks earmarks (purchase requests) against each allotment.

1. **Allotment table.** Search by project description or UACS code, then select an allotment. Click **📂 View Earmarks and Obligations** or **👁 View Allotment Details**.
2. **Earmarks table.** Click **➕ Add Earmark** to record an earmark (Earmark No, amount, status). Double-click an earmark to edit it.
3. **Obligations table.** Click **➕ Add Obligation** to obligate against the earmark, or **📋 Show All Obligations**.
4. **Tag User & Message.** Select records, click **📝 Tag User & 📩 Message**, choose the Recipient, type the Message and click **📤 Send**.
5. **Reports.** Click **🧾 Generate Available Fund Report**. Choose the Date Range, Division, Funding Source, UACS Code, Allotment Class and Earmark Status, select the allotments, choose **PDF** or **Excel**, then click **Generate**.

### 3. Earmarked PRs Monitoring

Earmarked PRs Monitoring shows each earmark with its linked obligations and remaining balance.

1. **Filter.** Set Year, From, To, Division, Funding Source, Allotment Class and Status, then click **Apply**. Use **Search** and **Sort By Amount**.
2. **Review.** The Earmarks Table and Obligations Table show the earmarks, their obligations, **Total Earmarks** and **Remaining Balance**.
3. **Overdue Earmarks.** Click **Overdue Earmarks** to see earmarks by aging, and export them as PDF or Excel.
4. **Compute Savings.** Click **Compute Savings** to see the Savings Summary of an earmark.
5. **Reports.** Click **Generate Report**, choose the Earmark Status, then **Generate PDF** or **Generate Excel**. **Export Excel** saves the current table.

### 4. Comparison Forms

Comparison Forms holds the **PPMP Revisions & Quick Access Links**. Click **➕ Add**, fill in the Year, Division/Office and Links, and click **Save**. Double-click a row to edit it, or select it and click **🗑️ Delete**. Use **🔍 Filter** to find an entry.

### 5. BFAR Reporting

BFAR Reporting prepares the Budget and Financial Accountability Report (BFAR) 1 & 1-A. Choose a page from its menu: 📊 Allotments, 🧾 Obligations, 💸 Disbursements, 📑 Allotments Summary, 📑 Obligations Summary, 📑 Allotment Balances and 📑 Disbursements Summary.

### 6. Summary Report and Memo

1. Under **Filter Options**, choose the Year, **As of Date**, Division, Funding Source and UACS Code.
2. Enter **Signatory 1 (Section Head)** and **Signatory 2 (Division Head)**.
3. Click **Generate Summary** to preview the figures.
4. Click **Export Summary Report**, **Create Memo** or **Export Budget Utilization Rate**, then select the folder to save to. The memo and the Budget Utilization Report are saved as Word and PDF files.

### 7. Budget Utilization Rate

1. Choose the Year, **As of** date, Division, Funding Source and Allotment Class.
2. The table shows UACS Code, UACS Description, Allotment, Obligation, Disbursement, Unutilized, Obligation Rate and Disbursement Rate.
3. Each row is colored by the lower of its Obligation and Disbursement rates:

| Color | Meaning |
| --- | --- |
| Red | Low: less than 80% used |
| Orange | Fair: 80% to 89% used |
| Green | Good: 90% or more used |
| Gray | No allotment yet |

4. Click **Generate Report** to save the Utilization Report.

## VI. Disbursement UI (Accounting Staff Interface)

The Disbursement UI is where disbursement vouchers are recorded against obligations. Click **📊 Disbursement UI**, then choose **📘 Disbursements** or **📄 BFAR1 Disbursement**.

### 1. Disbursements

1. **Find the obligation.** In **📋 Obligations**, set **📅 Date From–To** and **🔍 Search** by UACS Description, ORS/BURS No., Payee, Particulars or Remarks.
2. **Review the totals.** The page shows **🧾 Total Obligations**, **💸 Total Disbursement** and **❗ Unpaid Obligation**.
3. **Add a disbursement.** Select the obligation, then under **📄 Disbursements** click **➕ Add Entry**. Enter the 📅 Date, 📄 DV No., 📋 Particulars (up to 500 characters), 💵 Amount (required) and Remarks (up to 200 characters), then click **Save**.
4. **Edit or delete.** Double-click a disbursement to edit it. Select rows and click **🗑 Delete Selected**. Click **📂 Import** to load disbursements from Excel.
5. **Obligation remarks.** Open **✏️ Edit Obligation Remarks** to add remarks (up to 200 characters) to an obligation. Disbursement Staff can view these remarks but not change them.
6. **Reports.** Click **Generate Report**, choose Allotment Class, Funding Source, UACS Code and MFO/PAP, then click **📊 Generate Excel**. **💾 Export** saves the current table.

### 2. BFAR1 Disbursement

Set the Year, From, To, Division Office, Allotment Class and Funding Source, and **Search** if needed. Click **Export**, then **Export to Excel** or **Export to PDF**.

## VII. Client UI

The Client UI is the division's own view of its funds. It shows only the division of the logged-in Client User. Click **📁 Client UI**. Its sidebar has three views; Concern Inquiries is a tool inside Budget Utilization:

1. **📘 Budget Utilization.** Lists the division's Allotments, with their Obligations and Disbursements. Filter by Year, Division, Funding Source and UACS. Click **Generate Report** or **View Sheet**. Remarks can be edited where the badge shows *Limited access: remarks only*.
2. **📄 Available Fund.** Shows the division's allotments and earmarks.
3. **📝 Earmarked PRs Monitoring.** Shows the division's earmarks, their obligations and any overdue earmarks.
4. **📝 Concern Inquiries (inside Budget Utilization).** Select an allotment or obligation, click **Add Message**, choose the Recipient, type the Message and click **📤 Send Message** The message goes to the Support Inbox.

## VIII. Division Allotments

Division Allotments lists the allotments of each division. Click **📋 Division Allotments**, then use the **📁 Menu** to open **💰 Division Allotments** or **📊 PPMP Comparisons**.

1. Choose the **Year**, **Division**, **Funding Source**, **Allotment Class** (Current Year, Continuing Appropriations, or both) and **UACS**.
2. Review the *Summary of Allotments for FY* table. Use **◀ Previous** and **Next ▶** to move between pages.
3. Click **📤 Export**, then **Generate PDF** or **Generate Excel**. Click **🔄 Refresh** to reload.

## IX. Data Lists

Data Lists holds the master lists that the other modules use in their dropdowns. Click **📄 Data Lists**, then choose a list on the left (Figure I):

| List | Columns |
| --- | --- |
| Division / Offices | ID, Division / Office, Office Head, Head's Designation |
| UACS | ID, UACS Code, UACS Description |
| Funding Source | ID, Funding Source |
| PAP MFO | ID, PAP MFO |
| Payee / Creditors | ID, Payee / Creditor Name |

1. **Filter.** Type in **Filter** to show only matching rows.
2. **Add an entry.** Click **➕ Add Entry**, fill in the **Add New Entry** form and click **💾 Save**. FMS does not save an entry that already exists.
3. **Edit an entry.** Double-click a row, change the details in **Edit Entry** and click **Save**.
4. **Delete entries.** Select one or more rows and click **🗑 Delete Selected**.
5. **Import and export.** Click **📥 Import Data** to load entries from an Excel file, or **📤 Export Data** to save the list to Excel.
6. **Refresh and pages.** Click **🔄 Refresh Table** to reload. Use **◀ Previous** and **Next ▶** to move between pages.

Every add, edit, delete, import and export is recorded in the Audit Log.

> Figure I – Data Lists (insert screenshot)

## X. User Management

User Management is where Administrators create and maintain FMS accounts. Click **👥 User Management** (Figure J).

1. **Review the users table.** The columns are Name, User ID, Password, Role, Office, and one Yes/No column per permission: User Management, Data Lists, Fund Monitoring, Budget Staff, Accounting, Client View and About Us. Tick **Mask Passwords** to hide the password column.
2. **Search.** Type in **🔍 Search** to filter by any column. Click **🔄 Refresh** to reload.
3. **Add a user.** Click **➕ Add User** and fill in:
   1. **Name** and **User ID** (the username used to log in; it must be unique).
   2. **Password** and **Confirm**. The password is stored encrypted.
   3. **User Type**: Administrator, Moderator, Budget Staff, Disbursement Staff or Client User.
   4. **Office**, chosen from the Division / Offices list.
   5. **Photo** (optional): upload a JPG or PNG, or capture one from the webcam (press **Space** to capture, **Esc** to cancel).
   6. **Permissions**: tick the tabs the user may open.
4. **Edit a user.** Double-click a row, change the details and save. The message *Credentials updated* appears; the user may need to restart FMS to see the change.
5. **Delete users.** Select one or more rows, click **🗑️ Delete** and confirm.
6. **Export photos.** Click **📤 Export Photo(s)** and choose a folder to save the users' photos.

Every add, edit and delete is recorded in the Audit Log with the old and new values. The **Division Allotments** permission is set in the Admin tab (Existing Users), not here.

> Figure J – User Management (insert screenshot)

## XI. Admin (Super Admin)

The Admin tab is shown only to the Super Admin. Its left sidebar has four pages: **Roles**, **Existing Users**, **Audit Log** and **Pamana User List** (Figure K).

### 1. Roles

**Role Management** lists each role with its Role Name and Permissions.

1. Click **Add Role**, enter the **Role Name**, tick the permissions under **Assign Permissions**, and click **Save Changes**.
2. Select a role and click **Edit Role** to rename it or change its permissions.
3. Select a role and click **Delete Role**, then confirm.
4. Click **Refresh** to reload the list.

### 2. Existing Users

**Users Information** lists every user with Name, User ID, User Type, Office and Permissions. Use **Search users...** to find one.

1. **Edit a user.** Select a user and click **Edit User**. Choose the **Role**; its permissions are ticked for you. Choose the **Division/Office**, adjust the permission boxes (including Allotment\_List and Chief\_Administrative\_Officer), and click **Save Changes**.
2. **Add a user.** Click **Insert New User**, fill in Name, User ID, Password, Office/Division and Role, then click **Insert User**.

### 3. Audit Log

The Audit Log lists every recorded action with Date/Time, User, Table and Action.

1. Filter by **Action** and by user, or type in **Search...**. Click **Clear** to reset the filters.
2. Use **Prev** and **Next** to move between pages.
3. Double-click a row to see its details: the record it belongs to and the changes made (old and new values). Press **Esc** or click **Close** to close it.

### 4. Pamana User List

The Pamana User List links PAMANA accounts to FMS, so users log in with their PAMANA username and password. Each row shows the Pamana Username, the linked FMS Username, and a Status of **Activated** (green) or **Not Activated** (red).

1. **Activate a user.** Double-click a Not Activated row and confirm. FMS copies the PAMANA password and creates the FMS account if none exists. Then set the user's role and permissions under **Existing Users**.
2. **Resync one password.** Double-click an Activated row and confirm to copy the current PAMANA password again.
3. **Sync All.** Click **Sync All** to copy the PAMANA password of every activated user. Accounts that are inactive in PAMANA are skipped and listed.
4. Type in **Search Pamana users...** to find an account.

> Figure K – Admin tab (insert screenshot)

## XII. Messages and Support Inbox

### 1. Messages

Messages is the chat tab of FMS, shown to every user. Click **💬 Messages** (Figure L).

1. **Chats list.** The left panel lists your chats. Type in **🔍 Search chats...** to find one, and click **Refresh** to reload.
2. **Open a chat.** Click a chat to load its messages. Type in the message box and click **Send ▶**.
3. **Start a chat.** Click **+ New Chat**. Choose the **Chat type**: **1-on-1** or **Group** (a group needs a name). Select the recipients (hold **Ctrl** to select several) and click **Create Chat**.
4. **Members.** Click **👥 Members** to show who is in the chat. Click **Add Member**, select the people and click **Add Selected**.
5. **Delete a chat.** Open the chat and click **🗑️ Delete**.
6. **View as (Administrator).** Administrators can choose another user under **View as** to see that user's chats. Other users see only their own chats.

> Figure L – Messages (insert screenshot)

### 2. Support Inbox

The Support Inbox holds the concern inquiries sent from records in the Budget UI and Client UI. Click your name, then **✉ Support Inbox**.

1. **Review the list.** Each row shows the Table, Sender, Recipient, Message, Date and Status. Type in **🔍 Filter** to find a message.
2. **Open a message.** Double-click a row to see the record it refers to and the **Message Thread**.
3. **Reply.** Type in **Your Reply** and click **💬 Reply**.
4. **Resolve.** Click **✅ Mark as Resolved** when the concern is settled, or **❌ Close** to close the window.
5. **Administrator tools.** Click **Admin Mode: OFF** to switch it to **Admin Mode: ON** and see the messages of all users. Select messages and click **🗑️Delete Selected** to delete them.

## XIII. About Us

About Us shows the information about FMS and its staff. Click **ℹ️ About Us**.

1. **About This Application.** Shows the system details, Description and Contact Information. Click **📘 View User Manual** to open the user manual link.
2. **Edit About Page (Administrator).** Click **Edit About Page**, update the Description, Contact Information and **User Manual (URL)**, and click **Save**.
3. **Staff Directory.** Click **View Staff** to open the *Fund Monitoring System Staff Directory*, with each staff member's photo. Use **⬅ Previous** and **Next ➡** to move between pages.
4. **Edit Staff Directory (Administrator and Moderator).** Click **Edit Staff Directory** to add, change or remove staff entries.

Changes to About Us are recorded in the Audit Log.

## XIV. Account Options and Settings

Click your name at the top right of the main window to open the user menu.

1. **🌙 Dark Mode.** Tick to switch to the dark theme; untick for the light theme. FMS remembers your choice on this computer.
2. **👥 View Active Users.** Opens **Active Users**, which lists each user as ● Online (green) or ● Offline (red). Use **Search**, **⇅ Sort** (Online First or A–Z) and **⟳ Refresh**.
3. **🔄 Refresh.** Reloads all tabs, for example after your permissions were changed.
4. **✉ Support Inbox.** Opens the Support Inbox (Section XII).
5. **🔒 Change Password.** Enter your **Current Password**, **New Password** and **Confirm New Password**, then click **✔ Confirm**. Click the eye icon to show or hide a password. All fields are required, and the two new passwords must match.
6. **🚪 Logout.** Ends your session and returns to the login window.

FMS logs you out automatically after 15 minutes without activity and shows *Session expired due to inactivity.*

## XV. Daily Activity / Notifications

The daily activity of an Admin user is followed from the notification bell, the Messages tab, the Support Inbox, the Dashboard and the Audit Log.

1. **Notification bell.** The red badge on the bell shows the number of unread chat messages plus pending Support Inbox messages. It updates every 10 seconds.
2. **Notifications panel.** Click the bell to open **🔔 Notifications**. It lists unread chats under **Messages** and pending items under **Support Inbox**; click **Open** on an item to go to it. When nothing is waiting, it shows *You're all caught up!*
3. **Active users.** FMS updates each user's online status every 30 seconds. Check **View Active Users** to see who is working in the system.
4. **Audit Log.** The Super Admin reviews the day's changes in **Admin > Audit Log**.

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
