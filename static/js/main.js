const sliderData = [
  {
    title: 'Premium Coffee, Seamless Pickup',
    subtitle: 'Pre-order your morning brew and skip the line with our fast lane service.',
    image: 'https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=1200&q=80',
    tag: 'Fresh Roast'
  },
  {
    title: 'Crafted Drinks for Busy Days',
    subtitle: 'Customize every cup with milk, sweetness, toppings, and pickup time.',
    image: 'https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?auto=format&fit=crop&w=1200&q=80',
    tag: 'Handcrafted'
  },
  {
    title: 'Your Queue, Your Coffee',
    subtitle: 'Track queue progress and arrive just in time for your order.',
    image: 'https://images.unsplash.com/photo-1511920170033-f8396924c348?auto=format&fit=crop&w=1200&q=80',
    tag: 'Fast Pickup'
  }
];
let activeSlide = 0;
let sliderInterval;

const cartButton = document.querySelector('#cartToggleButton');
const cartSidebar = document.querySelector('#cartSidebar');
const cartCountBadges = document.querySelectorAll('.cart-count');
const toastBox = document.querySelector('#toastMessage');
const themeToggle = document.querySelector('#themeToggle');
const searchInput = document.querySelector('#heroSearch');
const searchButtons = document.querySelectorAll('.nav-link');

function showToast(message) {
  if (!toastBox) return;
  toastBox.textContent = message;
  toastBox.classList.add('show');
  clearTimeout(window.toastTimeout);
  window.toastTimeout = setTimeout(() => {
    toastBox.classList.remove('show');
  }, 2800);
}

function renderSlides() {
  const slideWrapper = document.querySelector('#slideContainer');
  const dotsWrapper = document.querySelector('#slideDots');
  sliderData.forEach((slide, index) => {
    const section = document.createElement('section');
    section.className = 'slide';
    if (index === 0) section.classList.add('active');
    section.innerHTML = `
      <div class="slide-content">
        <div class="info-pill"><span class="pill-dot"></span>${slide.tag}</div>
        <h1>${slide.title}</h1>
        <p>${slide.subtitle}</p>
        <button class="primary-btn" onclick="location.href='#drinksSection'">Order Now</button>
      </div>
      <div class="slide-visual"><img src="${slide.image}" alt="${slide.tag}" loading="lazy"></div>
    `;
    slideWrapper.appendChild(section);

    const dot = document.createElement('button');
    dot.className = 'control-dot';
    if (index === 0) dot.classList.add('active');
    dot.addEventListener('click', () => setSlide(index));
    dotsWrapper.appendChild(dot);
  });
}

function setSlide(index) {
  const slides = document.querySelectorAll('.slide');
  const dots = document.querySelectorAll('.control-dot');
  activeSlide = index;
  slides.forEach((slide, idx) => slide.classList.toggle('active', idx === index));
  dots.forEach((dot, idx) => dot.classList.toggle('active', idx === index));
}

function nextSlide() {
  activeSlide = (activeSlide + 1) % sliderData.length;
  setSlide(activeSlide);
}

function startSlider() {
  sliderInterval = setInterval(nextSlide, 2800);
}

function stopSlider() {
  clearInterval(sliderInterval);
}

function toggleCart() {
  cartSidebar.classList.toggle('open');
}

async function updateCartPanel() {
  const response = await fetch('/api/cart');
  const data = await response.json();
  const list = document.querySelector('#cartList');
  const totalLabel = document.querySelector('#cartTotal');
  const subLabel = document.querySelector('#cartSubtotal');
  const taxLabel = document.querySelector('#cartTax');
  const badgeLabels = document.querySelectorAll('.cart-count');
  list.innerHTML = '';
  if (data.items.length === 0) {
    list.innerHTML = '<p style="color: var(--muted);">Your cart is empty. Add a drink and see it here.</p>';
  }
  data.items.forEach(item => {
    const node = document.createElement('div');
    node.className = 'cart-item';
    node.innerHTML = `
      <img src="${item.image}" alt="${item.name}">
      <div>
        <h4>${item.name}</h4>
        <div class="cart-meta"><span>${item.size} · ${item.quantity}x</span><span>$${(item.price * item.quantity).toFixed(2)}</span></div>
        <div class="quantity-control">
          <button onclick="changeCartQuantity(${item.id}, ${item.quantity - 1})">-</button>
          <span>${item.quantity}</span>
          <button onclick="changeCartQuantity(${item.id}, ${item.quantity + 1})">+</button>
          <button style="background: transparent; color: var(--accent);" onclick="removeCartItem(${item.id})">Remove</button>
        </div>
      </div>
    `;
    list.appendChild(node);
  });
  subLabel.textContent = `$${data.subtotal.toFixed(2)}`;
  taxLabel.textContent = `$${data.tax.toFixed(2)}`;
  totalLabel.textContent = `$${data.total.toFixed(2)}`;
  badgeLabels.forEach(badge => badge.textContent = data.count);
}

async function addToCart(drinkId) {
  const quantity = Number(document.querySelector(`#qty-${drinkId}`)?.value || 1);
  const size = document.querySelector(`#size-${drinkId}`)?.value || 'Regular';
  const ice = document.querySelector(`#ice-${drinkId}`)?.value || 'Normal';
  const sugar = document.querySelector(`#sugar-${drinkId}`)?.value || 'Medium';
  const toppings = document.querySelector(`#topping-${drinkId}`)?.value || '';
  const response = await fetch('/api/cart/add', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ drink_id: drinkId, quantity, size, ice_level: ice, sugar_level: sugar, toppings })
  });
  const result = await response.json();
  if (result.success) {
    showToast('Added to cart successfully');
    updateCartPanel();
  }
}

function adjustLocalQuantity(button, delta) {
  const input = button.parentElement.querySelector('input');
  if (!input) return;
  let value = Number(input.value) + delta;
  input.value = Math.max(1, value);
}

async function showDrinkDetails(drinkId) {
  const modal = document.querySelector('#drinkModalBackdrop');
  const response = await fetch(`/api/drink/${drinkId}`);
  if (!response.ok) return;
  const drink = await response.json();
  document.querySelector('#modalDrinkImage').src = drink.image;
  document.querySelector('#modalDrinkName').textContent = drink.name;
  document.querySelector('#modalDrinkDescription').textContent = drink.description;
  document.querySelector('#modalTags').innerHTML = `
    <span class="tag">${drink.category}</span>
    <span class="tag">${drink.rating} ⭐</span>
    <span class="tag">${drink.calories} kcal</span>
  `;
  document.querySelector('#modalDrinkSize').value = 'Regular';
  document.querySelector('#modalDrinkIce').value = drink.ice_level || 'Normal';
  document.querySelector('#modalDrinkSugar').value = drink.sugar_level || 'Medium';
  document.querySelector('#modalDrinkToppings').value = '';
  document.querySelector('#modalDrinkQty').textContent = '1';
  const addButton = document.querySelector('#modalAddToCartButton');
  addButton.onclick = () => {
    const quantity = Number(document.querySelector('#modalDrinkQty').textContent);
    const size = document.querySelector('#modalDrinkSize').value;
    const ice = document.querySelector('#modalDrinkIce').value;
    const sugar = document.querySelector('#modalDrinkSugar').value;
    const toppings = document.querySelector('#modalDrinkToppings').value;
    fetch('/api/cart/add', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ drink_id: drinkId, quantity, size, ice_level: ice, sugar_level: sugar, toppings })
    }).then(r => r.json()).then(result => {
      if (result.success) {
        showToast('Added to cart successfully');
        updateCartPanel();
        closeModal();
      }
    });
  };
  modal.classList.add('active');
}

function adjustModalQuantity(delta) {
  const qty = document.querySelector('#modalDrinkQty');
  let value = Number(qty.textContent) + delta;
  qty.textContent = Math.max(1, value);
}

function closeModal() {
  document.querySelector('#drinkModalBackdrop').classList.remove('active');
}

function handleSearch() {
  const query = searchInput?.value.trim().toLowerCase();
  if (!query) return;
  window.location.href = `/drinks?search=${encodeURIComponent(query)}`;
}

async function changeCartQuantity(itemId, quantity) {
  if (quantity < 1) {
    removeCartItem(itemId);
    return;
  }
  await fetch('/api/cart/update', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ item_id: itemId, quantity })
  });
  updateCartPanel();
}

async function removeCartItem(itemId) {
  await fetch('/api/cart/remove', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ item_id: itemId })
  });
  updateCartPanel();
}

function setupUI() {
  renderSlides();
  startSlider();
  updateCartPanel();
  cartButton?.addEventListener('click', toggleCart);
  document.querySelector('#cartClose')?.addEventListener('click', toggleCart);
  document.querySelector('#modalClose')?.addEventListener('click', closeModal);
  document.querySelector('#drinkModalBackdrop')?.addEventListener('click', event => {
    if (event.target.id === 'drinkModalBackdrop') closeModal();
  });
  document.querySelector('#supportButton')?.addEventListener('click', () => showToast('Need help? Call us at +885 123 456 789'));
  document.querySelector('#mobileMenuToggle')?.addEventListener('click', () => document.querySelector('#navLinks')?.classList.toggle('open'));
  searchInput?.addEventListener('keypress', event => { if (event.key === 'Enter') handleSearch(); });
  themeToggle?.addEventListener('click', () => document.body.classList.toggle('dark-theme'));

  // Close mobile nav when clicking on any nav link
  document.querySelectorAll('#navLinks a').forEach(a => a.addEventListener('click', () => document.querySelector('#navLinks')?.classList.remove('open')));

  // Close mobile nav when switching language
  document.querySelectorAll('.lang-toggle').forEach(a => a.addEventListener('click', () => document.querySelector('#navLinks')?.classList.remove('open')));

  // Ensure modal close is accessible via Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeModal();
  });
}

window.addEventListener('DOMContentLoaded', setupUI);
window.addEventListener('beforeunload', stopSlider);
