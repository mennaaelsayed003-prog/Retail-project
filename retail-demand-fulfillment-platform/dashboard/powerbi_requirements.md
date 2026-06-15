# Power BI Dashboard Requirements

## Connection Details
- **Server**: localhost (if local) or postgres (if in network)
- **Port**: 5432
- **Database**: retail_analytics
- **Authentication**: Database (Username/Password)
- **Schema**: warehouse

## Pages & Visuals

### 1. Executive Overview
- **KPIs**:
    - Total Sales: `SUM(fact_sales[sales])`
    - Total Profit: `SUM(fact_sales[profit])`
    - Total Orders: `DISTINCTCOUNT(fact_sales[order_id])`
    - Avg Delivery Days: `AVERAGE(fact_fulfillment[delivery_days])`
- **Charts**:
    - Sales vs Profit by Month (Line and clustered column chart)
    - Sales by Category (Donut chart)

### 2. Demand Trends
- **Charts**:
    - Monthly Sales Growth (Line chart)
    - Sales by Region (Map)
    - Top 10 Products by Sales (Bar chart)

### 3. Inventory Monitoring
- **Charts**:
    - Stock Level vs Reorder Point (Clustered bar chart)
    - Warehouse Capacity Utilization (Gauge)
    - Low Stock Alert List (Table)

### 4. Fulfillment Analytics
- **Charts**:
    - Fulfillment Status Ratio (Pie chart: On-time vs Late)
    - Delivery Days by Ship Mode (Box plot or Bar chart)
    - Region-wise Late Shipments (Heat map)

### 5. Warehouse Operations
- **Charts**:
    - Event Volume by Type (Funnel chart)
    - Daily Event Trend (Area chart)
    - Most Active Warehouses (Tree map)
