const API_URL = "http://localhost:8000";
const REGION_ID = "FI-LPR";
const IMAGE_PATH = "images/customer/";

const restaurantImages = {
    "REST-101": "pizzarestaurant.png",
    "REST-102": "sushirestaurant.png",
    "REST-103": "saladrestaurant.png",
    "REST-104": "burgerrestaurant.png",
    "REST-105": "indianrestaurant.png"
};

const productImages = {
    "ITEM-1001": "margherita.png",
    "ITEM-1002": "four-cheese.png",
    "ITEM-1003": "spagueti.png",
    "ITEM-1004": "saladcesar.png",
    "ITEM-1005": "tiramisu.png",
    "ITEM-1006": "pastaTomate.png",
    "ITEM-1007": "aguaitalia.png",
    "ITEM-1008": "coffe.png"
};

let restaurants = [];
let selectedRestaurant = null;
let selectedCategory = null;

const CART_KEY = "foodgo_cart";

// api

function accountId(field) {
    const account = JSON.parse(
        sessionStorage.getItem("foodgo_account") || "{}"
    );

    if (!account[field]) {
        throw new Error("Missing account identifier");
    }

    return encodeURIComponent(account[field]);
}

function apiFetch(url, options = {}) {
    return fetch(url, {
        ...options,
        credentials: "include"
    });
}

// initialization

document.addEventListener("DOMContentLoaded", () => {

    if (document.body.classList.contains("customer-page")) {

        loadRestaurants();
        updateCartCount();

        document.getElementById("home-button")
            .addEventListener("click", () => {

                window.scrollTo({
                    top: 0,
                    behavior: "smooth"
                });
            });

        document.getElementById("restaurants-button")
            .addEventListener("click", () => {

                document.querySelector(".popular-restaurants")
                    .scrollIntoView({
                        behavior: "smooth"
                    });
            });
    }

    if (document.body.classList.contains("cart-page")) {

        displayCart();

        document.getElementById("pay-button")
            .addEventListener("click", checkout);
    }
});

// customer

async function loadRestaurants() {

    const container = document.getElementById("restaurant-list");

    try {

        const response = await apiFetch(`${API_URL}/restaurants/${REGION_ID}`);

        if (!response.ok) {
            throw new Error("Unable to load restaurants");
        }

        const data = await response.json();

        restaurants = data.restaurants.filter(
            restaurant => restaurant.RegionID === REGION_ID
        );

        displayRestaurants();

        if (restaurants.length > 0) {
            selectRestaurant(restaurants[0].RestaurantID);
        }

    } catch (error) {

        console.error(error);
        container.textContent = "Unable to load FoodGo data.";
    }
}

function displayRestaurants() {

    const container = document.getElementById("restaurant-list");

    container.innerHTML = "";

    if (restaurants.length === 0) {
        container.textContent = "No restaurants available.";
        return;
    }

    restaurants.forEach(restaurant => {

        const card = document.createElement("article");
        card.className = "restaurant-card";

        const imageFile = restaurantImages[restaurant.RestaurantID];

        if (imageFile) {

            const image = document.createElement("img");

            image.src = IMAGE_PATH + imageFile;
            image.alt = restaurant.Name;
            image.className = "restaurant-photo";

            card.appendChild(image);
        }

        const name = document.createElement("h3");
        name.textContent = restaurant.Name;

        card.appendChild(name);

        const categories = [
            ...new Set(
                (restaurant.Menus || []).map(item => item.Category)
            )
        ];

        const description = document.createElement("p");
        description.textContent = categories.join(" - ");

        card.appendChild(description);

        const info = document.createElement("div");
        info.className = "restaurant-info";

        const star = document.createElement("img");
        star.src = IMAGE_PATH + "star.png";
        star.alt = "Rating";

        const rating = document.createElement("strong");
        rating.textContent = restaurant.Rating ?? "Not rated";

        info.append(star, rating);
        card.appendChild(info);

        card.addEventListener("click", () => {

            selectRestaurant(restaurant.RestaurantID);

            document.getElementById("customer-menu")
                .scrollIntoView({
                    behavior: "smooth"
                });
        });

        container.appendChild(card);
    });
}

function selectRestaurant(restaurantId) {

    selectedRestaurant = restaurants.find(
        restaurant => restaurant.RestaurantID === restaurantId
    );

    if (!selectedRestaurant) {
        return;
    }

    document.getElementById("menu-title").textContent =
        "Menu - " + selectedRestaurant.Name;

    const categories = [
        ...new Set(
            (selectedRestaurant.Menus || [])
                .map(item => item.Category)
        )
    ];

    selectedCategory = categories[0] || null;

    displayCategories();
    displayProducts();
}

function displayCategories() {

    const container = document.getElementById("menu-categories");

    container.innerHTML = "";

    const categories = [
        ...new Set(
            (selectedRestaurant.Menus || [])
                .map(item => item.Category)
        )
    ];

    categories.forEach(category => {

        const button = document.createElement("button");

        button.className = "category-button";
        button.textContent = category;

        if (category === selectedCategory) {
            button.classList.add("active");
        }

        button.addEventListener("click", () => {

            selectedCategory = category;

            displayCategories();
            displayProducts();
        });

        container.appendChild(button);
    });
}

function displayProducts() {

    const container = document.getElementById("product-list");

    container.innerHTML = "";

    const products = (selectedRestaurant.Menus || [])
        .filter(item => item.Category === selectedCategory);

    if (products.length === 0) {
        container.textContent = "No products available.";
        return;
    }

    products.forEach(product => {

        const card = document.createElement("article");
        card.className = "product-card";

        const imageFile = productImages[product.ItemID];

        if (imageFile) {

            const image = document.createElement("img");

            image.src = IMAGE_PATH + imageFile;
            image.alt = product.Name;
            image.className = "product-photo";

            card.appendChild(image);
        }

        const description = document.createElement("div");
        description.className = "product-description";

        const name = document.createElement("h3");
        name.textContent = product.Name;

        const text = document.createElement("p");
        text.textContent = product.Description;

        description.append(name, text);

        const price = document.createElement("span");
        price.className = "product-price";
        price.textContent = Number(product.Price).toFixed(2) + "€";

        const button = document.createElement("button");
        button.className = "add-button";

        button.textContent =
            product.Available ? "Add" : "Unavailable";

        button.disabled = !product.Available;

        button.addEventListener("click", () => {

            if (!addToCart(product)) {
                return;
            }

            button.textContent = "Added ✓";

            setTimeout(() => {
                button.textContent = "Add";
            }, 1000);
        });

        card.append(description, price, button);
        container.appendChild(card);
    });
}

// cart

function getCart() {

    try {

        const cart = JSON.parse(
            localStorage.getItem(CART_KEY) || "[]"
        );

        return Array.isArray(cart) ? cart : [];

    } catch (error) {

        console.error(error);
        return [];
    }
}

function saveCart(cart) {

    localStorage.setItem(
        CART_KEY,
        JSON.stringify(cart)
    );

    updateCartCount();
}

function addToCart(product) {

    const cart = getCart();

    if (cart.some(
        item => item.restaurantId !== selectedRestaurant.RestaurantID
    )) {

        alert("Please finish your current restaurant order first.");
        return false;
    }

    const existingProduct = cart.find(
        item => item.id === product.ItemID &&
            item.restaurantId === selectedRestaurant.RestaurantID
    );

    if (existingProduct) {

        existingProduct.quantity += 1;
        existingProduct.price = Number(product.Price);

    } else {

        cart.push({
            id: product.ItemID,
            restaurantId: selectedRestaurant.RestaurantID,
            restaurantName: selectedRestaurant.Name,
            name: product.Name,
            price: Number(product.Price),
            image: productImages[product.ItemID] || null,
            quantity: 1
        });
    }

    saveCart(cart);

    return true;
}

function updateCartCount() {

    const cart = getCart();

    const count = cart.reduce(
        (total, item) => total + item.quantity,
        0
    );

    const counter = document.getElementById("cart-count");

    if (counter) {
        counter.textContent = count;
    }
}

function displayCart() {

    const container = document.getElementById("cart-items");
    const cart = getCart();

    container.innerHTML = "";

    if (cart.length === 0) {
        container.textContent = "Your cart is empty.";
    }

    cart.forEach((product, index) => {

        const item = document.createElement("article");
        item.className = "cart-item";

        if (product.image) {

            const image = document.createElement("img");

            image.src = IMAGE_PATH + product.image;
            image.alt = product.name;
            image.className = "cart-product-image";

            item.appendChild(image);
        }

        const info = document.createElement("div");
        info.className = "cart-product-info";

        const name = document.createElement("h3");
        name.textContent = product.name;

        const price = document.createElement("span");
        price.className = "cart-product-price";

        price.textContent =
            (product.price * product.quantity).toFixed(2) + "€";

        info.append(name, price);

        const quantity = document.createElement("div");
        quantity.className = "cart-quantity";

        const minus = document.createElement("button");
        minus.textContent = "−";
        minus.disabled = product.quantity <= 1;

        minus.addEventListener("click", () => {
            changeQuantity(index, -1);
        });

        const number = document.createElement("span");
        number.textContent = product.quantity;

        const plus = document.createElement("button");
        plus.textContent = "+";

        plus.addEventListener("click", () => {
            changeQuantity(index, 1);
        });

        quantity.append(minus, number, plus);

        const deleteButton = document.createElement("button");

        deleteButton.className = "cart-delete";
        deleteButton.setAttribute("aria-label", "Remove product");

        const deleteImage = document.createElement("img");

        deleteImage.src = "images/cart/delete.png";
        deleteImage.alt = "";

        deleteButton.appendChild(deleteImage);

        deleteButton.addEventListener("click", () => {
            removeFromCart(index);
        });

        item.append(info, quantity, deleteButton);

        container.appendChild(item);
    });

    updateCartTotal();
}

function changeQuantity(index, amount) {

    const cart = getCart();

    if (!cart[index]) {
        return;
    }

    cart[index].quantity += amount;

    if (cart[index].quantity < 1) {
        cart[index].quantity = 1;
    }

    saveCart(cart);
    displayCart();
}

function removeFromCart(index) {

    const cart = getCart();

    cart.splice(index, 1);

    saveCart(cart);
    displayCart();
}

function updateCartTotal() {

    const cart = getCart();

    const total = cart.reduce(
        (sum, product) => sum + product.price * product.quantity,
        0
    );

    document.getElementById("cart-total").textContent =
        total.toFixed(2) + "€";

    document.getElementById("pay-button-text").textContent =
        "Pay " + total.toFixed(2) + "€";

    document.getElementById("pay-button").disabled =
        cart.length === 0;
}

// checkout

async function checkout() {

    const cart = getCart();

    if (cart.length === 0) return;

    const payment = document.querySelector(
        'input[name="payment"]:checked'
    );

    if (!payment) {
        alert("Please select a payment method.");
        return;
    }

    const paymentMethods = {
        card: "CARD",
        paypal: "WALLET",
        cash: "CASH"
    };

    const paymentMethod = paymentMethods[payment.value];

    if (!paymentMethod) {
        alert("Invalid payment method.");
        return;
    }

    const addressInput = document.getElementById("delivery-address");
const addressError = document.getElementById("delivery-address-error");

const deliveryAddress = addressInput.value.trim();

if (deliveryAddress.length < 3) {
    addressError.hidden = false;
    addressInput.focus();
    return;
}

addressError.hidden = true;


    const order = {
    customer_id: Number(accountId("customer_id")),
    restaurant_id: cart[0].restaurantId,
    restaurant_region_id: REGION_ID,
    delivery_address: deliveryAddress.trim(),
    payment_method: paymentMethod,
    items: cart.map(item => ({
        menu_item_id: item.id,
        amount: item.quantity,
        unit_price: item.price
    }))
    };

    const payButton = document.getElementById("pay-button");

    payButton.disabled = true;

    try {

        const response = await apiFetch(
            `${API_URL}/orders`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(order)
            }
        );

        if (!response.ok) {
            throw new Error("Unable to create order");
        }

        const data = await response.json();

        if (!data.order_id) {
            throw new Error("Order not confirmed");
        }
        saveCart([]);

        displayCart();

        document.getElementById("cart-section").hidden = true;

        document.getElementById("payment-section").hidden = true;

        const confirmation = document.getElementById(
            "confirmation-section"
        );

        confirmation.querySelector("h2").textContent =
            "Thank you for your order!";

        confirmation.querySelector("p").textContent =
            "We hope you enjoy your meal.";

        confirmation.hidden = false;

        document.querySelectorAll(".cart-link")
            .forEach(link => link.classList.remove("active"));

        document.querySelector(
            '.cart-link[href="#confirmation-section"]'
        )?.classList.add("active");

        confirmation.scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        console.error(error);

        alert(
            "Unable to confirm your order. Please check its status before trying again."
        );

    } finally {

        payButton.disabled = getCart().length === 0;
    }
}

// restaurant

let restaurantOrders = [];
let restaurantMenu = [];
let restaurantVersion = 0;
let restaurantOrderFilter = "NEW";

document.addEventListener("DOMContentLoaded", () => {

    if (!document.body.classList.contains("restaurant-page")) {
        return;
    }

    loadRestaurantOrders();

    document.querySelectorAll(".order-filter").forEach(button => {

        button.addEventListener("click", () => {

            restaurantOrderFilter =
                button.dataset.status.toUpperCase();

            document.querySelectorAll(".order-filter")
                .forEach(item => item.classList.remove("active"));

            button.classList.add("active");

            displayRestaurantOrders();
        });
    });

    document.getElementById("restaurant-orders-button")
        .addEventListener("click", () => {

            showRestaurantSection("orders");
            loadRestaurantOrders();
        });

    document.getElementById("restaurant-menu-button")
        .addEventListener("click", () => {

            showRestaurantSection("menu");
            loadRestaurantMenu();
        });

    document.getElementById("add-menu-item")
        .addEventListener("click", () => {

            editRestaurantProduct();
        });
});

function showRestaurantSection(section) {

    document.getElementById("restaurant-orders-section").hidden =
        section !== "orders";

    document.getElementById("restaurant-menu-section").hidden =
        section !== "menu";

    document.getElementById("restaurant-orders-button")
        .classList.toggle("active", section === "orders");

    document.getElementById("restaurant-menu-button")
        .classList.toggle("active", section === "menu");
}

async function loadRestaurantOrders() {

    const container = document.getElementById(
        "restaurant-orders-list"
    );

    try {

        const response = await apiFetch(
            `${API_URL}/restaurants/${accountId("restaurant_id")}/orders?region_id=${REGION_ID}`
        );

        if (!response.ok) {
            throw new Error("Unable to load orders");
        }

        const data = await response.json();

        restaurantOrders = data;

        displayRestaurantOrders();

    } catch (error) {

        console.error(error);

        container.textContent =
            "Unable to load restaurant orders.";
    }
}

function displayRestaurantOrders() {

    const container = document.getElementById(
        "restaurant-orders-list"
    );

    container.innerHTML = "";

    updateRestaurantOrderCounts();

    const filteredOrders = restaurantOrders.filter(order => {

        if (restaurantOrderFilter === "COMPLETED") {

            return ["DELIVERED", "CANCELLED"]
                .includes(order.status);
        }

        return order.status === restaurantOrderFilter ||
            (restaurantOrderFilter === "NEW" &&
                order.status === "PENDING");
    });

    if (filteredOrders.length === 0) {

        container.textContent = "No orders available.";
        return;
    }

    filteredOrders.forEach(order => {

        const card = document.createElement("article");
        card.className = "restaurant-order-card";

        const header = document.createElement("div");
        header.className = "restaurant-order-header";

        const title = document.createElement("h2");
        title.textContent = "Order #" + order.order_id;

        const time = document.createElement("span");
        time.className = "restaurant-order-time";

        time.textContent = new Date(order.created_at)
            .toLocaleTimeString("en-GB", {
                hour: "2-digit",
                minute: "2-digit"
            });

        header.append(title, time);

        const body = document.createElement("div");
        body.className = "restaurant-order-body";

        const items = document.createElement("div");
        items.className = "restaurant-order-items";

        (order.items || []).forEach(item => {

            const product = document.createElement("p");

            product.textContent =
                item.amount + " × " + item.menu_item_id;
            items.appendChild(product);
        });

        const total = document.createElement("strong");
        total.className = "restaurant-order-total";

        total.textContent =
            Number(order.total_amount).toFixed(2) + "€";
            
        items.appendChild(total);

        const actions = document.createElement("div");
        actions.className = "restaurant-order-actions";

        if (["NEW", "PENDING"].includes(order.status)) {

            actions.append(

                createRestaurantAction(
                    order.order_id,
                    "PREPARING",
                    "Accept",
                    "accept.png"
                ),

                createRestaurantAction(
                    order.order_id,
                    "CANCELLED",
                    "Reject",
                    "reject.png"
                )
            );

        } else if (order.status === "PREPARING") {

            actions.appendChild(
                createRestaurantAction(
                    order.order_id,
                    "READY",
                    "Mark as ready"
                )
            );

        } else if (order.status === "READY") {

            const status = document.createElement("strong");
            status.textContent = "Waiting for driver";

            actions.appendChild(status);

        } else {

            const status = document.createElement("strong");
            status.textContent = order.status;

            actions.appendChild(status);
        }

        body.append(items, actions);
        card.append(header, body);

        container.appendChild(card);
    });
}

function createRestaurantAction(orderId, status, label, imageFile) {

    const button = document.createElement("button");

    if (imageFile) {

        button.className = "restaurant-action-button";

        const image = document.createElement("img");

        image.src = "images/restaurant/" + imageFile;
        image.alt = label;

        button.appendChild(image);

    } else {

        button.className = "restaurant-status-button";
        button.textContent = label;
    }

    button.addEventListener("click", async () => {

        button.disabled = true;

        try {

            await updateRestaurantOrderStatus(orderId, status);

        } finally {

            button.disabled = false;
        }
    });

    return button;
}

// update order status

async function updateRestaurantOrderStatus(orderId, status) {

    try {

        const response = await apiFetch(
            `${API_URL}/orders/${encodeURIComponent(orderId)}/status?region_id=${REGION_ID}`,
            {
                method: "PATCH",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    status: status
                })
            }
        );

        if (!response.ok) {
            throw new Error("Unable to update order");
        }

        await loadRestaurantOrders();

    } catch (error) {

        console.error(error);
        alert("Unable to update the order.");
    }
}

function updateRestaurantOrderCounts() {

    const statuses = ["NEW", "PREPARING", "READY"];

    statuses.forEach(status => {

        const count = restaurantOrders.filter(
            order => order.status === status ||
                (status === "NEW" && order.status === "PENDING")
        ).length;

        document.getElementById(
            status.toLowerCase() + "-count"
        ).textContent = count;
    });
}

// restaurant menu

async function loadRestaurantMenu() {

    const container = document.getElementById(
        "restaurant-menu-list"
    );

    try {

        const response = await apiFetch(
           `${API_URL}/restaurants/${accountId("restaurant_id")}/menu?region_id=${REGION_ID}`
        );

        if (!response.ok) {
            throw new Error("Unable to load menu");
        }

        const data = await response.json();

        restaurantMenu = data.Menus;
        restaurantVersion = data.version;
        
        displayRestaurantMenu();

    } catch (error) {

        console.error(error);
        container.textContent = "Unable to load menu.";
    }
}

function displayRestaurantMenu() {

    const container = document.getElementById(
        "restaurant-menu-list"
    );

    container.innerHTML = "";

    if (restaurantMenu.length === 0) {

        container.textContent = "No products available.";
        return;
    }

    restaurantMenu.forEach(product => {

        const card = document.createElement("article");
        card.className = "restaurant-menu-card";

        const imageFile = productImages[product.ItemID];

        if (imageFile) {

            const image = document.createElement("img");

            image.src = IMAGE_PATH + imageFile;
            image.alt = product.Name;
            image.className = "restaurant-menu-photo";

            card.appendChild(image);
        }

        const info = document.createElement("div");
        info.className = "restaurant-menu-info";

        const name = document.createElement("h3");
        name.textContent = product.Name;

        const category = document.createElement("p");
        category.textContent = product.Category;

        const description = document.createElement("p");
        description.textContent = product.Description;

        const availability = document.createElement("p");

        availability.textContent =
            product.Available ? "Available" : "Unavailable";

        info.append(
            name,
            category,
            description,
            availability
        );

        const price = document.createElement("span");
        price.className = "restaurant-menu-price";

        price.textContent =
            Number(product.Price).toFixed(2) + "€";

        const editButton = document.createElement("button");

        editButton.className = "restaurant-edit-button";
        editButton.textContent = "Edit";

        editButton.addEventListener("click", () => {

            editRestaurantProduct(product);
        });

        const deleteButton = document.createElement("button");

        deleteButton.className = "restaurant-delete-button";
        deleteButton.textContent = "Delete";

        deleteButton.addEventListener("click", () => {

            deleteRestaurantProduct(product.ItemID);
        });

        card.append(
            info,
            price,
            editButton,
            deleteButton
        );

        container.appendChild(card);
    });
}

// edit menu

async function editRestaurantProduct(product = null) {

    const dialog = document.getElementById("restaurant-product-dialog");

    document.getElementById("restaurant-product-title").textContent =
        product ? "Edit product" : "Add product";

    document.getElementById("product-name").value =
        product?.Name || "";

    document.getElementById("product-category").value =
        product?.Category || "";

    document.getElementById("product-description").value =
        product?.Description || "";

    document.getElementById("product-price").value =
        product?.Price ?? "";

    document.getElementById("product-available").checked =
        product?.Available !== false;

    dialog.returnValue = "";

    const result = await new Promise(resolve => {
        dialog.addEventListener("close", () => {
            resolve(dialog.returnValue);
        }, { once: true });

        dialog.showModal();
    });

    if (result !== "save") return;

    const updatedProduct = {
        Name: document.getElementById("product-name").value.trim(),
        Category: document.getElementById("product-category").value.trim(),
        Description: document.getElementById("product-description").value,
        Price: Number(document.getElementById("product-price").value),
        Available: document.getElementById("product-available").checked
    };

    if (!updatedProduct.Name || !updatedProduct.Category) return;

    try {

        const url = product
            ? `${API_URL}/restaurants/${accountId("restaurant_id")}/menu/${encodeURIComponent(product.ItemID)}?region_id=${REGION_ID}`
            : `${API_URL}/restaurants/${accountId("restaurant_id")}/menu?region_id=${REGION_ID}`;

        const response = await apiFetch(url, {

            method: product ? "PATCH" : "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(product
    ? {
        expected_version: restaurantVersion,
        updates: updatedProduct
    }
    : {
        ...updatedProduct,
        ItemID: "ITEM-" + Date.now()
    }
)
           
        });

        if (!response.ok) {
            throw new Error("Unable to save product");
        }

        await loadRestaurantMenu();

    } catch (error) {

        console.error(error);
        alert("Unable to save product.");
    }
}

async function deleteRestaurantProduct(itemId) {

    const dialog = document.getElementById("restaurant-delete-dialog");

dialog.returnValue = "";

const result = await new Promise(resolve => {
    dialog.addEventListener("close", () => {
        resolve(dialog.returnValue);
    }, { once: true });

    dialog.showModal();
});

if (result !== "delete") return;

    try {

        const response = await apiFetch(
            `${API_URL}/restaurants/${accountId("restaurant_id")}/menu/${encodeURIComponent(itemId)}?region_id=${REGION_ID}`,
            {
                method: "DELETE"
            }
        );

        if (!response.ok) {
            throw new Error("Unable to delete product");
        }

        await loadRestaurantMenu();

    } catch (error) {

        console.error(error);
        alert("Unable to delete product.");
    }
}

// admin

document.addEventListener("DOMContentLoaded", () => {

    if (!document.body.classList.contains("admin-page")) {
        return;
    }

    loadAdminDashboard();

    document.querySelectorAll(".admin-link").forEach(button => {

        button.addEventListener("click", () => {

            document.querySelectorAll(".admin-link")
                .forEach(item => item.classList.remove("active"));

            button.classList.add("active");

            showAdminSection(button.dataset.section);
        });
    });
});

async function adminFetch(endpoint) {

    const response = await apiFetch(
        `${API_URL}${endpoint}`
    );

    if (!response.ok) {

        throw new Error(
            `Request failed: ${response.status}`
        );
    }

    return response.json();
}

// dashboard

async function loadAdminDashboard() {

    let statistics;
    let orders;

    try {

        const [statsData, ordersData] = await Promise.all([
            adminFetch("/admin/statistics"),
            adminFetch("/admin/orders?limit=10")
        ]);

        statistics = statsData;
        orders = ordersData;

        displayAdminStatistics(statistics);

        displayAdminOrders(
            orders,
            document.getElementById("admin-recent-orders")
        );

    } catch (error) {

        console.error(error);

        const tbody = document.getElementById(
            "admin-recent-orders"
        );

        tbody.innerHTML = "";

        const row = tbody.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 6;
        cell.textContent = "Unable to load dashboard data.";
    }
}

function displayAdminStatistics(statistics) {

    const categories = [
        "customers",
        "restaurants",
        "drivers",
        "orders"
    ];

    categories.forEach(category => {

        const count = statistics[category];

        document.getElementById(
            `admin-${category}-count`
        ).textContent = count == null
            ? "—"
            : Number(count).toLocaleString("en-GB");

        const growthElement = document.getElementById(
            `admin-${category}-growth`
        );

        growthElement.parentElement.hidden = true;
    });
}

function createAdminStatus(status) {

    const element = document.createElement("span");

    const normalizedStatus =
        String(status || "UNKNOWN").toUpperCase();

    element.className = "admin-status";

    if (["DELIVERED", "COMPLETED"].includes(normalizedStatus)) {

        element.classList.add("admin-status-delivered");
        element.textContent = "Delivered";

    } else if ([
        "IN_PROGRESS",
        "PREPARING",
        "READY",
        "ON_THE_WAY",
        "IN_TRANSIT",
        "ACCEPTED"
    ].includes(normalizedStatus)) {

        element.classList.add("admin-status-progress");
        element.textContent = "In Progress";

    } else if ([
        "REJECTED",
        "CANCELLED"
    ].includes(normalizedStatus)) {

        element.classList.add("admin-status-rejected");

        element.textContent = normalizedStatus === "REJECTED"
            ? "Rejected"
            : "Cancelled";

    } else {

        element.classList.add("admin-status-pending");

        element.textContent = ["NEW", "PENDING"]
            .includes(normalizedStatus)
                ? "Pending"
                : normalizedStatus;
    }

    return element;
}

function displayAdminOrders(orders, tbody) {

    tbody.innerHTML = "";

    if (!orders.length) {

        const row = tbody.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 6;
        cell.textContent = "No orders available.";

        return;
    }

    orders.forEach(order => {

        const row = tbody.insertRow();

        row.insertCell().textContent =
            "#" + order.order_id;

        row.insertCell().textContent =
            order.customer_name || order.customer_id || "—";

        row.insertCell().textContent =
            order.restaurant_name || order.restaurant_id || "—";

        row.insertCell().textContent =
            order.driver_name || order.driver_id || "—";

        row.insertCell().appendChild(
            createAdminStatus(order.status)
        );

        row.insertCell().textContent =
            order.total_amount == null
                ? "—"
                : Number(order.total_amount).toFixed(2) + "€";
    });
}

// admin navigation

async function showAdminSection(section) {

    const dashboard = document.getElementById(
        "admin-dashboard-section"
    );

    const details = document.getElementById(
        "admin-details-section"
    );

    const title = document.getElementById(
        "admin-section-title"
    );

    const content = document.getElementById(
        "admin-section-content"
    );

    dashboard.hidden = section !== "dashboard";
    details.hidden = section === "dashboard";

    if (section === "dashboard") {

        await loadAdminDashboard();
        return;
    }

    title.textContent =
        section.charAt(0).toUpperCase() + section.slice(1);

    content.textContent = "Loading...";

    try {

        let data;

        switch (section) {

            case "users":

                data = await adminFetch("/admin/users");

                displayAdminTable(
                    content,
                    ["ID", "Name", "Role"],

                    data.map(user => [
                       user.user_id,
                       user.username,
                       user.role
                    ])
                );

                break;

            case "restaurants":

                data = await adminFetch("/admin/restaurants");

                displayAdminTable(
                    content,
                    ["ID", "Restaurant", "Region", "Rating"],

                    data.map(restaurant => [
                        restaurant.RestaurantID,
                        restaurant.Name,
                        restaurant.RegionID,
                        restaurant.Rating
                    ])
                );

                break;

            case "drivers":

                data = await adminFetch("/admin/drivers");

                displayAdminTable(
                    content,
                    ["ID", "Name", "Status"],

                    data.map(driver => [
                        driver.driver_id,
                        driver.username,
                        driver.is_available ? "Available" : "Unavailable"
                    ])
                );

                break;

            case "orders":

                data = await adminFetch("/admin/orders");

                const tbody = createAdminTable(
                    content,
                    [
                        "ID",
                        "Customer",
                        "Restaurant",
                        "Driver",
                        "Status",
                        "Total"
                    ]
                );

                displayAdminOrders(data, tbody);

                break;

            case "databases":

                data = (await adminFetch("/admin/databases"))
                    .databases;

                displayAdminDatabases(content, data);

                break;

            case "settings":

                content.textContent =
                    "Settings are not available in this version.";

                break;
        }

    } catch (error) {

        console.error(error);
        content.textContent = "Unable to load data.";
    }
}

function createAdminTable(container, headers) {

    container.innerHTML = "";

    const wrapper = document.createElement("div");
    wrapper.className = "admin-table-container";

    const table = document.createElement("table");
    table.className = "admin-table";

    const thead = table.createTHead();
    const headerRow = thead.insertRow();

    headers.forEach(header => {

        const th = document.createElement("th");
        th.textContent = header;

        headerRow.appendChild(th);
    });

    const tbody = table.createTBody();

    wrapper.appendChild(table);
    container.appendChild(wrapper);

    return tbody;
}

function displayAdminTable(container, headers, rows) {

    const tbody = createAdminTable(container, headers);

    if (!rows.length) {

        const row = tbody.insertRow();
        const cell = row.insertCell();

        cell.colSpan = headers.length;
        cell.textContent = "No data available.";

        return;
    }

    rows.forEach(values => {

        const row = tbody.insertRow();

        values.forEach(value => {

            row.insertCell().textContent =
                value ?? "—";
        });
    });
}

// databases

function displayAdminDatabases(container, databases) {

    container.innerHTML = "";

    databases.forEach(database => {

        const card = document.createElement("article");
        card.className = "admin-database-card";

        const title = document.createElement("h2");
        title.textContent = database.name;

        const description = document.createElement("p");
        description.textContent = database.description || "";

        const status = document.createElement("p");
        status.textContent = database.status;

        status.className =
            String(database.status).toLowerCase() === "online"
                ? "admin-database-online"
                : "admin-database-offline";

        card.append(title, description, status);

        container.appendChild(card);
    });
}

// driver

(() => {

    let driverOrders = [];
    let selectedOrderId = null;

    document.addEventListener("DOMContentLoaded", () => {

        if (!document.body.classList.contains("driver-page")) {
            return;
        }

        loadDriverOrders();

        document.getElementById("driver-map-button")
            .addEventListener("click", () => {

                document.getElementById("driver-map-section")
                    .scrollIntoView({
                        behavior: "smooth"
                    });
            });

        document.getElementById("driver-orders-button")
            .addEventListener("click", () => {

                document.getElementById("driver-orders-list")
                    .scrollIntoView({
                        behavior: "smooth"
                    });

                loadDriverOrders();
            });
    });

    async function loadDriverOrders() {

        try {

            const response = await apiFetch(
                `${API_URL}/drivers/${accountId("driver_id")}/orders`
            );

            if (!response.ok) {
                throw new Error("Unable to load orders");
            }

            const data = await response.json();

            driverOrders = data;

            displayDriverOrders();

        } catch (error) {

            console.error(error);

            document.getElementById(
                "driver-orders-list"
            ).textContent = "Unable to load assigned orders.";
        }
    }

    function displayDriverOrders() {

        const container = document.getElementById(
            "driver-orders-list"
        );

        container.innerHTML = "";

        if (driverOrders.length === 0) {

            container.textContent = "No assigned orders.";
            return;
        }

        driverOrders.forEach(order => {

            const card = document.createElement("article");
            card.className = "driver-order-card";

            if (order.order_id === selectedOrderId) {
                card.classList.add("selected");
            }

            const title = document.createElement("h2");
            title.textContent = "#" + order.order_id;

            const restaurant = document.createElement("p");

            restaurant.textContent =
                "Restaurant: " + order.restaurant_name;

            const pickup = document.createElement("p");

            pickup.textContent =
                "Pickup: " + order.pickup_address;

            const delivery = document.createElement("p");

            delivery.textContent =
                "Delivery: " + order.delivery_address;

            const status = document.createElement("p");
            status.className = "driver-order-status";

            status.textContent =
                formatDriverStatus(order.status);

            const actions = document.createElement("div");
            actions.className = "driver-order-actions";

            const detailsButton = createDriverImageButton(
                "details.png",
                "View Details"
            );

            detailsButton.addEventListener("click", () => {

                showDriverRoute(order);
                showDriverDetails(order);
            });

            actions.appendChild(detailsButton);

            if (order.status === "READY") {

                const pickupButton = createDriverImageButton(
                    "topickup.png",
                    "To Pickup"
                );

                pickupButton.addEventListener("click", async () => {
                    showDriverRoute(order);

                    const collected = await showDriverConfirmation(
                        "Have you collected the order?"
                    );

                    if (collected) {

                        updateDriverOrderStatus(
                            order.order_id,
                            "ON_THE_WAY",
                            order.restaurant_region_id
                        );
                    }
                });

                actions.appendChild(pickupButton);

            } else if (order.status === "ON_THE_WAY") {

                const deliveredButton =
                    document.createElement("button");

                deliveredButton.className =
                    "driver-green-button";

                deliveredButton.textContent =
                    "Mark as delivered";

                deliveredButton.addEventListener("click", async () => {

                    if (await showDriverConfirmation("Confirm delivery?")) {
                        updateDriverOrderStatus(
                            order.order_id,
                            "DELIVERED",
                            order.restaurant_region_id
                        );
                    }
                });

                actions.appendChild(deliveredButton);
            }

            card.append(
                title,
                restaurant,
                pickup,
                delivery,
                status,
                actions
            );

            container.appendChild(card);
        });
    }

    function createDriverImageButton(file, label) {

        const button = document.createElement("button");
        button.className = "driver-image-button";

        const image = document.createElement("img");

        image.src = "images/driver/" + file;
        image.alt = label;

        button.appendChild(image);

        return button;
    }

    function formatDriverStatus(status) {

        const labels = {
            NEW: "Pending",
            PENDING: "Pending",
            PREPARING: "Preparing",
            READY: "Ready for pickup",
            ON_THE_WAY: "On the way",
            DELIVERED: "Delivered",
            CANCELLED: "Cancelled"
        };

        return labels[status] || status;
    }

    // google maps

    function showDriverRoute(order) {

        selectedOrderId = order.order_id;

        document.getElementById(
            "driver-map-placeholder"
        ).hidden = true;

        document.getElementById(
            "driver-route-info"
        ).hidden = false;

        document.getElementById(
            "driver-pickup-address"
        ).textContent = order.pickup_address;

        document.getElementById(
            "driver-delivery-address"
        ).textContent = order.delivery_address;

        const frame = document.getElementById(
            "driver-map-frame"
        );

        const pickup = encodeURIComponent(
            order.pickup_address
        );

        const delivery = encodeURIComponent(
            order.delivery_address
        );

        frame.src =
            `https://maps.google.com/maps?saddr=${pickup}&daddr=${delivery}&output=embed`;

        frame.hidden = false;

        const navigationButton = document.getElementById(
            "driver-navigation-button"
        );

        navigationButton.href =
            `https://www.google.com/maps/dir/?api=1&origin=${pickup}&destination=${delivery}`;

        displayDriverOrders();
    }

    function showDriverConfirmation(message) {
    return new Promise(resolve => {
        const dialog = document.getElementById("driver-confirm-dialog");

        document.getElementById("driver-confirm-message").textContent = message;

        dialog.returnValue = "";

        dialog.addEventListener("close", () => {
            resolve(dialog.returnValue === "confirm");
        }, { once: true });

        dialog.showModal();
    });
}

    function showDriverDetails(order) {

        const container = document.getElementById(
            "driver-details-content"
        );

        container.innerHTML = "";

        const details = [
            "Order: #" + order.order_id,
            "Customer: " + (order.customer_name || order.customer_id),
            "Restaurant: " + order.restaurant_name,
            "Pickup: " + order.pickup_address,
            "Delivery: " + order.delivery_address,
            "Status: " + formatDriverStatus(order.status)
        ];

        details.forEach(detail => {

            const paragraph = document.createElement("p");
            paragraph.textContent = detail;

            container.appendChild(paragraph);
        });

        const heading = document.createElement("h3");
        heading.textContent = "Products";

        container.appendChild(heading);

        (order.items || []).forEach(item => {

            const paragraph = document.createElement("p");

            paragraph.textContent =
                item.amount + " × " + item.menu_item_id;

            container.appendChild(paragraph);
        });

        const total = document.createElement("strong");

        total.textContent =
            "Total: " + Number(order.total_amount).toFixed(2) + "€";
        container.appendChild(total);

        document.getElementById(
            "driver-details-dialog"
        ).showModal();
    }

    // update delivery status

    async function updateDriverOrderStatus(orderId, status, regionId) {
    try {
        const query = regionId
            ? `?region_id=${encodeURIComponent(regionId)}`
            : `?region_id=${encodeURIComponent(REGION_ID)}`;

        const response = await apiFetch(
            `${API_URL}/orders/${encodeURIComponent(orderId)}/status${query}`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    status: status
                })
            }
        );

        if (!response.ok) {
            throw new Error("Unable to update status");
        }

        await loadDriverOrders();
    } catch (error) {
        console.error(error);
        alert("Unable to update delivery status.");
    }
}


})();

// login
document.addEventListener("DOMContentLoaded", () => {

    const loginForm = document.getElementById("login-form");

    if (!loginForm) return;

    const rolePages = {
        customer: "customer.html",
        restaurant: "restaurant.html",
        driver: "driver.html",
        admin: "admin.html"
    };

    loginForm.addEventListener("submit", async event => {

        event.preventDefault();

        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;

        try {

            const response = await apiFetch(
                `${API_URL}/login`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        email: username.trim(),
                        password: password
                    })
                }
            );

            if (!response.ok) {
                throw new Error("Login failed");
            }

            const data = await response.json();

            const role = data.user.role.toLowerCase();

            if (Object.hasOwn(rolePages, role)) {

                sessionStorage.setItem(
                    "foodgo_account",
                    JSON.stringify({
                        customer_id: data.user.user_id,
                        restaurant_id: data.user.restaurant_id,
                        driver_id: data.user.driver_id
                    })
                );

                window.location.href = rolePages[role];

            } else {

                alert("Unknown user role.");
            }

        } catch (error) {

            console.error(error);

            alert(
                "Unable to sign in. Please check your credentials."
            );
        }
    });
});

// Customer order history

async function loadCustomerOrders() {

    const container = document.getElementById(
        "customer-orders-list"
    );

    container.textContent = "Loading orders...";

    try {

        const customerId = accountId("customer_id");

        const response = await apiFetch(
            `${API_URL}/orders/customer/${customerId}`
        );

        if (response.status === 404) {
            container.textContent =
                "Order history is currently unavailable.";
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to load orders");
        }

        const data = await response.json();

        const orders = Array.isArray(data)
            ? data
            : data.orders;

        if (!Array.isArray(orders)) {
            throw new Error("Invalid order response");
        }

        container.innerHTML = "";

        if (orders.length === 0) {
            container.textContent = "You have no orders yet.";
            return;
        }

        orders.forEach(order => {

            const card = document.createElement("article");
            card.className = "customer-order-card";

            const title = document.createElement("h3");
            title.textContent = "Order #" + order.order_id;

            const restaurant = document.createElement("p");

            const restaurantInfo = restaurants.find(
                item => item.RestaurantID === order.restaurant_id
            );

            restaurant.textContent = "Restaurant: " +
                (restaurantInfo?.Name || order.restaurant_id);

            const date = document.createElement("p");
            date.textContent = "Date: " +
                new Date(order.created_at).toLocaleString();

            const address = document.createElement("p");
            address.textContent = "Delivery address: " +
                order.delivery_address;

            const status = document.createElement("p");
            status.className = "customer-order-status";
            status.textContent = "Status: " +
                String(order.status).replace(/_/g, " ");

            const total = document.createElement("strong");
            total.textContent = "Total: " +
                Number(order.total_amount).toFixed(2) + "€";

            card.append(
                title,
                restaurant,
                date,
                address,
                status,
                total
            );

            container.appendChild(card);
        });

    } catch (error) {

        console.error(error);

        container.textContent =
            "Unable to load your orders. Please try again later.";
    }
}

document.addEventListener("DOMContentLoaded", () => {

    if (!document.body.classList.contains("customer-page")) {
        return;
    }

    const ordersButton = document.getElementById(
        "customer-orders-button"
    );

    const ordersSection = document.getElementById(
        "customer-orders-section"
    );

    ordersButton.addEventListener("click", () => {

        ordersSection.hidden = false;

        loadCustomerOrders();

        ordersSection.scrollIntoView({
            behavior: "smooth"
        });
    });

});
