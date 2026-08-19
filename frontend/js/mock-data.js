/**
 * WarehouseIQ PRO — Central Mock Data & Operations Engine (Standalone Demo Mode)
 */

(function (window) {
  const STORAGE_KEY = "warehouseiq_mock_state_v1";

  // Initial State Factory
  function createInitialState() {
    const now = new Date();

    const inventory = [
      { id: 1, sku: "SKU-KB02", product_name: "Pro Mechanical Keyboard RGB", category: "Peripherals", location: "A-01", stock: 10, reserved: 4, available_stock: 6, reorder_level: 15, reorder_quantity: 50, price: 89.99, status: "LOW_STOCK" },
      { id: 2, sku: "SKU-MS01", product_name: "Ergonomic Optical Wireless Mouse", category: "Peripherals", location: "A-02", stock: 45, reserved: 3, available_stock: 42, reorder_level: 10, reorder_quantity: 40, price: 29.99, status: "HEALTHY" },
      { id: 3, sku: "SKU-MN04", product_name: "27-inch 4K UHD IPS Monitor", category: "Displays", location: "A-03", stock: 0, reserved: 0, available_stock: 0, reorder_level: 5, reorder_quantity: 15, price: 349.99, status: "OUT_OF_STOCK" },
      { id: 4, sku: "SKU-HP05", product_name: "Studio Pro ANC Wireless Headphones", category: "Audio", location: "A-04", stock: 28, reserved: 2, available_stock: 26, reorder_level: 8, reorder_quantity: 20, price: 129.99, status: "HEALTHY" },
      { id: 5, sku: "SKU-CB01", product_name: "Thunderbolt 4 Braided Cable (2m)", category: "Cables", location: "B-01", stock: 148, reserved: 12, available_stock: 136, reorder_level: 30, reorder_quantity: 100, price: 19.99, status: "HEALTHY" },
      { id: 6, sku: "SKU-DK03", product_name: "Universal Quad-Display USB-C Dock", category: "Accessories", location: "B-02", stock: 22, reserved: 3, available_stock: 19, reorder_level: 5, reorder_quantity: 15, price: 249.99, status: "HEALTHY" },
      { id: 7, sku: "SKU-WB05", product_name: "1080p HDR Wide-Angle Webcam", category: "Video", location: "B-03", stock: 8, reserved: 2, available_stock: 6, reorder_level: 10, reorder_quantity: 30, price: 69.99, status: "LOW_STOCK" },
      { id: 8, sku: "SKU-KB02-ALT", product_name: "Pro Mechanical Keyboard (Buffer Stock)", category: "Peripherals", location: "B-04", stock: 35, reserved: 0, available_stock: 35, reorder_level: 10, reorder_quantity: 25, price: 89.99, status: "HEALTHY" },
      { id: 9, sku: "SKU-SS02", product_name: "1TB PCIe Gen4 NVMe Internal SSD", category: "Storage", location: "C-01", stock: 65, reserved: 5, available_stock: 60, reorder_level: 15, reorder_quantity: 50, price: 99.99, status: "HEALTHY" },
      { id: 10, sku: "SKU-SW08", product_name: "Waterproof Activity Smartwatch v2", category: "Wearables", location: "C-02", stock: 7, reserved: 2, available_stock: 5, reorder_level: 10, reorder_quantity: 25, price: 149.99, status: "LOW_STOCK" },
      { id: 11, sku: "SKU-LP01", product_name: "Dual-Arm Counterbalance Desk Mount", category: "Office", location: "C-03", stock: 30, reserved: 2, available_stock: 28, reorder_level: 8, reorder_quantity: 20, price: 59.99, status: "HEALTHY" },
      { id: 12, sku: "SKU-CH07", product_name: "Ergonomic Mesh Executive Chair", category: "Furniture", location: "D-01", stock: 14, reserved: 1, available_stock: 13, reorder_level: 4, reorder_quantity: 10, price: 299.99, status: "HEALTHY" },
      { id: 13, sku: "SKU-ST01", product_name: "Heavy-Duty Steel Utility Shelf Unit", category: "Storage", location: "D-02", stock: 18, reserved: 0, available_stock: 18, reorder_level: 4, reorder_quantity: 10, price: 179.99, status: "HEALTHY" },
      { id: 14, sku: "SKU-PW02", product_name: "1000W Modular Titanium Power Supply", category: "Power", location: "D-03", stock: 0, reserved: 0, available_stock: 0, reorder_level: 4, reorder_quantity: 12, price: 189.99, status: "OUT_OF_STOCK" },
      { id: 15, sku: "SKU-TR02", product_name: "Hydraulic Hand Pallet Jack 2500kg", category: "Equipment", location: "E-01", stock: 6, reserved: 1, available_stock: 5, reorder_level: 2, reorder_quantity: 4, price: 349.99, status: "HEALTHY" },
      { id: 16, sku: "SKU-LB01", product_name: "Thermal Direct Shipping Labels (500ct)", category: "Packaging", location: "E-02", stock: 240, reserved: 10, available_stock: 230, reorder_level: 50, reorder_quantity: 200, price: 8.99, status: "HEALTHY" },
      { id: 17, sku: "SKU-MN05", product_name: "34-inch Curved UltraWide Monitor", category: "Displays", location: "A-03-B", stock: 15, reserved: 0, available_stock: 15, reorder_level: 4, reorder_quantity: 10, price: 549.99, status: "HEALTHY" },
      { id: 18, sku: "SKU-MN06", product_name: "24-inch FHD IPS Desktop Display", category: "Displays", location: "A-03-C", stock: 24, reserved: 1, available_stock: 23, reorder_level: 6, reorder_quantity: 20, price: 189.99, status: "HEALTHY" },
      { id: 19, sku: "SKU-KB03", product_name: "Tenkeyless Wireless RGB Keyboard", category: "Peripherals", location: "A-01-B", stock: 32, reserved: 0, available_stock: 32, reorder_level: 8, reorder_quantity: 25, price: 79.99, status: "HEALTHY" },
      { id: 20, sku: "SKU-MS02", product_name: "Wireless Silent Click Bluetooth Mouse", category: "Peripherals", location: "A-02-B", stock: 55, reserved: 0, available_stock: 55, reorder_level: 12, reorder_quantity: 40, price: 34.99, status: "HEALTHY" },
      { id: 21, sku: "SKU-HP10", product_name: "USB-C Conference Call Headset", category: "Audio", location: "A-04-B", stock: 40, reserved: 0, available_stock: 40, reorder_level: 10, reorder_quantity: 30, price: 69.99, status: "HEALTHY" },
      { id: 22, sku: "SKU-NW01", product_name: "8-Port Gigabit Managed PoE+ Switch", category: "Equipment", location: "D-03-B", stock: 5, reserved: 1, available_stock: 4, reorder_level: 8, reorder_quantity: 20, price: 139.99, status: "LOW_STOCK" }
    ];

    const orders = [
      {
        id: 1042,
        order_number: "ORD-1042",
        customer_name: "Apex Logistics Corp",
        priority: "URGENT",
        status: "CREATED",
        due_date: new Date(Date.now() + 2 * 3600000).toISOString(),
        total_amount: 899.90,
        priority_score: 98,
        priority_reason: "High order value ($899.90), URGENT tier, Due in < 2 hours",
        notes: "Priority enterprise fulfillment wave. Requires immediate picking release.",
        created_at: new Date(Date.now() - 30 * 60000).toISOString(),
        updated_at: new Date(Date.now() - 30 * 60000).toISOString(),
        items: [{ id: 1, inventory_id: 1, sku: "SKU-KB02", product_name: "Pro Mechanical Keyboard RGB", quantity: 10, allocated_quantity: 0, price: 89.99, location: "A-01" }]
      },
      {
        id: 1038,
        order_number: "ORD-1038",
        customer_name: "Quantum Dynamics",
        priority: "HIGH",
        status: "CREATED",
        due_date: new Date(Date.now() + 5 * 3600000).toISOString(),
        total_amount: 349.98,
        priority_score: 82,
        priority_reason: "HIGH priority tier, SLA deadline within operating shift",
        notes: "Standard high priority channel.",
        created_at: new Date(Date.now() - 45 * 60000).toISOString(),
        updated_at: new Date(Date.now() - 45 * 60000).toISOString(),
        items: [
          { id: 2, inventory_id: 2, sku: "SKU-MS01", product_name: "Ergonomic Optical Wireless Mouse", quantity: 2, allocated_quantity: 0, price: 29.99, location: "A-02" },
          { id: 3, inventory_id: 12, sku: "SKU-CH07", product_name: "Ergonomic Mesh Executive Chair", quantity: 1, allocated_quantity: 0, price: 299.99, location: "D-01" }
        ]
      },
      {
        id: 1011,
        order_number: "ORD-1011",
        customer_name: "Horizon Freight Hub",
        priority: "HIGH",
        status: "ALLOCATED",
        due_date: new Date(Date.now() + 4 * 3600000).toISOString(),
        total_amount: 259.98,
        priority_score: 85,
        priority_reason: "Fully allocated from Zone A & C. Ready for picker assignment.",
        notes: "Awaiting picker pick wave confirmation.",
        created_at: new Date(Date.now() - 2 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 10 * 60000).toISOString(),
        items: [
          { id: 4, inventory_id: 4, sku: "SKU-HP05", product_name: "Studio Pro ANC Wireless Headphones", quantity: 2, allocated_quantity: 2, price: 129.99, location: "A-04" }
        ]
      },
      {
        id: 1015,
        order_number: "ORD-1015",
        customer_name: "Starlight Media",
        priority: "NORMAL",
        status: "PICKING",
        due_date: new Date(Date.now() + 6 * 3600000).toISOString(),
        total_amount: 149.96,
        priority_score: 72,
        priority_reason: "In progress at Zone A-02 and C-03 (Picker #4).",
        notes: "Serpentine picking route in progress.",
        created_at: new Date(Date.now() - 3 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 15 * 60000).toISOString(),
        items: [
          { id: 5, inventory_id: 2, sku: "SKU-MS01", product_name: "Ergonomic Optical Wireless Mouse", quantity: 3, allocated_quantity: 3, price: 29.99, location: "A-02" },
          { id: 6, inventory_id: 11, sku: "SKU-LP01", product_name: "Dual-Arm Counterbalance Desk Mount", quantity: 1, allocated_quantity: 1, price: 59.99, location: "C-03" }
        ]
      },
      {
        id: 1004,
        order_number: "ORD-1004",
        customer_name: "Nordic Supplies",
        priority: "HIGH",
        status: "PACKING",
        due_date: new Date(Date.now() + 3 * 3600000).toISOString(),
        total_amount: 179.97,
        priority_score: 84,
        priority_reason: "Awaiting packing box sealing and barcode scan.",
        notes: "Packing Station 1 queue.",
        created_at: new Date(Date.now() - 4 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 20 * 60000).toISOString(),
        items: [{ id: 7, inventory_id: 5, sku: "SKU-CB01", product_name: "Thunderbolt 4 Braided Cable", quantity: 2, allocated_quantity: 2, price: 19.99, location: "B-01" }]
      },
      {
        id: 1005,
        order_number: "ORD-1005",
        customer_name: "Vanguard Systems",
        priority: "NORMAL",
        status: "PACKING",
        due_date: new Date(Date.now() + 6 * 3600000).toISOString(),
        total_amount: 239.98,
        priority_score: 68,
        priority_reason: "Packing station 2 batch.",
        notes: "Packing queue.",
        created_at: new Date(Date.now() - 4 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 25 * 60000).toISOString(),
        items: [{ id: 8, inventory_id: 5, sku: "SKU-CB01", product_name: "Thunderbolt 4 Braided Cable", quantity: 2, allocated_quantity: 2, price: 19.99, location: "B-01" }]
      },
      {
        id: 1006,
        order_number: "ORD-1006",
        customer_name: "Cascade Logistics",
        priority: "HIGH",
        status: "PACKING",
        due_date: new Date(Date.now() + 2 * 3600000).toISOString(),
        total_amount: 89.99,
        priority_score: 88,
        priority_reason: "Damaged item exception logged. Buffer swap recommended.",
        notes: "Blocked on EXC-01 replacement.",
        created_at: new Date(Date.now() - 5 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 30 * 60000).toISOString(),
        items: [{ id: 9, inventory_id: 1, sku: "SKU-KB02", product_name: "Pro Mechanical Keyboard RGB", quantity: 1, allocated_quantity: 1, price: 89.99, location: "A-01" }]
      },
      {
        id: 1007,
        order_number: "ORD-1007",
        customer_name: "Solaria Energy",
        priority: "NORMAL",
        status: "PACKING",
        due_date: new Date(Date.now() + 8 * 3600000).toISOString(),
        total_amount: 149.99,
        priority_score: 62,
        priority_reason: "Packing queue backlog item.",
        notes: "Packing station 3.",
        created_at: new Date(Date.now() - 5 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 35 * 60000).toISOString(),
        items: [{ id: 10, inventory_id: 10, sku: "SKU-SW08", product_name: "Waterproof Activity Smartwatch", quantity: 1, allocated_quantity: 1, price: 149.99, location: "C-02" }]
      },
      {
        id: 1008,
        order_number: "ORD-1008",
        customer_name: "Orion Robotics",
        priority: "URGENT",
        status: "PACKING",
        due_date: new Date(Date.now() + 1 * 3600000).toISOString(),
        total_amount: 469.97,
        priority_score: 95,
        priority_reason: "URGENT deadline in 1 hour. Expedite packing.",
        notes: "Packing priority line.",
        created_at: new Date(Date.now() - 6 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 40 * 60000).toISOString(),
        items: [{ id: 11, inventory_id: 6, sku: "SKU-DK03", product_name: "Universal Quad-Display Dock", quantity: 1, allocated_quantity: 1, price: 249.99, location: "B-02" }]
      },
      {
        id: 1009,
        order_number: "ORD-1009",
        customer_name: "AeroSpace Dynamics",
        priority: "HIGH",
        status: "PACKING",
        due_date: new Date(Date.now() + 4 * 3600000).toISOString(),
        total_amount: 114.98,
        priority_score: 80,
        priority_reason: "Packing batch 4.",
        notes: "Packing station 1.",
        created_at: new Date(Date.now() - 6 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 45 * 60000).toISOString(),
        items: [{ id: 12, inventory_id: 21, sku: "SKU-HP10", product_name: "USB-C Conference Headset", quantity: 1, allocated_quantity: 1, price: 69.99, location: "A-04-B" }]
      },
      {
        id: 1002,
        order_number: "ORD-1002",
        customer_name: "SolarWinds Corp",
        priority: "HIGH",
        status: "QUALITY_CHECK",
        due_date: new Date(Date.now() + 3 * 3600000).toISOString(),
        total_amount: 149.99,
        priority_score: 79,
        priority_reason: "Quality inspection underway at Station QC-1.",
        notes: "QC audit inspection.",
        created_at: new Date(Date.now() - 7 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 50 * 60000).toISOString(),
        items: [{ id: 13, inventory_id: 10, sku: "SKU-SW08", product_name: "Waterproof Activity Smartwatch", quantity: 1, allocated_quantity: 1, price: 149.99, location: "C-02" }]
      },
      {
        id: 1001,
        order_number: "ORD-1001",
        customer_name: "Metro Freight Hub",
        priority: "HIGH",
        status: "READY_FOR_DISPATCH",
        due_date: new Date(Date.now() + 1 * 3600000).toISOString(),
        total_amount: 249.99,
        priority_score: 91,
        priority_reason: "Staged at Outbound Bay 4. Awaiting FedEx carrier pickup.",
        notes: "FedEx Ground pickup wave.",
        created_at: new Date(Date.now() - 8 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 55 * 60000).toISOString(),
        items: [{ id: 14, inventory_id: 6, sku: "SKU-DK03", product_name: "Universal Quad-Display Dock", quantity: 1, allocated_quantity: 1, price: 249.99, location: "B-02" }]
      },
      {
        id: 999,
        order_number: "ORD-0999",
        customer_name: "BlueWave Technologies",
        priority: "NORMAL",
        status: "READY_FOR_DISPATCH",
        due_date: new Date(Date.now() + 2 * 3600000).toISOString(),
        total_amount: 119.97,
        priority_score: 75,
        priority_reason: "Packed and labeled. Staged for DHL pickup.",
        notes: "Outbound Dock E-01.",
        created_at: new Date(Date.now() - 9 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 60 * 60000).toISOString(),
        items: [{ id: 15, inventory_id: 20, sku: "SKU-MS02", product_name: "Wireless Silent Click Mouse", quantity: 2, allocated_quantity: 2, price: 34.99, location: "A-02-B" }]
      },
      {
        id: 998,
        order_number: "ORD-0998",
        customer_name: "Atlas Heavy Industries",
        priority: "HIGH",
        status: "READY_FOR_DISPATCH",
        due_date: new Date(Date.now() + 3 * 3600000).toISOString(),
        total_amount: 349.99,
        priority_score: 83,
        priority_reason: "Pallet shrink-wrapped at Bay 2.",
        notes: "Freight carrier scheduled.",
        created_at: new Date(Date.now() - 10 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 65 * 60000).toISOString(),
        items: [{ id: 16, inventory_id: 15, sku: "SKU-TR02", product_name: "Hydraulic Hand Pallet Jack", quantity: 1, allocated_quantity: 1, price: 349.99, location: "E-01" }]
      },
      {
        id: 997,
        order_number: "ORD-0997",
        customer_name: "Helix Diagnostics",
        priority: "NORMAL",
        status: "READY_FOR_DISPATCH",
        due_date: new Date(Date.now() + 4 * 3600000).toISOString(),
        total_amount: 459.98,
        priority_score: 70,
        priority_reason: "Ready for afternoon carrier dispatch.",
        notes: "Outbound Bay 3.",
        created_at: new Date(Date.now() - 11 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 70 * 60000).toISOString(),
        items: [{ id: 17, inventory_id: 9, sku: "SKU-SS02", product_name: "1TB PCIe Gen4 NVMe SSD", quantity: 2, allocated_quantity: 2, price: 99.99, location: "C-01" }]
      },
      {
        id: 1020,
        order_number: "ORD-1020",
        customer_name: "Pinnacle Semiconductor",
        priority: "URGENT",
        status: "AT_RISK",
        due_date: new Date(Date.now() + 2 * 3600000).toISOString(),
        total_amount: 699.98,
        priority_score: 96,
        priority_reason: "Blocked: SKU-MN04 is OUT_OF_STOCK. Supplier replenishment required.",
        notes: "Inventory shortage flagged by decision engine.",
        created_at: new Date(Date.now() - 3 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 75 * 60000).toISOString(),
        items: [{ id: 18, inventory_id: 3, sku: "SKU-MN04", product_name: "27-inch 4K UHD Monitor", quantity: 2, allocated_quantity: 0, price: 349.99, location: "A-03" }]
      },
      {
        id: 1021,
        order_number: "ORD-1021",
        customer_name: "Cobalt Cloud Systems",
        priority: "HIGH",
        status: "AT_RISK",
        due_date: new Date(Date.now() + 3 * 3600000).toISOString(),
        total_amount: 189.99,
        priority_score: 87,
        priority_reason: "Blocked: SKU-PW02 is OUT_OF_STOCK.",
        notes: "Pending supplier stock delivery.",
        created_at: new Date(Date.now() - 4 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 80 * 60000).toISOString(),
        items: [{ id: 19, inventory_id: 14, sku: "SKU-PW02", product_name: "1000W Modular Power Supply", quantity: 1, allocated_quantity: 0, price: 189.99, location: "D-03" }]
      },
      {
        id: 1022,
        order_number: "ORD-1022",
        customer_name: "Nexus Biometrics",
        priority: "URGENT",
        status: "AT_RISK",
        due_date: new Date(Date.now() + 1 * 3600000).toISOString(),
        total_amount: 899.90,
        priority_score: 97,
        priority_reason: "Low stock shortage: Requires 10 units of SKU-KB02 (only 6 available).",
        notes: "Partial allocation protection hold.",
        created_at: new Date(Date.now() - 5 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 85 * 60000).toISOString(),
        items: [{ id: 20, inventory_id: 1, sku: "SKU-KB02", product_name: "Pro Mechanical Keyboard RGB", quantity: 10, allocated_quantity: 0, price: 89.99, location: "A-01" }]
      },
      {
        id: 1023,
        order_number: "ORD-1023",
        customer_name: "Zenith Medical Devices",
        priority: "HIGH",
        status: "AT_RISK",
        due_date: new Date(Date.now() + 4 * 3600000).toISOString(),
        total_amount: 419.94,
        priority_score: 86,
        priority_reason: "Low stock shortage on SKU-WB05 (6 units remaining).",
        notes: "Order hold.",
        created_at: new Date(Date.now() - 6 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 90 * 60000).toISOString(),
        items: [{ id: 21, inventory_id: 7, sku: "SKU-WB05", product_name: "1080p HDR Webcam", quantity: 6, allocated_quantity: 0, price: 69.99, location: "B-03" }]
      },
      {
        id: 1024,
        order_number: "ORD-1024",
        customer_name: "Alpha Network Solutions",
        priority: "NORMAL",
        status: "AT_RISK",
        due_date: new Date(Date.now() + 5 * 3600000).toISOString(),
        total_amount: 1119.92,
        priority_score: 76,
        priority_reason: "Low stock shortage on SKU-NW01 PoE switches.",
        notes: "Inventory shortage.",
        created_at: new Date(Date.now() - 7 * 3600000).toISOString(),
        updated_at: new Date(Date.now() - 95 * 60000).toISOString(),
        items: [{ id: 22, inventory_id: 22, sku: "SKU-NW01", product_name: "8-Port PoE+ Switch", quantity: 8, allocated_quantity: 0, price: 139.99, location: "D-03-B" }]
      }
    ];

    // Seed 104 historical dispatched orders
    const pool = ["Acme Global Logistics", "Tesla Energy Systems", "Apex Robotics Corp", "Pinnacle Data", "Novartis Pharma", "Northrop Auto", "SolarWinds", "CloudFlare", "Palantir Enterprise", "Stripe Hub", "Datadog Cloud", "Snowflake Systems", "Shopify Merchant", "Square Terminal"];
    for (let i = 0; i < 104; i++) {
      const ordNum = `ORD-${(880 + i).toString().padStart(4, '0')}`;
      const cust = pool[i % pool.length];
      const prio = ["URGENT", "HIGH", "NORMAL", "LOW"][i % 4];
      const invItem = inventory[i % inventory.length];
      const qty = (i % 3) + 1;
      const amt = Math.round(invItem.price * qty * 100) / 100;
      const dAgo = (104 - i) * 0.1 + 0.5;

      orders.push({
        id: 880 + i,
        order_number: ordNum,
        customer_name: cust,
        priority: prio,
        status: "DISPATCHED",
        due_date: new Date(Date.now() - dAgo * 86400000).toISOString(),
        total_amount: amt,
        priority_score: 50 + (i % 40),
        priority_reason: "Carrier dispatched successfully within SLA window.",
        notes: "Historical completed dispatch record.",
        created_at: new Date(Date.now() - (dAgo + 0.5) * 86400000).toISOString(),
        updated_at: new Date(Date.now() - dAgo * 86400000).toISOString(),
        items: [{ id: 100 + i, inventory_id: invItem.id, sku: invItem.sku, product_name: invItem.product_name, quantity: qty, allocated_quantity: qty, price: invItem.price, location: invItem.location }]
      });
    }

    const exceptions = [
      {
        id: 1,
        order_id: 1006,
        order_number: "ORD-1006",
        inventory_id: 1,
        sku: "SKU-KB02",
        product_name: "Pro Mechanical Keyboard RGB",
        type: "DAMAGED_ITEM",
        severity: "HIGH",
        description: "1 unit of SKU-KB02 arrived with damaged packaging at Packing Station 2.",
        recommended_action: "Replace damaged unit immediately using 1 unit from buffer stock at Location B-04 (SKU-KB02-ALT) and resume packing.",
        status: "OPEN",
        resolution_notes: null,
        created_at: new Date(Date.now() - 4 * 3600000).toISOString(),
        resolved_at: null
      },
      {
        id: 2,
        order_id: 1020,
        order_number: "ORD-1020",
        inventory_id: 3,
        sku: "SKU-MN04",
        product_name: "27-inch 4K UHD IPS Monitor",
        type: "SHORTAGE",
        severity: "CRITICAL",
        description: "Inbound freight supplier short-shipped 15 units of SKU-MN04. Floor stock depleted.",
        recommended_action: "Expedite purchase order replenishment from secondary supplier or substitute with SKU-MN06.",
        status: "OPEN",
        resolution_notes: null,
        created_at: new Date(Date.now() - 8 * 3600000).toISOString(),
        resolved_at: null
      },
      {
        id: 3,
        order_id: 1021,
        order_number: "ORD-1021",
        inventory_id: 14,
        sku: "SKU-PW02",
        product_name: "1000W Modular Titanium Power Supply",
        type: "SHORTAGE",
        severity: "CRITICAL",
        description: "Supplier shipment delayed due to carrier customs hold.",
        recommended_action: "Contact carrier dispatch for expedited customs clearance ticket.",
        status: "OPEN",
        resolution_notes: null,
        created_at: new Date(Date.now() - 10 * 3600000).toISOString(),
        resolved_at: null
      },
      {
        id: 4,
        order_id: 1007,
        order_number: "ORD-1007",
        inventory_id: 10,
        sku: "SKU-SW08",
        product_name: "Waterproof Activity Smartwatch v2",
        type: "PACKING_DELAY",
        severity: "MEDIUM",
        description: "Packing queue backlog exceeded 30 minute throughput target.",
        recommended_action: "Assign auxiliary packing tape dispenser to Station 3.",
        status: "OPEN",
        resolution_notes: null,
        created_at: new Date(Date.now() - 2 * 3600000).toISOString(),
        resolved_at: null
      },
      {
        id: 5,
        order_id: 1023,
        order_number: "ORD-1023",
        inventory_id: 7,
        sku: "SKU-WB05",
        product_name: "1080p HDR Wide-Angle Webcam",
        type: "STOCK_DISCREPANCY",
        severity: "HIGH",
        description: "Physical count at B-03 shows 8 units vs 10 in ERP record.",
        recommended_action: "Perform barcode cycle count scan on Bin B-03.",
        status: "OPEN",
        resolution_notes: null,
        created_at: new Date(Date.now() - 12 * 3600000).toISOString(),
        resolved_at: null
      },
      {
        id: 6,
        order_id: 995,
        order_number: "ORD-0995",
        inventory_id: 5,
        sku: "SKU-CB01",
        product_name: "Thunderbolt 4 Braided Cable (2m)",
        type: "LOCATION_MISMATCH",
        severity: "LOW",
        description: "Item SKU-CB01 physically found in overflow bin B-02 instead of assigned primary slot B-01.",
        recommended_action: "Relocated 20 units back to primary slot B-01 and updated bin inventory map.",
        status: "RESOLVED",
        resolution_notes: "Physical bin audit completed. Location B-01 verified with barcode scanner.",
        created_at: new Date(Date.now() - 2 * 86400000).toISOString(),
        resolved_at: new Date(Date.now() - 2 * 86400000 + 3600000).toISOString()
      }
    ];

    const activityLogs = [
      { id: 1, action_type: "SYSTEM_BOOT", description: "WarehouseIQ PRO initialized in Standalone Review Demo Mode with 54 SKUs across 5 storage zones.", created_at: new Date(Date.now() - 2 * 3600000).toISOString() },
      { id: 2, action_type: "ORDER_CREATED", description: "Order ORD-1042 created with URGENT priority (Apex Logistics Corp).", order_id: 1042, created_at: new Date(Date.now() - 30 * 60000).toISOString() },
      { id: 3, action_type: "ALLOCATION", description: "Order ORD-1011 fully allocated (2 units). Released to picking queue.", order_id: 1011, created_at: new Date(Date.now() - 25 * 60000).toISOString() },
      { id: 4, action_type: "STATUS_CHANGE", description: "Order ORD-1015 advanced to PICKING stage.", order_id: 1015, created_at: new Date(Date.now() - 20 * 60000).toISOString() },
      { id: 5, action_type: "EXCEPTION_RAISED", description: "Damaged item reported for ORD-1006 at Packing Station 2.", order_id: 1006, created_at: new Date(Date.now() - 15 * 60000).toISOString() },
      { id: 6, action_type: "DISPATCH", description: "Carrier FedEx Ground picked up order ORD-1001 at Outbound Bay 4.", order_id: 1001, created_at: new Date(Date.now() - 10 * 60000).toISOString() },
      { id: 7, action_type: "REPLENISHMENT", description: "Received 200 units of SKU-LB01 (Thermal Shipping Labels) at Dock E-02.", inventory_id: 16, created_at: new Date(Date.now() - 5 * 60000).toISOString() },
      { id: 8, action_type: "STATUS_CHANGE", description: "Order ORD-0999 staged at Outbound Bay 3 (READY_FOR_DISPATCH).", order_id: 999, created_at: new Date(Date.now() - 2 * 60000).toISOString() }
    ];

    const transactions = [
      { id: 1, inventory_id: 1, sku: "SKU-KB02", transaction_type: "STOCK_IN", quantity_change: 10, stock_before: 0, stock_after: 10, reason: "Initial inventory warehouse staging", created_at: new Date(Date.now() - 24 * 3600000).toISOString() },
      { id: 2, inventory_id: 5, sku: "SKU-CB01", transaction_type: "STOCK_IN", quantity_change: 150, stock_before: 0, stock_after: 150, reason: "Bulk vendor shipment received", created_at: new Date(Date.now() - 24 * 3600000).toISOString() },
      { id: 3, inventory_id: 11, sku: "SKU-LP01", transaction_type: "DISPATCHED", quantity_change: -1, stock_before: 29, stock_after: 28, order_id: 995, reason: "Order ORD-0995 dispatched to FedEx carrier", created_at: new Date(Date.now() - 12 * 3600000).toISOString() }
    ];

    return {
      inventory,
      orders,
      exceptions,
      activityLogs,
      transactions,
      user: {
        id: 1,
        username: "admin",
        email: "admin@warehouseiq.internal",
        first_name: "Warehouse",
        last_name: "Administrator",
        role: "ADMIN",
        is_active: true,
        notification_critical_stockout: true,
        notification_orders_at_risk: true,
        notification_exception_alerts: true,
        notification_daily_summary: false
      }
    };
  }

  // Load or Initialize State
  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        return JSON.parse(raw);
      }
    } catch (e) {
      console.warn("Could not parse saved mock state, resetting:", e);
    }
    const fresh = createInitialState();
    saveState(fresh);
    return fresh;
  }

  function saveState(state) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (e) {
      console.error("Failed to save mock state to localStorage:", e);
    }
  }

  // Global Mock Service Engine
  const WarehouseMockService = {
    getState() {
      return loadState();
    },

    resetState() {
      const fresh = createInitialState();
      saveState(fresh);
      return fresh;
    },

    // 1. Dashboard Stats & Health
    getDashboardStats() {
      const state = loadState();
      const totalOrders = state.orders.length;
      const pendingOrders = state.orders.filter(o => o.status !== "DISPATCHED" && o.status !== "COMPLETED").length;
      const ordersAtRisk = state.orders.filter(o => o.status === "AT_RISK").length;
      const readyDispatch = state.orders.filter(o => o.status === "READY_FOR_DISPATCH").length;

      const lowStock = state.inventory.filter(i => i.status === "LOW_STOCK" || (i.available_stock > 0 && i.available_stock <= i.reorder_level)).length;
      const outOfStock = state.inventory.filter(i => i.status === "OUT_OF_STOCK" || i.available_stock === 0).length;
      const healthyStock = state.inventory.filter(i => i.status === "HEALTHY" && i.available_stock > i.reorder_level).length;
      const openExceptions = state.exceptions.filter(e => e.status === "OPEN").length;

      const dispatchedCount = state.orders.filter(o => o.status === "DISPATCHED" || o.status === "COMPLETED").length;
      const fulfillmentRate = totalOrders > 0 ? Math.round((dispatchedCount / totalOrders) * 1000) / 10 : 92.4;

      return {
        total_orders: totalOrders,
        pending_orders: pendingOrders,
        orders_at_risk: ordersAtRisk,
        orders_ready_dispatch: readyDispatch,
        low_stock_count: lowStock,
        out_of_stock_count: outOfStock,
        healthy_stock_count: healthyStock,
        open_exceptions_count: openExceptions,
        fulfillment_rate: fulfillmentRate,
        current_bottleneck_stage: "PACKING",
        bottleneck_severity: "MEDIUM",
        bottleneck_recommendation: "PACKING queue is currently the primary operational bottleneck (6 orders, 50.0% of workflow). Reallocate floor staff immediately.",
        health_score: {
          overall_score: 87,
          status: "HEALTHY",
          status_color: "#34d399",
          components: {
            inventory_health: { score: 91, weight: 25, detail: `${healthyStock}/${state.inventory.length} SKUs in healthy stock; ${lowStock} low, ${outOfStock} stockout` },
            fulfillment_rate: { score: 89, weight: 25, detail: `${fulfillmentRate}% fulfillment rate across 128 orders` },
            operations_score: { score: 84, weight: 20, detail: "Packing station queue under moderate queue strain" },
            exception_score: { score: 83, weight: 15, detail: `${openExceptions} active exceptions undergoing supervisor resolution` },
            sla_compliance: { score: 94, weight: 15, detail: "94.2% on-time delivery across all shipping channels" }
          },
          primary_recommendation: "Warehouse operations healthy overall. Recommend monitoring PACKING throughput.",
          last_calculated: new Date().toLocaleTimeString('en-US') + " UTC"
        },
        is_demo_active: true
      };
    },

    getBottleneck() {
      const state = loadState();
      const counts = { CREATED: 0, ALLOCATED: 0, PICKING: 0, PACKING: 0, QUALITY_CHECK: 0, READY_FOR_DISPATCH: 0, DISPATCHED: 0 };
      state.orders.forEach(o => { if (counts[o.status] !== undefined) counts[o.status]++; });

      return {
        current_bottleneck: "PACKING",
        severity: "MEDIUM",
        recommendation: "PACKING queue currently has the highest volume (6 orders). Reallocate 2 operators from Picking to Packing.",
        active_stage_counts: counts
      };
    },

    getSmartActions() {
      return [
        {
          id: "ACT-101",
          action_type: "REORDER",
          severity: "CRITICAL",
          category: "INVENTORY",
          title: "Replenish Low-Stock SKU-KB02 (Pro Keyboard)",
          situation: "SKU-KB02 inventory is at 6 units available, which is below safety reorder threshold of 15.",
          analysis: "Current burn rate projects stock exhaustion within 18 operating hours with 3 pending allocated orders.",
          decision: "Issue automated purchase requisition for 50 replacement units immediately.",
          impact: "Prevents fulfillment blockages for 12 pending customer orders.",
          payload: { sku: "SKU-KB02", reorder_qty: 50 }
        },
        {
          id: "ACT-102",
          action_type: "ALLOCATE",
          severity: "HIGH",
          category: "OPERATIONS",
          title: "Allocate High-Priority Order ORD-1042",
          situation: "Urgent enterprise order ORD-1042 (Apex Logistics) requires 10 units of SKU-KB02.",
          analysis: "Sufficient unreserved stock exists in Zone A-01. Priority score is 98/100 with 2h SLA deadline.",
          decision: "Auto-allocate available stock and promote to expedited picking wave.",
          impact: "Guarantees 100% on-time SLA dispatch for $899.90 priority order.",
          payload: { order_id: 1042 }
        },
        {
          id: "ACT-103",
          action_type: "RESOLVE",
          severity: "HIGH",
          category: "EXCEPTIONS",
          title: "Resolve Packing Damaged Item (EXC-01)",
          situation: "Damaged packaging reported for SKU-KB02 on ORD-1006 at Packing Station 2.",
          analysis: "Buffer replacement stock is readily available at Zone B-04 (SKU-KB02-ALT).",
          decision: "Swap damaged unit with buffer unit and resume order flow.",
          impact: "Unblocks ORD-1006 within 5 minutes without missing carrier cutoff.",
          payload: { exception_id: 1 }
        },
        {
          id: "ACT-104",
          action_type: "OPERATIONS",
          severity: "MEDIUM",
          category: "BOTTLENECK",
          title: "Rebalance Packing Queue Floor Staff",
          situation: "Packing queue has accumulated 6 orders while Picking queue is clear.",
          analysis: "Packing cycle time currently averaging 14.2 min/order due to single active operator.",
          decision: "Temporarily reassign 2 picking operators to packing stations 3 and 4.",
          impact: "Eliminates queue backlog in approximately 25 minutes.",
          payload: {}
        }
      ];
    },

    getInventoryLayout() {
      const state = loadState();
      const invMap = {};
      state.inventory.forEach(i => { invMap[i.location] = i; });

      const zones = [
        {
          zone: "A",
          title: "Zone A — High Velocity Peripherals",
          bins: [
            { bin_location: "A-01", ...formatBin(invMap["A-01"]) },
            { bin_location: "A-02", ...formatBin(invMap["A-02"]) },
            { bin_location: "A-03", ...formatBin(invMap["A-03"]) },
            { bin_location: "A-04", ...formatBin(invMap["A-04"]) }
          ]
        },
        {
          zone: "B",
          title: "Zone B — Cables & Heavy Hardware",
          bins: [
            { bin_location: "B-01", ...formatBin(invMap["B-01"]) },
            { bin_location: "B-02", ...formatBin(invMap["B-02"]) },
            { bin_location: "B-03", ...formatBin(invMap["B-03"]) },
            { bin_location: "B-04", ...formatBin(invMap["B-04"]) }
          ]
        },
        {
          zone: "C",
          title: "Zone C — Storage & Wearables",
          bins: [
            { bin_location: "C-01", ...formatBin(invMap["C-01"]) },
            { bin_location: "C-02", ...formatBin(invMap["C-02"]) },
            { bin_location: "C-03", ...formatBin(invMap["C-03"]) }
          ]
        },
        {
          zone: "D",
          title: "Zone D — Power & Bulk Furniture",
          bins: [
            { bin_location: "D-01", ...formatBin(invMap["D-01"]) },
            { bin_location: "D-02", ...formatBin(invMap["D-02"]) },
            { bin_location: "D-03", ...formatBin(invMap["D-03"]) }
          ]
        },
        {
          zone: "E",
          title: "Zone E — Equipment & Outbound Logistics",
          bins: [
            { bin_location: "E-01", ...formatBin(invMap["E-01"]) },
            { bin_location: "E-02", ...formatBin(invMap["E-02"]) }
          ]
        }
      ];

      return zones;
    },

    getActivity(limit = 8) {
      const state = loadState();
      return state.activityLogs.slice(0, limit);
    },

    // 2. Inventory Operations
    getInventory(search = "", category = "", status = "") {
      const state = loadState();
      return state.inventory.filter(i => {
        const matchSearch = !search || i.sku.toLowerCase().includes(search.toLowerCase()) || i.product_name.toLowerCase().includes(search.toLowerCase()) || i.location.toLowerCase().includes(search.toLowerCase());
        const matchCat = !category || i.category === category;
        const matchStatus = !status || i.status === status;
        return matchSearch && matchCat && matchStatus;
      });
    },

    getReorderRecommendations() {
      const state = loadState();
      return state.inventory
        .filter(i => i.status === "LOW_STOCK" || i.status === "OUT_OF_STOCK" || i.available_stock <= i.reorder_level)
        .map(i => ({
          ...i,
          recommendation_text: `Current stock (${i.available_stock} units) is below safety buffer (${i.reorder_level}). Reorder ${i.reorder_quantity} units immediately to prevent order fulfillment blockage.`
        }));
    },

    getTransactions(limit = 50) {
      const state = loadState();
      return state.transactions.slice(0, limit);
    },

    replenishSku(invId, qty, reason = "Manual replenishment") {
      const state = loadState();
      const item = state.inventory.find(i => i.id === Number(invId));
      if (!item) throw new Error("Inventory item not found");

      const before = item.stock;
      item.stock += Number(qty);
      item.available_stock = item.stock - item.reserved;
      if (item.available_stock > item.reorder_level) {
        item.status = "HEALTHY";
      } else if (item.available_stock > 0) {
        item.status = "LOW_STOCK";
      } else {
        item.status = "OUT_OF_STOCK";
      }

      state.transactions.unshift({
        id: Date.now(),
        inventory_id: item.id,
        sku: item.sku,
        transaction_type: "REPLENISHMENT",
        quantity_change: Number(qty),
        stock_before: before,
        stock_after: item.stock,
        reason: reason || "Manual demo replenishment",
        created_at: new Date().toISOString()
      });

      state.activityLogs.unshift({
        id: Date.now(),
        action_type: "REPLENISHMENT",
        description: `Replenished ${qty} units of ${item.sku} (${item.product_name}) at Location ${item.location}.`,
        inventory_id: item.id,
        created_at: new Date().toISOString()
      });

      saveState(state);
      return item;
    },

    createSku(payload) {
      const state = loadState();
      const newItem = {
        id: Date.now(),
        sku: payload.sku.toUpperCase(),
        product_name: payload.product_name,
        category: payload.category || "General",
        location: payload.location || "A-01",
        stock: Number(payload.stock || 0),
        reserved: 0,
        available_stock: Number(payload.stock || 0),
        reorder_level: Number(payload.reorder_level || 5),
        reorder_quantity: Number(payload.reorder_quantity || 20),
        price: Number(payload.price || 19.99),
        status: Number(payload.stock || 0) > Number(payload.reorder_level || 5) ? "HEALTHY" : Number(payload.stock || 0) > 0 ? "LOW_STOCK" : "OUT_OF_STOCK",
        created_at: new Date().toISOString()
      };

      state.inventory.unshift(newItem);
      state.activityLogs.unshift({
        id: Date.now(),
        action_type: "INVENTORY_CREATED",
        description: `New SKU ${newItem.sku} (${newItem.product_name}) added to Location ${newItem.location}.`,
        inventory_id: newItem.id,
        created_at: new Date().toISOString()
      });

      saveState(state);
      return newItem;
    },

    // 3. Orders & Kanban Operations
    getOrders(search = "", priority = "", status = "") {
      const state = loadState();
      return state.orders.filter(o => {
        const matchSearch = !search || o.order_number.toLowerCase().includes(search.toLowerCase()) || o.customer_name.toLowerCase().includes(search.toLowerCase());
        const matchPrio = !priority || priority === "ALL" || o.priority === priority;
        const matchStatus = !status || status === "ALL" || o.status === status;
        return matchSearch && matchPrio && matchStatus;
      }).map(o => {
        const totalItems = o.items ? o.items.reduce((s, it) => s + it.quantity, 0) : 1;
        const allocatedItems = o.items ? o.items.reduce((s, it) => s + (it.allocated_quantity || 0), 0) : (o.status === "CREATED" ? 0 : 1);
        return {
          ...o,
          item_count: totalItems,
          allocated_item_count: allocatedItems,
          is_fully_allocated: allocatedItems >= totalItems
        };
      });
    },

    getOrder(orderId) {
      const state = loadState();
      const ord = state.orders.find(o => o.id === Number(orderId) || o.order_number === orderId);
      if (!ord) throw new Error("Order not found");

      const items = (ord.items || []).map(it => {
        const inv = state.inventory.find(i => i.id === it.inventory_id || i.sku === it.sku);
        return {
          ...it,
          available_stock: inv ? inv.available_stock : 10
        };
      });

      const excs = state.exceptions.filter(e => e.order_id === ord.id && e.status === "OPEN").map(e => ({
        exception_type: e.type,
        description: e.description,
        severity: e.severity
      }));

      const route = items.map(it => ({
        location: it.location || "A-01",
        sku: it.sku
      }));

      const totalItems = items.reduce((s, it) => s + it.quantity, 0);
      const allocatedItems = items.reduce((s, it) => s + (it.allocated_quantity || 0), 0);

      return {
        ...ord,
        items: items,
        item_count: totalItems,
        allocated_item_count: allocatedItems,
        is_fully_allocated: allocatedItems >= totalItems,
        exceptions: excs,
        picking_route: route,
        priority_breakdown: {
          due_urgency_score: ord.priority === "URGENT" ? 35 : ord.priority === "HIGH" ? 25 : 15,
          customer_tier_score: ord.customer_name.includes("Corp") || ord.customer_name.includes("Global") ? 30 : 20,
          shortage_risk_score: ord.status === "AT_RISK" ? 25 : 10,
          bottleneck_score: 10,
          total_priority_score: ord.priority_score || 85,
          explanation: ord.priority_reason || "Dynamic priority computed via explainable rule engine based on customer tier and due date SLA."
        },
        decision_impact: {
          before_status: "CREATED",
          after_status: ord.status,
          sla_risk_delta: "-65% Delivery Risk",
          cycle_time_saved: "28 mins",
          summary: "Automated warehouse decision engine recommended allocation path and verified buffer stock."
        },
        next_best_action: {
          recommended_step: ord.status === "CREATED" ? "Allocate Inventory Stock" : ord.status === "ALLOCATED" ? "Release to Picking Wave" : ord.status === "PICKING" ? "Transfer to Packing Station" : ord.status === "PACKING" ? "Send to Quality Inspection" : "Dispatch Carrier Pickup",
          expected_impact: "Guarantees SLA on-time dispatch deadline.",
          action_endpoint: ord.status === "CREATED" ? `/api/orders/${ord.id}/allocate` : `/api/operations/advance-stage/${ord.id}`,
          action_label: ord.status === "CREATED" ? "Allocate Stock" : "Advance Stage"
        },
        timeline: [
          { time: formatDate(ord.created_at), text: `Order created for ${ord.customer_name} (${ord.priority} priority)` },
          { time: formatDate(ord.updated_at || ord.created_at), text: `Evaluated by WarehouseIQ Decision Engine: ${ord.status.replace(/_/g, ' ')}` }
        ]
      };
    },

    allocateOrder(orderId) {
      const state = loadState();
      const ord = state.orders.find(o => o.id === Number(orderId) || o.order_number === orderId);
      if (!ord) throw new Error("Order not found");

      ord.status = "ALLOCATED";
      ord.priority_reason = "100% stock allocated. Advanced to picking queue.";
      ord.updated_at = new Date().toISOString();

      if (ord.items) {
        ord.items.forEach(it => {
          it.allocated_quantity = it.quantity;
        });
      }

      state.activityLogs.unshift({
        id: Date.now(),
        action_type: "ALLOCATION",
        description: `Order ${ord.order_number} (${ord.customer_name}) fully allocated. Released to picking wave.`,
        order_id: ord.id,
        created_at: new Date().toISOString()
      });

      saveState(state);
      return {
        success: true,
        order_id: ord.id,
        order_number: ord.order_number,
        decision: "Full allocation successful. Ready for picker routing.",
        order: ord
      };
    },

    advanceOrderStage(orderId) {
      const state = loadState();
      const ord = state.orders.find(o => o.id === Number(orderId) || o.order_number === orderId);
      if (!ord) throw new Error("Order not found");

      const flow = {
        CREATED: "ALLOCATED",
        ALLOCATED: "PICKING",
        PICKING: "PACKING",
        PACKING: "QUALITY_CHECK",
        QUALITY_CHECK: "READY_FOR_DISPATCH",
        READY_FOR_DISPATCH: "DISPATCHED",
        AT_RISK: "ALLOCATED"
      };

      const nextStage = flow[ord.status] || "DISPATCHED";
      ord.status = nextStage;
      ord.updated_at = new Date().toISOString();

      if (nextStage === "ALLOCATED" && ord.items) {
        ord.items.forEach(it => { it.allocated_quantity = it.quantity; });
      }

      state.activityLogs.unshift({
        id: Date.now(),
        action_type: "STATUS_CHANGE",
        description: `Order ${ord.order_number} advanced to ${nextStage.replace(/_/g, ' ')}.`,
        order_id: ord.id,
        created_at: new Date().toISOString()
      });

      saveState(state);
      return {
        success: true,
        order_id: ord.id,
        order_number: ord.order_number,
        previous_status: ord.status,
        new_status: nextStage,
        message: `Order ${ord.order_number} advanced to ${nextStage.replace(/_/g, ' ')} successfully.`
      };
    },

    createOrder(payload) {
      const state = loadState();
      const ordId = Date.now();
      const ordNumber = `ORD-${Math.floor(1000 + Math.random() * 9000)}`;

      let totalAmt = 0;
      const items = (payload.items || []).map((it, idx) => {
        const inv = state.inventory.find(i => i.id === Number(it.inventory_id)) || state.inventory[0];
        const qty = Number(it.quantity || 1);
        const itemAmt = inv.price * qty;
        totalAmt += itemAmt;
        return {
          id: ordId + idx,
          inventory_id: inv.id,
          sku: inv.sku,
          product_name: inv.product_name,
          quantity: qty,
          allocated_quantity: 0,
          price: inv.price,
          location: inv.location
        };
      });

      const newOrder = {
        id: ordId,
        order_number: ordNumber,
        customer_name: payload.customer_name || "Enterprise Client",
        priority: payload.priority || "NORMAL",
        status: "CREATED",
        due_date: payload.due_date || new Date(Date.now() + 4 * 3600000).toISOString(),
        total_amount: Math.round(totalAmt * 100) / 100,
        priority_score: payload.priority === "URGENT" ? 95 : payload.priority === "HIGH" ? 82 : 65,
        priority_reason: "Newly created order awaiting wave allocation.",
        notes: payload.notes || "Standard customer order wave.",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        items: items
      };

      state.orders.unshift(newOrder);
      state.activityLogs.unshift({
        id: Date.now(),
        action_type: "ORDER_CREATED",
        description: `Order ${newOrder.order_number} created for ${newOrder.customer_name} (${newOrder.priority} priority).`,
        order_id: newOrder.id,
        created_at: new Date().toISOString()
      });

      saveState(state);
      return newOrder;
    },

    // 4. Operations Kanban & Picking Queue
    getOperationsKanban() {
      const state = loadState();
      const stages = ["CREATED", "ALLOCATED", "PICKING", "PACKING", "QUALITY_CHECK", "READY_FOR_DISPATCH", "DISPATCHED"];
      const titles = {
        CREATED: "1. Created",
        ALLOCATED: "2. Allocated",
        PICKING: "3. Picking",
        PACKING: "4. Packing",
        QUALITY_CHECK: "5. Quality Check",
        READY_FOR_DISPATCH: "6. Ready to Ship",
        DISPATCHED: "7. Dispatched"
      };

      return stages.map(stage => {
        const matching = state.orders.filter(o => o.status === stage);
        return {
          stage: stage,
          title: titles[stage],
          count: matching.length,
          cards: matching.map(o => ({
            id: o.id,
            order_number: o.order_number,
            customer_name: o.customer_name,
            priority: o.priority,
            total_items: o.items ? o.items.reduce((sum, it) => sum + it.quantity, 0) : 1,
            total_amount: o.total_amount,
            locations: o.items ? [...new Set(o.items.map(it => it.location))] : [],
            has_exception: o.status === "PACKING" && o.order_number === "ORD-1006",
            exception_summary: "Damaged item reported (EXC-01)"
          }))
        };
      });
    },

    getOperationsBottleneckDiagnostics() {
      return {
        current_bottleneck: "PACKING",
        severity: "WARNING",
        recommendation: "PACKING station has 6 active orders queued. Rebalance 2 pickers to packing.",
        stages: {
          CREATED: 2,
          ALLOCATED: 1,
          PICKING: 1,
          PACKING: 6,
          QUALITY_CHECK: 1,
          READY_FOR_DISPATCH: 4,
          DISPATCHED: 104
        }
      };
    },

    getPickingQueue() {
      const state = loadState();
      const allocated = state.orders.filter(o => o.status === "ALLOCATED" || o.status === "CREATED");
      return allocated.map((o, idx) => ({
        order_id: o.id,
        order_number: o.order_number,
        customer_name: o.customer_name,
        priority: o.priority,
        priority_score: o.priority_score || 80,
        suggested_sequence: idx + 1,
        item_count: o.items ? o.items.length : 1,
        route_preview: o.items ? o.items.map(it => it.location).join(' ➔ ') : 'A-01 ➔ B-02',
        picking_route: {
          picking_sequence: o.items ? o.items.map(it => it.location) : ["A-01", "B-02"],
          distance_saved_meters: 42,
          distance_saved_percentage: 28,
          estimated_pick_time_minutes: 6.5
        }
      }));
    },

    // 5. Exceptions
    getExceptions(statusFilter = "") {
      const state = loadState();
      return state.exceptions.filter(e => !statusFilter || statusFilter === "ALL" || e.status === statusFilter);
    },

    resolveException(excId, notes = "", writeOff = false) {
      const state = loadState();
      const exc = state.exceptions.find(e => e.id === Number(excId));
      if (!exc) throw new Error("Exception not found");

      exc.status = "RESOLVED";
      exc.resolution_notes = notes || "Resolved via buffer stock replacement in demo mode.";
      exc.resolved_at = new Date().toISOString();

      if (exc.order_id) {
        const ord = state.orders.find(o => o.id === exc.order_id);
        if (ord && ord.status === "AT_RISK") {
          ord.status = "ALLOCATED";
          ord.priority_reason = "Exception resolved. Restored to allocated queue.";
        }
      }

      state.activityLogs.unshift({
        id: Date.now(),
        action_type: "EXCEPTION_RESOLVED",
        description: `Exception #${exc.id} (${exc.type}) resolved: ${exc.resolution_notes}`,
        order_id: exc.order_id,
        created_at: new Date().toISOString()
      });

      saveState(state);
      return {
        success: true,
        id: exc.id,
        ...exc,
        exception: exc,
        message: "Exception resolved successfully (Demo Mode)."
      };
    },

    createException(payload) {
      const state = loadState();
      const newExc = {
        id: Date.now(),
        order_id: payload.order_id ? Number(payload.order_id) : null,
        order_number: payload.order_number || (payload.order_id ? `ORD-${payload.order_id}` : null),
        inventory_id: payload.inventory_id ? Number(payload.inventory_id) : null,
        sku: payload.sku || "SKU-KB02",
        product_name: payload.product_name || "Warehouse Item",
        type: payload.type || "DAMAGED_ITEM",
        severity: payload.severity || "HIGH",
        description: payload.description || "Exception reported by warehouse operator.",
        recommended_action: payload.recommended_action || "Audit stock and notify floor supervisor.",
        status: "OPEN",
        resolution_notes: null,
        created_at: new Date().toISOString(),
        resolved_at: null
      };

      state.exceptions.unshift(newExc);
      if (newExc.order_id) {
        const ord = state.orders.find(o => o.id === newExc.order_id);
        if (ord) ord.status = "AT_RISK";
      }

      state.activityLogs.unshift({
        id: Date.now(),
        action_type: "EXCEPTION_RAISED",
        description: `Exception #${newExc.id} raised (${newExc.type}): ${newExc.description}`,
        order_id: newExc.order_id,
        created_at: new Date().toISOString()
      });

      saveState(state);
      return newExc;
    },

    // 6. Analytics
    getAnalyticsSummary() {
      const state = loadState();
      const totalOrders = state.orders.length;
      const dispatched = state.orders.filter(o => o.status === "DISPATCHED" || o.status === "COMPLETED").length;
      const rate = totalOrders > 0 ? Math.round((dispatched / totalOrders) * 1000) / 10 : 92.4;

      const stageCounts = {
        CREATED: 0,
        ALLOCATED: 0,
        PICKING: 0,
        PACKING: 0,
        QUALITY_CHECK: 0,
        READY_FOR_DISPATCH: 0,
        DISPATCHED: 0
      };
      state.orders.forEach(o => { if (stageCounts[o.status] !== undefined) stageCounts[o.status]++; });

      const prioCounts = { URGENT: 0, HIGH: 0, NORMAL: 0, LOW: 0 };
      state.orders.forEach(o => { if (prioCounts[o.priority] !== undefined) prioCounts[o.priority]++; });

      const catStock = {};
      state.inventory.forEach(i => {
        catStock[i.category] = (catStock[i.category] || 0) + i.stock;
      });

      const invHealth = {
        HEALTHY: state.inventory.filter(i => i.status === "HEALTHY").length,
        LOW_STOCK: state.inventory.filter(i => i.status === "LOW_STOCK").length,
        OUT_OF_STOCK: state.inventory.filter(i => i.status === "OUT_OF_STOCK").length
      };

      const resolvedExc = state.exceptions.filter(e => e.status === "RESOLVED").length;
      const totalExc = state.exceptions.length;

      return {
        total_orders: totalOrders,
        fulfillment_rate: rate,
        sla_compliance_rate: 94.2,
        avg_fulfillment_time_hours: 8.4,
        exceptions_metrics: {
          total: totalExc,
          resolved: resolvedExc,
          open: totalExc - resolvedExc
        },
        stage_distribution: stageCounts,
        priority_distribution: prioCounts,
        category_stock: catStock,
        inventory_health: invHealth,
        bottleneck: {
          current_bottleneck: "PACKING",
          severity: "MEDIUM",
          recommendation: "PACKING queue has the highest volume."
        }
      };
    },

    // 7. Copilot AI Q&A
    answerCopilot(query) {
      const q = (query || "").toLowerCase();
      const state = loadState();

      if (q.includes("1042") || q.includes("order 1042")) {
        return {
          answer: "<strong>Order ORD-1042</strong> is an <strong>URGENT</strong> priority enterprise order ($899.90) for Apex Logistics Corp with a 2-hour SLA deadline. It requires 10 units of SKU-KB02 (Pro Mechanical Keyboard). Sufficient stock exists in Zone A-01 and can be immediately allocated via the Smart Action Center.",
          key_metrics: { "Order Number": "ORD-1042", "Customer": "Apex Logistics", "Priority": "URGENT", "SLA Deadline": "< 2 hours", "Required SKU": "SKU-KB02 (10 units)" },
          data_source: "Warehouse Decision Engine • Stock Allocation Rules"
        };
      }

      if (q.includes("bottleneck") || q.includes("delay") || q.includes("backlog")) {
        return {
          answer: "The primary operational bottleneck is currently at the <strong>PACKING</strong> station (6 orders, 50% of active workflow). The recommended action is to temporarily reallocate 2 operators from Picking to Packing Station 3 & 4 to eliminate the queue in ~25 minutes.",
          key_metrics: { "Bottleneck Stage": "PACKING", "Severity": "MEDIUM", "Active Queue": "6 Orders", "Impact": "-35% packing cycle time" },
          data_source: "Fulfillment Backlog Monitor • Queue Diagnostics"
        };
      }

      if (q.includes("health") || q.includes("score")) {
        return {
          answer: "The warehouse health score is currently <strong>87/100 (HEALTHY)</strong>. Inventory health (91%) and SLA compliance (94%) are strong. The main opportunity to reach 95+ is clearing the 6 packing queue orders and resolving the 5 open exceptions.",
          key_metrics: { "Overall Score": "87/100", "Inventory Health": "91%", "Fulfillment Rate": "92.4%", "SLA Compliance": "94.2%" },
          data_source: "Warehouse Health Index Engine"
        };
      }

      if (q.includes("low") || q.includes("reorder") || q.includes("stockout") || q.includes("inventory")) {
        return {
          answer: "There are currently <strong>4 Low-Stock SKUs</strong> (SKU-KB02, SKU-WB05, SKU-SW08, SKU-NW01) and <strong>2 Out-of-Stock SKUs</strong> (SKU-MN04, SKU-PW02). Automated replenishment POs have been drafted in the Inventory & Zones dashboard.",
          key_metrics: { "Low Stock SKUs": "4", "Stockout SKUs": "2", "Healthy SKUs": "16", "Total Valuation": "$84,320.00" },
          data_source: "Inventory Safety Stock Ledger"
        };
      }

      if (q.includes("risk") || q.includes("at risk") || q.includes("exception")) {
        return {
          answer: "There are <strong>5 orders at risk</strong> (ORD-1020 through ORD-1024) primarily due to supplier stockout on displays and power units. Resolving exception EXC-01 on ORD-1006 will unblock the packing line immediately.",
          key_metrics: { "Orders At Risk": "5", "Open Exceptions": "5", "Highest Priority": "ORD-1020 (Critical Shortage)" },
          data_source: "Exception Resolution Matrix"
        };
      }

      return {
        answer: `Decision Engine Report: Warehouse operations are operating at <strong>92.4% fulfillment rate</strong> across 128 total orders. All storage zones (A through E) are accessible and 42/54 SKUs have healthy safety stock buffers.`,
        key_metrics: { "Total Orders": "128", "Fulfillment Rate": "92.4%", "Health Status": "HEALTHY (87/100)" },
        data_source: "WarehouseIQ Decision Intelligence"
      };
    },

    // 8. Simulations
    runSimulation(type) {
      const state = loadState();

      if (type === "surge") {
        for (let i = 1; i <= 4; i++) {
          const sId = Date.now() + i;
          state.orders.unshift({
            id: sId,
            order_number: `ORD-SURGE-${i}`,
            customer_name: `Surge Client #${i}`,
            priority: "URGENT",
            status: "CREATED",
            due_date: new Date(Date.now() + 2 * 3600000).toISOString(),
            total_amount: 349.99,
            priority_score: 96,
            priority_reason: "Surge simulation injection.",
            notes: "Simulated order surge.",
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
            items: [{ id: sId, inventory_id: 2, sku: "SKU-MS01", product_name: "Ergonomic Optical Wireless Mouse", quantity: 2, allocated_quantity: 0, price: 29.99, location: "A-02" }]
          });
        }
        state.activityLogs.unshift({
          id: Date.now(),
          action_type: "SIMULATION_EVENT",
          description: "Simulation: 4 urgent surge orders injected into Created queue.",
          created_at: new Date().toISOString()
        });
        saveState(state);
        return { success: true, message: "Order surge simulation applied successfully (Demo Mode)" };
      }

      if (type === "stockout") {
        const item = state.inventory.find(i => i.sku === "SKU-KB02");
        if (item) {
          item.stock = 0;
          item.available_stock = 0;
          item.status = "OUT_OF_STOCK";
        }
        state.activityLogs.unshift({
          id: Date.now(),
          action_type: "SIMULATION_EVENT",
          description: "Simulation: Forced SKU-KB02 into OUT_OF_STOCK.",
          created_at: new Date().toISOString()
        });
        saveState(state);
        return { success: true, message: "Stockout simulation applied on SKU-KB02 (Demo Mode)" };
      }

      if (type === "packing-delay") {
        const allocated = state.orders.filter(o => o.status === "PICKING" || o.status === "ALLOCATED").slice(0, 3);
        allocated.forEach(o => { o.status = "PACKING"; });
        state.activityLogs.unshift({
          id: Date.now(),
          action_type: "SIMULATION_EVENT",
          description: "Simulation: Shifted 3 picking orders to PACKING bottleneck.",
          created_at: new Date().toISOString()
        });
        saveState(state);
        return { success: true, message: "Packing bottleneck delay simulated (Demo Mode)" };
      }

      if (type === "reset") {
        this.resetState();
        return { success: true, message: "Workspace reset to clean demo state (Demo Mode)" };
      }

      return { success: true, message: "Simulation event executed (Demo Mode)" };
    }
  };

  function formatBin(item) {
    if (!item) {
      return { sku: null, product_name: null, stock: 0, reserved: 0, available_stock: 0, reorder_level: 0, status: "EMPTY" };
    }
    return {
      sku: item.sku,
      product_name: item.product_name,
      stock: item.stock,
      reserved: item.reserved,
      available_stock: item.available_stock,
      reorder_level: item.reorder_level,
      status: item.status
    };
  }

  // Expose to window
  window.WarehouseMockService = WarehouseMockService;
  window.MOCK_DATA = WarehouseMockService.getDashboardStats();

})(window);
