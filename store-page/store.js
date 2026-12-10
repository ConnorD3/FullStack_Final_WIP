let cart = [];

async function loadProducts() {
  const container = document.getElementById('container');
  const fragment = document.createDocumentFragment();
  const API_BASE_URL = 'http://127.0.0.1:5000';

  try {
    const response = await fetch(`${API_BASE_URL}/api/data`);
    if (!response.ok) {
      throw new Error(`HTTP error! Status: ${response.status}`);
    }

    const data = await response.json();
    const items = data.items.sample_items || data.items; 

    container.innerHTML = '';

    items.forEach((item) => {
      const div = document.createElement('div');
      div.className = 'uniform-box';
      const imageUrl = `${API_BASE_URL}${item.image}`;

      div.innerHTML = `
        <div class="product-image">
          <img src="${imageUrl}" alt="${item.name}">
        </div>
        <div class="product-info">
          <h3 class="product-title">${item.name}</h3>
          <p class="product-description">${item.description || ''}</p>
          <span class="product-price">$${Number(item.price).toFixed(2)}</span>
          <div class="quantity-selector">
            <label for="qty-${item.id}">Qty:</label>
            <input type="number" id="qty-${item.id}" class="quantity-input" value="1" min="1" max="99">
          </div>
          <button type="button" class="add-to-cart-btn" data-id="${item.id}">Add to Cart</button>
        </div>
      `;
      fragment.appendChild(div);
    });

    container.appendChild(fragment);

  } catch (error) {
    console.error('Failed to load products:', error);
    container.innerHTML = '<p>Unable to load products. Make sure the Flask server is running.</p>';
  }
}

loadProducts();

document.getElementById('container').addEventListener('click', (event) => {
  if (!event.target.classList.contains('add-to-cart-btn')) return;

  // Find the parent product card to extract its specific data
  const card = event.target.closest('.uniform-box');
  const title = card.querySelector('.product-title').textContent.trim();
  const unitPrice = parseFloat(card.querySelector('.product-price').textContent.replace('$', ''));
  const quantity = parseInt(card.querySelector('.quantity-input').value, 10) || 1;

  addToCart(title, unitPrice, quantity);
  alert(quantity + " of " + title +" added to cart!");
});

function addToCart(name, unitPrice, quantity) {
  // Check if the item is already in the cart
  const existingItem = cart.find(item => item.name === name);

  if (existingItem) {
    existingItem.quantity += quantity;
    existingItem.sumPrice = Number((existingItem.quantity * unitPrice).toFixed(2));
  } else {
    cart.push({
      name: name,
      quantity: quantity,
      sumPrice: Number((quantity * unitPrice).toFixed(2))
    });
  }

  console.log("Current Cart:", cart);
}

// 2. Render the cart contents inside the modal
function renderCart() {
  const cartList = document.getElementById("cart-items-container");
  const cartTotalEl = document.getElementById("cart-grand-total");
  
  cartList.innerHTML = ''; // Clear old display

  if (cart.length === 0) {
    cartList.innerHTML = '<p>Your cart is empty.</p>';
    cartTotalEl.textContent = '$0.00';
    return;
  }

  let grandTotal = 0;

  cart.forEach(item => {
    grandTotal += item.sumPrice;
    const itemRow = document.createElement('div');
    itemRow.className = 'cart-item';
    itemRow.innerHTML = `
      <span><strong>${item.name}</strong> (x${item.quantity})</span>
      <span>$${item.sumPrice.toFixed(2)}</span>
    `;
    cartList.appendChild(itemRow);
  });

  cartTotalEl.textContent = `$${grandTotal.toFixed(2)}`;
}

function getSessionUserId() {
  const STORAGE_KEY = 'session_user_id';

  // 1. Check if an ID already exists for this tab/session
  let userId = sessionStorage.getItem(STORAGE_KEY);

  // 2. If not, generate a new cryptographically secure UUID and save it
  if (!userId) {
    userId = crypto.randomUUID();
    sessionStorage.setItem(STORAGE_KEY, userId);
  }

  return userId;
}


async function sendCart(cartData) {
  if (cartData.length === 0) return;

  console.log("Sending payload to backend:", JSON.stringify(cartData));

  try {
    const response = await fetch("http://127.0.0.1:5050/api/cart", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(cartData),
    });

    if (!response.ok) {
      throw new Error(`Server error: ${response.status}`);
    }

    const result = await response.json();
    console.log("Backend response:", result);

    cartData.length = 0; 
  } catch (error) {
    console.error("Failed to send cart:", error);
  }
}

const modal = document.getElementById("submit-modal");
const openBtn = document.getElementById("checkout-button");
const closeBtn = document.getElementById("close-modal");
const backBtn = document.getElementById("back-button");

backBtn.addEventListener("click", () => {
    modal.close();
});

openBtn.addEventListener("click", () => {
  renderCart();
  modal.showModal();
  openBtn.focus();
});

closeBtn.addEventListener("click", () => {
  sendCart(cart);
  modal.close();
});
