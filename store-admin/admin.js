const mainContent = document.getElementById("portal-content");

// 1. Define the HTML templates for each view
const views = {
  metrics: `
    <h2>Portal Metrics</h2>
    <div id="metrics-container">
      <div class="kpi-grid">
        <div class="kpi-card">
          <h3>Total Revenue</h3>
          <p id="metric-revenue">Loading...</p>
        </div>
        <div class="kpi-card">
          <h3>Total Orders</h3>
          <p id="metric-orders">Loading...</p>
        </div>
      </div>

      <h3>Items Sold Breakdown</h3>
      <table class="metrics-table">
        <thead>
          <tr>
            <th>Item Name</th>
            <th>Units Sold</th>
          </tr>
        </thead>
        <tbody id="metric-items-body">
          <tr>
            <td colspan="2">Loading item breakdown...</td>
          </tr>
        </tbody>
      </table>
    </div> `,
  orders: `
    <h2>Unapproved Orders (<span id="order-count">0</span>)</h2>
    <div id="awaiting-container"></div>

    <h2>Approved Orders (<span id="approved-count">0</span>)</h2>
    <div id="approved-container"></div>
  `,
  "add-product": `
    <h2>Add New Product</h2>
    <form id="add-product-form">
      <label>Product Name: <input type="text" name="name" required></label><br><br>
      <label>Description: <input type="text" name="description" required></label><br><br>
      <label>Price: <input type="number" step="0.01" name="price" required></label><br><br>
      <button type="submit">Save Product</button>
      <p id="product-form-status"></p>
    </form>
  `
};

function setupProductForm() {
  const form = document.getElementById("add-product-form");
  const statusEl = document.getElementById("product-form-status");
  if (!form) return;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const submitBtn = form.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    if (statusEl) statusEl.textContent = "Saving product...";

    const formData = new FormData(form);
    const payload = {
      name: formData.get("name").trim(),
      description: formData.get("description").trim(),
      price: parseFloat(formData.get("price")),
      image: "/resources/default-product.png"
    };
	  try {
      const response = await fetch(`http://localhost:8000/api/sample-items`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Request failed with status ${response.status}`);
      }

      const result = await response.json();
      if (statusEl) statusEl.textContent = `Saved "${result.json_item.name}" (ID #${result.json_item.id})!`;
      form.reset();
    } catch (error) {
      console.error("Failed to save product:", error);
      statusEl.textContent = `Error: ${error.message}`;
    } finally {
      submitBtn.disabled = false;
    }
  });
}

function loadView(viewName) {
  mainContent.innerHTML = views[viewName] || "<p>Page not found</p>";

  if (viewName === "orders") {
    waitingOrders();
    readyOrders();
  } else if (viewName === "metrics") {
    loadMetrics();
  } else if (viewName === "add-product") {
    setupProductForm();
  }
}

// 3. Navigation Listeners
document.querySelectorAll(".nav-btn").forEach(button => {
  button.addEventListener("click", (event) => {
    const selectedView = event.target.getAttribute("data-view");
    loadView(selectedView);
  });
});


async function waitingOrders() {
  try {
    const response = await fetch("http://localhost:8000/api/orders/unapproved");
    const result = await response.json();

     const countEl = document.getElementById("order-count");
    const container = document.getElementById("awaiting-container");

    // Guard clause: Stop if user navigated away before fetch finished
    if (!countEl || !container) return;
    countEl.textContent = result.count;

   container.innerHTML = ""; // Clear any existing content

    // 3. Loop through each object in result.data and print it to the page
    result.data.forEach(order => {
      const orderCard = document.createElement("div");
      orderCard.style.border = "1px solid #ccc";
      orderCard.style.padding = "10px";
      orderCard.style.marginBottom = "10px";

      orderCard.innerHTML = `
        <p><strong>Order ID:</strong> ${order.OrderId}</p>
        <p><strong>Items:</strong> ${order.items}</p>
        <p><strong>Approved:</strong> ${order.IsApproved ? "Yes" : "No"}</p>
      `;
        const approveBtn = document.createElement("button");
      approveBtn.textContent = "Approve Order";

      // 2. Attach click event to call the backend
      approveBtn.addEventListener("click", () => approveOrder(order.OrderId));

      // 3. Add the button to the card, and the card to the container
      orderCard.appendChild(approveBtn);
      container.appendChild(orderCard);
    });

  } catch (error) {
    console.error("Error loading orders:", error);
  }
}

// Call the function when the page loads

async function readyOrders() {
  try {
    const response = await fetch("http://localhost:8000/api/orders/approved");
    const result = await response.json();

    const countEl = document.getElementById("approved-count");
    const container = document.getElementById("approved-container");

    // Guard clause: Stop if user navigated away before fetch finished
    if (!countEl || !container) return;

    countEl.textContent = result.count;

    container.innerHTML = ""; // Clear any existing content

    // 3. Loop through each object in result.data and print it to the page
    result.data.forEach(order => {
      const orderCard = document.createElement("div");
      orderCard.style.border = "1px solid #ccc";
      orderCard.style.padding = "10px";
      orderCard.style.marginBottom = "10px";

      orderCard.innerHTML = `
        <p><strong>Order ID:</strong> ${order.OrderId}</p>
        <p><strong>Items:</strong> ${order.items}</p>
        <p><strong>Approved:</strong> ${order.IsApproved ? "Yes" : "No"}</p>
      `;

      container.appendChild(orderCard);
    });

  } catch (error) {
    console.error("Error loading orders:", error);
  }
}

// Call the function when the page loads

async function approveOrder(orderId) {
  try {
    // Adjust the URL and method (PATCH, PUT, or POST) to match your backend route
    const response = await fetch(`http://localhost:8000/api/orders/approve/${orderId}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ IsApproved: 1 })
    });

    if (response.ok) {
      // Reload the list so the newly approved order disappears from the unapproved view
      waitingOrders();
      readyOrders();
    } else {
      alert("Failed to approve order.");
    }
  } catch (error) {
    console.error("Error approving order:", error);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadView("orders");
});

async function loadMetrics() {
  const revenueEl = document.getElementById("metric-revenue");
  const ordersEl = document.getElementById("metric-orders");
  const itemsBody = document.getElementById("metric-items-body");

  try {
    const response = await fetch("http://localhost:8000/api/metrics");
    if (!response.ok) {
      throw new Error(`HTTP error! Status: ${response.status}`);
    }

    const data = await response.json();

    // 1. Format and display Total Revenue (e.g., $1,450.75)
    const formattedRevenue = new Intl.NumberFormat("en-CA", {
      style: "currency",
      currency: "CAD",
    }).format(data.total_revenue);
    revenueEl.textContent = formattedRevenue;

    // 2. Display Total Orders
    ordersEl.textContent = data.total_orders.toLocaleString();

    // 3. Populate the Items Sold table
    itemsBody.innerHTML = ""; // Clear loading row

    if (!data.items_sold || data.items_sold.length === 0) {
      itemsBody.innerHTML = `<tr><td colspan="2">No items sold yet.</td></tr>`;
      return;
    }

    data.items_sold.forEach((item) => {
      const row = document.createElement("tr");

      const nameCell = document.createElement("td");
      nameCell.textContent = item.ItemName;

      const countCell = document.createElement("td");
      countCell.textContent = item.total_sold;

      row.appendChild(nameCell);
      row.appendChild(countCell);
      itemsBody.appendChild(row);
    });
  } catch (error) {
    console.error("Failed to load metrics:", error);
    const container = document.getElementById("metrics-container");
    if (container) {
      container.innerHTML = `<p class="error-msg">Error loading portal metrics. Please try again later.</p>`;
    }
  }
}
