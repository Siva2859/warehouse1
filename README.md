# WarehouseIQ — Smart Warehouse Operations & Order Fulfillment System

> **Tagline:** *"From warehouse data to smarter decisions."*

**WarehouseIQ** is an intelligent warehouse operations control center built for high-throughput fulfillment environments. Unlike traditional CRUD warehouse systems that passively record state changes, WarehouseIQ is powered by a deterministic **Smart Decision Engine** that continuously analyzes real-time stock levels, order deadlines, operational queues, and exceptions to tell warehouse supervisors and operators **exactly what action to take next**.

---

## 🌐 Public Demo URL & Healthcheck

- **Live Web Application:** `https://YOUR-DEPLOYMENT-URL` *(Deployable on Railway / Render / Fly.io)*
- **API Documentation & Swagger UI:** `https://YOUR-DEPLOYMENT-URL/docs`
- **Health Check Endpoint:** `https://YOUR-DEPLOYMENT-URL/health`

---

## 🚀 Quickstart & Commands

### Local Development
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run local server with hot reload
uvicorn backend.main:app --reload
```
Visit **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser.

### Railway Production Start Command
```bash
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```
*(Automatically configured in `Procfile` and `railway.toml`)*

---

## 🔐 Railway Environment Variables Configuration

Configure the following environment variables in your Railway Project Settings:

| Variable | Description | Example / Default |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL connection string (Automatically supplied when attaching Railway PostgreSQL) | `postgresql://user:pass@host:port/db` |
| `SECRET_KEY` | Strong random secret key for signing JWT tokens (Required in production) | `(generate strong 32+ char key)` |
| `ADMIN_EMAIL` | Administrator user email address | `admin@warehouseiq.internal` |
| `ADMIN_USERNAME` | Administrator username | `admin` |
| `ADMIN_PASSWORD` | Administrator initial password (Required in production) | `(strong password)` |
| `ADMIN_FIRST_NAME` | Administrator first name | `Warehouse` |
| `ADMIN_LAST_NAME` | Administrator last name | `Administrator` |
| `ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT token validity window in minutes | `1440` (24h) |
| `COOKIE_SECURE` | Enforces Secure flag on HTTPS session cookies in production | `true` |
| `CORS_ORIGINS` | Comma-separated list of allowed origins | `https://your-app.up.railway.app` |
| `ENVIRONMENT` | Deployment environment mode | `production` |

---

## ☁️ Deploying to Railway

1. Push this repository to GitHub.
2. In [Railway](https://railway.app/), click **New Project** $\to$ **Deploy from GitHub repo**.
3. Select your repository.
4. (Optional) Add a PostgreSQL database to the project; Railway will automatically populate `DATABASE_URL`.
5. In your Railway service settings, navigate to **Variables** and configure the required variables listed above.
6. Railway will automatically build using Nixpacks and verify the healthcheck at `/health`.

---

## 🎯 The Hackathon Problem & Solution

### The Problem
Warehouses process hundreds of high-mix, variable-urgency orders simultaneously. Operations teams frequently face:
- **Blind stockouts** and missed customer SLAs caused by naive FIFO allocation.
- **Picker route inefficiencies** across sprawling warehouse aisles and storage zones.
- **Workflow bottlenecks** (e.g., packing bench backlogs) that strangle fulfillment velocity.
- **Unresolved exceptions** (damaged packaging, missing units) that silently stall orders.

### The WarehouseIQ Solution
WarehouseIQ provides a centralized **Smart Action Center** with deterministic **Explainable Decision Intelligence**:
1. **Intelligent Stock Allocation:** High-priority orders are expedited with partial stock allocations when necessary, while lower-priority orders are placed on hold under an inventory scarcity protection policy.
2. **Reorder Recommendations:** Automatically flags low-stock and out-of-stock items with recommended batch reorder quantities and safety buffer thresholds.
3. **Picking Route Optimization:** Sorts picking queues by priority score, due date urgency, and shelf bin locations ($A \to B \to C$).
4. **Bottleneck Diagnostics:** Automatically detects operational backlogs across picking, packing, quality check, and dispatch stages, advising on immediate staff reallocation.
5. **Exception Resolution Advisor:** Identifies buffer stock in alternative storage bins for immediate 1-click replacement of damaged items.
6. **Warehouse Health Score:** Computes real-time 0-100 composite index tracking inventory health, fulfillment progress, exception triage, bottleneck balance, and SLA compliance.
7. **Explainable Warehouse Copilot:** Deterministic Q&A grounded in live database state.
8. **Role-Based Access Control (RBAC):** Multi-tier backend permission architecture separating ADMIN, MANAGER, OPERATOR, and VIEWER roles.

---

## 👥 Role-Based Permissions Matrix

| Resource / Action | ADMIN | MANAGER | OPERATOR | VIEWER |
| :--- | :---: | :---: | :---: | :---: |
| **Command Center Dashboard** | View & Manage | View & Manage | View & Manage | View Only |
| **Orders & Allocation** | Full Access | Full Access | Full Access | View Only |
| **Inventory & Restock** | Full Access | Full Access | Operational Actions | View Only |
| **Operations & Stages** | Full Access | Full Access | Full Access | View Only |
| **Exceptions Reporting & Resolution** | Full Access | Full Access | Full Access | View Only |
| **Analytics Dashboard** | View | View | View | View |
| **Simulations (Surge / Stockout / Delay)** | Full Access | 403 Forbidden | 403 Forbidden | 403 Forbidden |
| **Workspace Reset & Demo Seed** | Full Access | 403 Forbidden | 403 Forbidden | 403 Forbidden |
| **User Administration** | Full Access | 403 Forbidden | 403 Forbidden | 403 Forbidden |

---

## 📡 REST API Endpoints

| Method | Endpoint | Access Level | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Root health check for uptime monitors & Railway |
| `GET` | `/api/system/health` | Public | System health check |
| `POST` | `/api/auth/login` | Public | Authenticates user & issues JWT token + HttpOnly cookie |
| `POST` | `/api/auth/logout` | Public | Clears authentication cookie |
| `GET` | `/api/auth/me` | Authenticated | Current user profile |
| `PUT` | `/api/auth/profile` | Authenticated | Update user profile & notification preferences |
| `POST` | `/api/auth/change-password` | Authenticated | Change user password |
| `GET` | `/api/auth/users` | **ADMIN** | List all workspace users |
| `POST` | `/api/auth/users` | **ADMIN** | Create a new user with specific role |
| `POST` | `/api/system/reset-demo` | **ADMIN** | Resets warehouse workspace to clean state |
| `POST` | `/api/system/seed-demo` | **ADMIN** | Seeds scenario demonstration dataset |
| `POST` | `/api/simulation/surge` | **ADMIN** | Injects high-priority order surge |
| `POST` | `/api/simulation/stockout` | **ADMIN** | Simulates sudden inventory stockout |
| `POST` | `/api/simulation/packing-delay` | **ADMIN** | Simulates packing station bottleneck |
| `GET` | `/api/dashboard/stats` | Authenticated / Public | High-level KPIs, fulfillment rate, health score |
| `GET` | `/api/dashboard/health-score` | Authenticated / Public | Composite 5-factor warehouse health score |
| `GET` | `/api/dashboard/smart-actions` | Authenticated / Public | Prioritized operational decision recommendations |
| `GET` | `/api/inventory` | Authenticated / Public | SKU catalog with search and status |
| `POST` | `/api/inventory` | **ADMIN, MANAGER, OPERATOR** | Register new SKU |
| `PUT` | `/api/inventory/{id}` | **ADMIN, MANAGER, OPERATOR** | Modify inventory details |
| `POST` | `/api/inventory/{id}/replenish` | **ADMIN, MANAGER, OPERATOR** | Restock inventory units & log transaction |
| `GET` | `/api/orders` | Authenticated / Public | Order list with priority scores |
| `POST` | `/api/orders` | **ADMIN, MANAGER, OPERATOR** | Create new order |
| `POST` | `/api/orders/{id}/allocate` | **ADMIN, MANAGER, OPERATOR** | Execute stock allocation engine |
| `POST` | `/api/orders/{id}/hold` | **ADMIN, MANAGER, OPERATOR** | Place order on hold |
| `POST` | `/api/operations/advance-stage/{id}` | **ADMIN, MANAGER, OPERATOR** | Advance order to next workflow stage |
| `POST` | `/api/exceptions` | **ADMIN, MANAGER, OPERATOR** | Log warehouse floor exception |
| `POST` | `/api/exceptions/{id}/resolve` | **ADMIN, MANAGER, OPERATOR** | Resolve exception & replace damaged stock |
| `POST` | `/api/copilot/query` | Authenticated / Public | Explainable Warehouse Copilot Q&A |
| `GET` | `/api/analytics/summary` | Authenticated / Public | Operational analytics & SLA metrics |

---

## 🧪 Automated Testing

Run the full automated test suite:

```bash
# 1. Full Production-Readiness Audit Suite (All 18 Checks)
python -m backend.test_production_audit

# 2. Authentication, Security & RBAC Suite (17 Security Invariants)
python -m backend.test_auth_and_rbac

# 3. Backend API & Decision Engine Tests
python -m backend.test_backend

# 4. Enhancement & Audit Verification Tests
python -m backend.test_enhancements

# 5. End-to-End Judge Scenario & Static Asset Verification
python -m backend.test_frontend_and_flow

# 6. Order Creation & Multi-Item Allocation Workflow Tests
python -m backend.test_order_creation_flow
```
