# Fund Monitoring System — Overview

**Version 1.2.9** | NMP Financial Services Division

---

## System Purpose & Organization

The **Fund Monitoring System (FMS)** is a desktop application built for the **National Mapping and Resource Information Authority (NAMRIA) — Financial Services Division**. It provides a centralized platform for tracking fund allocations, monitoring budget utilization, managing disbursements, and maintaining master data lists across organizational units.

The system serves multiple user roles—from budget staff and accounting personnel to client users and administrators—each with tailored interfaces and permissions. It replaces manual spreadsheet-based tracking with a structured, auditable, role-based workflow.

---

## Architecture Overview

The application follows a **modular, tab-based architecture** built on Python's `tkinter` and `customtkinter` for a modern UI. The main window (`Main_Window.py`, ~2063 lines) acts as a shell that dynamically loads feature modules as tabs based on the authenticated user's permissions.

### Key Architectural Patterns

| Pattern | Description |
|---------|-------------|
| **Lazy-Loading Tabs** | Tabs load on first click with a "Loading..." placeholder. Views are cached after creation for instant subsequent switches. |
| **Sidebar Navigation** | Each major module (Dashboard, Budget, Disbursement, Data Lists) uses a collapsible sidebar with custom-styled CTkButtons for view switching. |
| **Frame Caching** | Created frames are stored in `self.frames` dictionaries to avoid re-instantiation; double-click reloads a view. |
| **Theme Persistence** | Dark/light mode toggle with persistence in `settings.ini`; all forms accept `dark_mode` parameter. |

### Session & State Management

A minimal `session.py` module holds global state:

```python
current_user = None   # username
user_office = None    # office assignment
user_role = None      # role string (Admin, Budget Staff, etc.)
```

The main window runs a **heartbeat thread** (every 60s) updating `UserActivity` table for active-user tracking, and an **inactivity timer** (15 min) that auto-logs out idle sessions.

---

## Technology Stack

| Category | Technologies |
|----------|--------------|
| **Language & UI** | Python 3.x, tkinter (stdlib), customtkinter (modern themed widgets) |
| **Database** | Microsoft SQL Server, pyodbc with ODBC Driver 17, TCP/IP forced (DBMSSOCN) |
| **Security** | bcrypt for password hashing, OpenCV LBPH face recognition, haarcascade_frontalface_default.xml |
| **Data & Export** | pandas (Excel import/export), openpyxl engine |
| **Packaging** | PyInstaller (multiple .spec files), Inno Setup scripts for installer |
| **Configuration** | config.ini (database credentials), settings.ini (theme preference), version.txt (app version) |

---

## Core Modules

### 1. Dashboard — Fund Monitoring (`DashboardForm.py`)

The primary operational view with five sub-views:

| View | Component | Description |
|------|-----------|-------------|
| 📰 News Feed | `HomeFrame` | Announcements, circulars, role-aware content |
| 📄 Claims' Status | `OBDisViewFrame` | Obligation/Disbursement tracking with filters |
| 🏢 Centrally Managed Claims | `CentrallyManagedForm` | Central office claim oversight |
| 📊 Office Utilization | `OfficeUtilization` | Budget utilization rates per office |
| 📘 UACS Breakdown | `UACSBreakdown` | Expense classification by UACS codes |

### 2. Budget Staff Interface (`BudgetForm.py`)

Seven analytical views for budget officers:

- Budget Utilization
- Available Fund
- Earmarked PRs
- Comparison Forms
- BFAR Reporting
- Summary Report
- Budget Utilization Rate

### 3. Accounting Staff Interface (`DisbursementForm.py`)

| View | Component |
|------|-----------|
| Disbursements | `DisbursementManager` |
| BFAR1 Disbursement | `DisbursementSummaryForm` |

Both views use a loading screen with `after()` scheduling for smooth async initialization.

### 4. Data Lists (`DataLists.py`)

Master data maintenance with split-view (left: section selector, right: paginated table). Five tables:

| Section | Table | Columns | Features |
|---------|-------|---------|----------|
| Division / Offices | `offices` | ID, Office Name, Head, Designation | Pagination, filter, CRUD, import/export |
| UACS | `uacs` | ID, Code, Description | Pagination, filter, CRUD, import/export |
| Funding Source | `funding_sources` | ID, Source | Pagination, filter, CRUD, import/export |
| PAP MFO | `PAP_MFO` | ID, PAP MFO | Pagination, filter, CRUD, import/export |
| Payee / Creditors | `payees` | ID, Payee Name | Pagination, filter, CRUD, import/export |

All tables support: real-time filtering, pagination (dynamic page size), Excel import/export with audit logging, duplicate prevention, and double-click edit.

### 5. User Management (`User_Management.py`)

Full CRUD for system users with:

- Search/filter by username, role, office, status
- 7 permission checkboxes (mapped to tab access)
- Office dropdown populated from `offices` table
- Face photo upload or webcam capture
- bcrypt password hashing (legacy plaintext fallback)
- Mask/unmask passwords in grid
- Export user photos
- Comprehensive audit trail on create/update/delete

### 6. About Us (`About_Us.py`)

Editable application metadata (`about_info` table) + paginated staff directory with photos from database. Admin/Moderator roles can edit staff entries. Audit logging on changes.

---

## Authentication & Security

### Login Flow (`login_form.py`)

| Feature | Description |
|---------|-------------|
| **Split-Screen Design** | Left: branding/illustration. Right: login form with "Remember me" credential storage. |
| **Dual Auth Modes** | Standard username/password **or** face recognition via OpenCV LBPH. |
| **Password Handling** | bcrypt primary; falls back to legacy plaintext for migration. Auto-hashes on first login. |
| **Face Recognition** | LBPH recognizer trained from stored face photos; haarcascade for detection; eye-open liveness check. |
| **Auto-Training** | If `face_model.yml` missing, auto-trains from `users.face_photo` on startup. |

### Audit Trail

Centralized via `audit_log.log_audit_event()`. Captures:

- User ID & name (from session)
- Action: CREATE / UPDATE / DELETE / IMPORT / EXPORT
- Table/module name
- Record ID
- Field-level details (old → new values)

Applied in: User Management, Data Lists, About Us, and all import/export operations.

---

## Role-Based Permissions

Seven granular permissions control tab visibility in the main window:

| Permission | Tab / Module | Typical Roles |
|------------|--------------|---------------|
| Fund_Monitoring | Dashboard (Fund Monitoring) | All staff |
| User_Management | User Management | Admin, IT |
| Data_Lists | Data Lists | Admin, Budget, Accounting |
| Budget_Staff_Interface | Budget Staff Interface | Budget Staff |
| Accounting_Staff_Interface | Accounting Staff Interface | Accounting Staff |
| Client_User_Interface | Client User Interface | Client Users |
| About_Us | About Us | All |
| Allotment_List | Allotment List | Budget, Accounting |

**Super Admin** (role = "Super Admin") receives an additional **Admin** tab for `RoleManagementView` (managing the permission matrix itself). The **Messages** tab (notifications/support) is always visible with real-time unread count polling.

---

## Database Schema (Key Tables)

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| `users` | Authentication & profiles | id, username, password_hash, full_name, role, office_id, face_photo, permissions |
| `offices` | Organizational units | id, office_name, office_head, head_designation |
| `uacs` | Unified Account Code Structure | id, code, description |
| `funding_sources` | Fund sources | id, source |
| `PAP_MFO` | Program/Activity/Project MFO | id, pap_mfo |
| `payees` | Creditors/payees | id, payee_name |
| `about_info` | App metadata | id, field_name, field_value |
| `staff_directory` | Staff profiles for About Us | id, name, position, office, photo, bio |
| `UserActivity` | Heartbeat/active tracking | user_id, last_seen, status |
| `audit_log` | Audit trail | id, user_id, user_name, action, table_name, record_id, details, timestamp |
| `notifications` / `support_tickets` | Messaging system | id, user_id, title, message, read_status, created_at |

Connection uses SQL authentication (UID/PWD) via `config.ini`. Local-server detection rewrites server to `127.0.0.1,1433` for lower latency. TCP/IP forced via `Network=DBMSSOCN` to avoid named-pipes/IPv6 delays.

---

## Deployment & Configuration

### Configuration Files

```ini
# config.ini
[database]
server = YOUR_SQL_SERVER
database = FMS_Database
uid = fms_user
pwd = ********

# settings.ini
[appearance]
theme = dark  # or light

# version.txt
1.2.9
```

### PyInstaller Build

Multiple `.spec` files for different entry points (main app, login, utilities). Inno Setup scripts (`.iss`) create Windows installers with:

- ODBC Driver 17 prerequisite check
- Start Menu shortcuts
- Uninstaller
- Version metadata

### Runtime Requirements

- Windows 10/11
- Microsoft ODBC Driver 17 for SQL Server
- Network access to SQL Server (port 1433)
- Webcam (optional, for face recognition)

---

## User Workflow

### Typical Session

1. **Launch** → Splash screen → Login form (split-screen)
2. **Authenticate** → Username/password *or* Face recognition
3. **Session init** → Load permissions → Build tab bar (only permitted tabs)
4. **Heartbeat starts** → Background thread updates `UserActivity` every 60s
5. **Navigate** → Click tab → Lazy-load view (shows "Loading..." then caches)
6. **Work** → Use sidebar navigation within module → Filter, paginate, CRUD, export
7. **Audit** → All changes automatically logged with field-level diffs
8. **Idle timeout** → 15 min inactivity → Auto-logout → Return to login

### Key UX Details

- **Notifications bell** in header with badge count; dropdown panel for messages & support tickets
- **Dark/light toggle** in header persists to `settings.ini`
- **Collapsible sidebars** in all modules (toggle button ☰/⫶)
- **Double-click any sidebar item** to force-reload that view
- **Responsive tables** — column widths adapt; horizontal scroll when needed

---

*Fund Monitoring System — NMP Financial Services Division*  
*Version 1.2.9 | Built with Python, tkinter, customtkinter & SQL Server*