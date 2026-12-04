# Fund Monitoring System — Super Admin Manual

Dec 4, 2026 · @Redima

**Fund Monitoring System**

**Super Admin Manual**

**Manual Version 1.0 · System Version 1.2.9**

**December 2026**

## Contents of This Guide

**1. Introduction**

- A. Overview
- B. Objectives
- C. Super Admin Role, Access and Permission
- D. System Features

**2. Getting Started**

- I. Log-in / Sign in
- II. Main Window
- III. Admin Tab Navigation

**3. Admin Tab**

- IV. Roles
- V. Existing Users
- VI. Audit Log
- VII. Pamana User List

**4. Other Modules**

- VIII. Other Tabs
- IX. Account Options
- X. Setting Up a New User

**Appendix A: Approvals**

## INTRODUCTION

### A. Overview

The Fund Monitoring System (FMS) is a Windows desktop application of the Financial Services Division of the National Museum of the Philippines (NMP). It records allotments, earmarks, obligations and disbursements, and shows how each division or office uses its budget.

This manual guides the **Super Admin** in using FMS. The Super Admin is the highest-level account. Besides the tabs ticked on the account, the Super Admin has the **Admin** tab, where roles, user accounts, PAMANA log-ins and the system-wide Audit Log are managed.

For the day-to-day modules (Dashboard, User Management, Data Lists, Budget UI, Disbursement UI, Client UI and Division Allotments), see the Administrator, Budget Staff and Disbursement Staff manuals.

### B. Objectives

The Admin tab helps the Super Admin to:

- define roles and the permissions that each role gives;
- create user accounts and assign their role, division/office and tabs;
- let NMP employees log in to FMS with their PAMANA username and password;
- review every change made in FMS through one Audit Log, filtered by action, user or text.

### C. Super Admin Role, Access and Permission

A Super Admin account has the user type **super admin** (capital letters do not matter). FMS adds the **Admin** tab at the end of the tab row only for this user type.

The other tabs depend on the permissions ticked on the Super Admin's own account, the same as any user:

| Permission | Tab or view it opens |
| --- | --- |
| Fund\_Monitoring | 📊 Dashboard |
| User\_Management | 👥 User Management |
| Data\_Lists | 📄 Data Lists |
| Budget\_Staff\_Interface | 🗂 Budget UI |
| Accounting\_Staff\_Interface | 📊 Disbursement UI |
| Client\_User\_Interface | 📁 Client UI |
| Allotment\_List | 📋 Division Allotments |
| About\_Us | ℹ️ About Us |
| Chief\_Administrative\_Officer | Chief Administrative Officer (CAO) window |
| (all users) | 💬 Messages |
| (user type super admin) | Admin |

In the Admin tab, the Super Admin:

1. **can** add, rename, delete and set the permissions of roles;
2. **can** create user accounts and change any user's role, division/office and permissions;
3. **can** activate PAMANA accounts for FMS and sync their passwords;
4. **can** view and search the full Audit Log and the details of each entry;
5. **cannot** edit or delete Audit Log entries; the log is read only;
6. **cannot** change a PAMANA password from FMS; passwords are changed in PAMANA, then synced.

### D. System Features

1. **Role Management.** Lists roles with their permissions, and lets you add, edit and delete roles.
2. **Role-based Permissions.** Choosing a role for a user ticks that role's permissions automatically. You can then adjust the ticks for that user.
3. **User Accounts.** Creates accounts with a hashed password, and edits each user's role, division/office and tabs.
4. **PAMANA Log-in.** Links PAMANA accounts to FMS, so users sign in with their PAMANA username and password.
5. **Audit Log.** Shows every logged action with the date/time, user, table and action, and the old and new values of each change.

## E. Getting Started

### I. Log-in / Sign in

1. **Open the application.** Double-click the **FundApp** shortcut on the desktop. FMS checks for a newer version first. If one is available, the **Update Available** message asks whether to install it now. The splash screen *National Museum Fund Monitoring System – Loading, please wait...* then appears.
2. **Enter your Username and Password.** On the **Login – Welcome Back** panel, type your FMS User ID or your PAMANA username in **Username**, and your password in **Password**.
3. **Show Password.** Tick **Show Password** to show or hide what you typed.
4. **Remember Me.** Leave **Remember Me** unticked. A Super Admin account should never be saved on a shared computer.
5. **Click Confirm** to sign in, or **Cancel** to close the window.

If a field is empty, FMS shows *Please enter both username and password*. A wrong username or password shows *Invalid username or password.*

> Figure A – Log-in window (insert screenshot)

### II. Main Window

After login, FMS opens the main window in full screen (Figure B).

1. **Title Bar.** Shows *National Museum of the Philippines – Fund Monitoring System* (Figure B.1).
2. **Notifications Bell.** The red badge shows the number of unread messages and pending support items (Figure B.2).
3. **User Menu.** Click your name at the top right for Dark Mode, View Active Users, Refresh, Support Inbox, Change Password and Logout (Figure B.3).
4. **Welcome Banner.** A scrolling line greets you with your name and user type (Figure B.4).
5. **Module Tabs.** The tabs ticked on your account, then 💬 Messages, ℹ️ About Us and, last, **Admin** (Figure B.5).
6. **Working Area.** The selected tab opens here. A tab shows *Loading Please wait...* the first time it is opened (Figure B.6).

> Figure B – Main window with the Admin tab (insert screenshot)

### III. Admin Tab Navigation

Click the **Admin** tab. Its left sidebar, **ADMIN**, has four views, and **Roles** opens first (Figure C):

| Sidebar button | Use it to |
| --- | --- |
| Roles | Add, edit and delete roles and their permissions |
| Existing Users | Create users and change their role, division/office and permissions |
| Audit Log | Review every logged change in FMS |
| Pamana User List | Activate PAMANA accounts for FMS and sync their passwords |

Click a sidebar button to open its view. Each view loads fresh from the database when opened.

> Figure C – Admin tab sidebar (insert screenshot)

## IV. Roles

A role is a named set of permissions. The role name becomes the user's **User Type**, and the role's permissions are ticked on the user when the role is chosen. Click **Roles** in the ADMIN sidebar to open **Role Management** (Figure D).

The table shows each role's ID, Role Name and Permissions. A role with none shows *No permissions*.

1. **Add a role.** Click **Add Role**, type the name in *Enter new role name:* and click **OK**. FMS shows *Role Added Successfully!* The new role has no permissions yet.
2. **Edit a role.** Select it and click **Edit Role**, or double-click it. In **Edit Role – \<name>**, change the **Role Name** and tick the permissions under **Assign Permissions**, then click **Save Changes**. FMS shows *Role '...' updated with N permissions!*
3. **Delete a role.** Select it, click **Delete Role**, and confirm *Delete role '...'?* FMS shows *Role deleted!*
4. **Refresh.** Click **Refresh** to reload the list.

**Important:**

- FMS checks some role names in its code: **super admin** (Admin tab), **Administrator**, **Moderator**, **Budget Staff**, **Disbursement Staff** and **Client User**. Do not rename or delete these roles, or their users lose the behaviour that goes with them.
- Changing a role's permissions does **not** change users who already have that role. Their tabs are stored on each user. Update them in **Existing Users**.
- Deleting a role does not change the User Type of users who have it. Give those users another role first.

> Figure D – Role Management (insert screenshot)

## V. Existing Users

Click **Existing Users** to open **Users Information** (Figure E). The table shows each user's Name, User ID, User Type, Office and Permissions. Type in **Search users...** to find a user by any of these.

### 1. Create a User

1. Click **Insert New User**. The **User Management Account** form opens.
2. Fill in **Name** (full name), **User ID** (the username), **Password**, **Office/Division** and **Role**.
3. Click **Insert User**. FMS shows *User Created!*

All fields are required; otherwise FMS shows *Fill all fields*. The password is saved encrypted. The new user gets the permissions of the chosen role. For PAMANA users, use **Pamana User List** instead (section VII).

### 2. Change a User's Role, Office and Tabs

1. Select the user and click **Edit User**. **Edit User Permissions** opens with the user's name and current role at the top.
2. Choose the **Role**. The permission boxes change to that role's permissions.
3. Choose the **Division/Office** from the list of divisions.
4. Tick or untick the permissions for this user only: User\_Management, Data\_Lists, Fund\_Monitoring, Budget\_Staff\_Interface, Accounting\_Staff\_Interface, Client\_User\_Interface, About\_Us, Allotment\_List and Chief\_Administrative\_Officer.
5. Click **Save Changes**. FMS shows *User updated successfully!*

If no division is chosen, FMS shows *Select a Division/Office*. The user sees the new tabs the next time they log in.

To change a user's name, User ID or password, or to delete a user, use **👥 User Management** (see the Administrator Manual).

> Figure E – Existing Users (insert screenshot)

## VI. Audit Log

The Audit Log lists every action logged in FMS, newest first. Click **Audit Log** (Figure F). The header shows the number of records that match the filters.

1. **Filter.** Choose an **Action** (or *All actions*) and a **Name** (or *All users*).
2. **Search.** Type in **Search...** to find text in the date/time, user, table, action, record ID or details.
3. **Clear and Refresh.** Click **Clear** to reset the filters, or **Refresh** to reload the current page.
4. **Read the table.** Each row shows the Date/Time, User, Table and Action. The number of rows per page fits the window. Use **Prev** and **Next**; the footer shows *Page X of Y*.
5. **View details.** Double-click a row to open **Audit Information Details**. The left side shows the user and the action. The right side shows the record it refers to and, depending on the action, the **Changes** (old and new value of each field), the **New Insert**, or the **Deleted Record**. Click **Close** or press **Esc**.

The Audit Log is read only. Entries cannot be edited or deleted.

> Figure F – Audit Log (insert screenshot)

## VII. Pamana User List

The Pamana User List links PAMANA accounts to FMS, so that employees log in with their PAMANA username and password. Click **Pamana User List** (Figure G).

The table lists every PAMANA account with its **Pamana Username**, the linked **FMS Username**, and its **Status**: **Activated** (green) or **Not Activated** (red). Type in **Search Pamana users...** to find one.

### 1. Activate a PAMANA Account

1. Double-click a **Not Activated** account.
2. Confirm *Activate '...' for FMS login (including password)?*
3. FMS copies the PAMANA password to FMS:
   1. If an FMS user already has the same User ID, that user is linked to PAMANA.
   2. Otherwise, FMS creates a new user with no role, no office and no permissions.
4. FMS shows *'...' is now activated, including the password. Set their role/permissions in the 'Existing Users' tab.* Do this right away (section V.2); until then the user sees only Messages.

FMS refuses an account that has no password in PAMANA (*has no password hash in Pamana*) or that is inactive in PAMANA (*is inactive in Pamana*).

### 2. Sync Passwords

When a user changes their password in PAMANA, FMS needs the new one.

1. **One user.** Double-click an **Activated** account and confirm *Sync the password again from Pamana?* FMS shows *Password synced for '...'.*
2. **All users.** Click **Sync All** and confirm. FMS shows *Password synced for N user(s).* and lists any account it skipped, with the reason.

> Figure G – Pamana User List (insert screenshot)

## VIII. Other Tabs

The other tabs work the same for the Super Admin as for any user with the same permission. See the matching manual:

| Tab | Manual |
| --- | --- |
| 📊 Dashboard, 👥 User Management, 📄 Data Lists, 📁 Client UI | Administrator Manual |
| 🗂 Budget UI | Budget Staff Manual |
| 📊 Disbursement UI | Disbursement Staff Manual |
| 📋 Division Allotments, 💬 Messages, ℹ️ About Us | Any of the manuals |

**Chief\_Administrative\_Officer.** Tick this permission only for the Chief Administrative Officer. It opens the CAO window instead of the regular main window.

## IX. Account Options

Click your name at the top right of the main window:

1. **🌙 Dark Mode** switches between the dark and light theme.
2. **👥 View Active Users** lists who is ● Online or ● Offline.
3. **🔄 Refresh** reloads all tabs.
4. **✉ Support Inbox** opens the Support Inbox.
5. **🔒 Change Password** asks for your **Current Password**, **New Password** and **Confirm New Password**. Click **✔ Confirm**. If your account uses your PAMANA password, change it in PAMANA, then sync it in **Pamana User List**.
6. **🚪 Logout** ends your session and returns to the login window.

FMS logs you out after 15 minutes without activity and shows *Session expired due to inactivity.* Lock or log out of your computer whenever you leave it.

## X. Setting Up a New User

Follow these steps when a new employee needs FMS:

1. **Check the role.** In **Roles**, confirm that the role for the employee exists and has the right permissions.
2. **Create the account.**
   1. If the employee has a PAMANA account, open **Pamana User List** and double-click their username to activate it.
   2. Otherwise, open **Existing Users** and click **Insert New User**.
3. **Set the role, office and tabs.** In **Existing Users**, select the user, click **Edit User**, choose the **Role** and **Division/Office**, adjust the permissions, and click **Save Changes**.
4. **Test.** Ask the employee to log in and confirm that they see the right tabs.
5. **Check the Audit Log** from time to time for unusual deletions or changes.

When an employee leaves or changes office, update or remove their account the same day.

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
