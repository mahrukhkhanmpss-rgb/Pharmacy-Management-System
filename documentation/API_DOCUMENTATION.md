# REST API Documentation
## Pharmacy Inventory and Sales Management System
**FastAPI Swagger UI:** `http://localhost:8000/docs`  
**ReDoc Specification:** `http://localhost:8000/redoc`

---

## Base Configuration
- **Base URL:** `http://localhost:8000/api`
- **Authentication Scheme:** HTTP Bearer JWT (`Authorization: Bearer <TOKEN>`)
- **Token Validity:** 12 Hours (Configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`)

---

## Endpoint Catalog

### 1. Authentication (`/api/auth`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `POST` | `/auth/login` | Form-encoded OAuth2 login | Public |
| `POST` | `/auth/json-login` | JSON login with username & password | Public |
| `GET` | `/auth/me` | Current authenticated user profile | Authenticated |
| `GET` | `/auth/users` | List all system accounts | Admin |
| `POST` | `/auth/users` | Register new system user | Admin |

### 2. Medicines & Inventory (`/api/medicines`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/medicines` | Query catalog with search, category & low-stock filters | Authenticated |
| `GET` | `/medicines/{id}` | Detailed medicine info including all active batches | Authenticated |
| `GET` | `/medicines/barcode/{code}` | Fast barcode scanner lookup | Authenticated |
| `GET` | `/medicines/alerts/low-stock` | Medicines below reorder threshold | Authenticated |
| `GET` | `/medicines/alerts/expiry` | Batches near expiry (<=90d) or expired | Authenticated |
| `POST` | `/medicines` | Create medicine (validates price & uniqueness) | Admin, Pharmacist |
| `PUT` | `/medicines/{id}` | Update medicine details | Admin, Pharmacist |
| `DELETE` | `/medicines/{id}` | Safe delete or deactivate if transactions exist | Admin |
| `POST` | `/medicines/adjust-stock` | Perform stock audit / damage / disposal adjustment | Admin, Pharmacist |

### 3. Categories (`/api/categories`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/categories` | List all therapeutic categories | Public |
| `POST` | `/categories` | Create new drug class category | Admin, Pharmacist |

### 4. Suppliers & Procurement (`/api/suppliers`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/suppliers` | List active suppliers | Authenticated |
| `GET` | `/suppliers/{id}` | Single supplier record | Authenticated |
| `POST` | `/suppliers` | Register new distributor | Admin, Pharmacist |
| `PUT` | `/suppliers/{id}` | Update supplier profile | Admin, Pharmacist |
| `DELETE`| `/suppliers/{id}` | Soft delete supplier | Admin |
| `GET` | `/suppliers/{id}/performance` | Order history & total procurement spend | Authenticated |

### 5. Purchases (`/api/purchases`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/purchases` | List procurement purchase orders | Authenticated |
| `GET` | `/purchases/{id}` | Detailed purchase invoice with line items | Authenticated |
| `POST` | `/purchases` | Create purchase, auto-create batches & restock | Admin, Pharmacist |

### 6. Point of Sale & Billing (`/api/sales`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/sales` | List sales with date and customer filters | Authenticated |
| `GET` | `/sales/{id}` | Retrieve sale invoice for re-printing | Authenticated |
| `POST` | `/sales/checkout` | Process POS checkout (FEFO batch deduction & loyalty) | Authenticated |

### 7. Sales Returns & Refunds (`/api/returns`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/returns` | List processed return vouchers | Authenticated |
| `POST` | `/returns` | Refund line items & restock medicine batch | Admin, Pharmacist |

### 8. Customers & Loyalty (`/api/customers`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/customers` | List customers with search | Authenticated |
| `GET` | `/customers/{id}` | Single customer profile | Authenticated |
| `POST` | `/customers` | Register customer | Authenticated |
| `PUT` | `/customers/{id}` | Update customer | Authenticated |
| `GET` | `/customers/{id}/loyalty-history` | Audit ledger of points earned & redeemed | Authenticated |
| `POST` | `/customers/redeem-loyalty` | Redeem points for discount | Authenticated |

### 9. Dashboard Analytics (`/api/dashboard`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/dashboard/stats` | KPI summary cards | Authenticated |
| `GET` | `/dashboard/charts/daily-sales` | 14-day daily sales trend | Authenticated |
| `GET` | `/dashboard/charts/category-sales` | Sales breakdown by therapeutic category | Authenticated |
| `GET` | `/dashboard/charts/top-medicines` | Top 5 best-selling medicines | Authenticated |
| `GET` | `/dashboard/charts/demand-prediction` | Daily velocity & 30-day demand forecast | Authenticated |

### 10. University Reports (`/api/reports`)
| Method | Endpoint | Underlying Query / View |
|--------|----------|-------------------------|
| `GET` | `/reports/daily-sales` | Daily sales summary with discounts & net revenue |
| `GET` | `/reports/monthly-sales` | Monthly sales grouped by payment method |
| `GET` | `/reports/inventory-valuation` | Category valuation (Total Cost vs Retail vs Expected Profit) |
| `GET` | `/reports/low-stock` | Deficit quantities and procurement cost estimates |
| `GET` | `/reports/expiry-alerts` | Batches within 90 days of expiry with capital at risk |
| `GET` | `/reports/top-selling` | Top 10 medicines by sales revenue and gross profit |
| `GET` | `/reports/supplier-performance` | Orders placed, spend totals, order averages |
| `GET` | `/reports/customer-loyalty` | High-value customers with lifetime spend >= 3,000 |
| `GET` | `/reports/category-profitability`| Gross profit margin % by drug category |
| `GET` | `/reports/sales-returns` | Audited sales returns, refund amounts, and restocked batches |

### 11. Activity Audit Logs (`/api/logs`)
| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| `GET` | `/logs` | System activity audit trail | Admin |
