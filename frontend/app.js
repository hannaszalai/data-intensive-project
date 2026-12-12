const API_URL = "http://localhost:8000";
const REGION_ID = "FI-LPR";
const IMAGE_PATH = "images/customer/";
const USE_MOCK_DATA = true;

const restaurantImages = {
    "REST-101": "pizzarestaurant.png",
    "REST-102": "sushirestaurant.png",
    "REST-103": "saladrestaurant.png"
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
const DEMO_RESTAURANT_ID = "REST-101";


// demo data

async function loadDemoData() {
    const response = await fetch("../databases/nosql/mock_data.json");

    if (!response.ok) {
        throw new Error("Unable to load demo data");
    }

    return response.json();
}

async function loadDemoOrders() {
    const data = await loadDemoData();

    const changes = JSON.parse(
        localStorage.getItem("foodgo_demo_status") || "{}"
    );

    return data.orders.map(order => {

        const restaurant = data.restaurants.find(
            r => r.RestaurantID === order.RestaurantID
        );

        const customer = data.customers.find(
            c => c.CustomerID === order.CustomerID
        );

        const driver = data.drivers.find(
            d => d.DriverID === order.DriverID
        );

        const customerName = data.users.find(
            u => u.UserID === customer?.UserID
        )?.Username;

        const driverName = data.users.find(
            u => u.UserID === driver?.UserID
        )?.Username;

        return {
            order_id: order.OrderID,
            restaurant_id: order.RestaurantID,
            driver_id: order.DriverID,
            created_at: order.OrderTime,
            status: changes[order.OrderID] ?? order.Status,
            total: order.TotalAmount,
            restaurant_name: restaurant?.Name ?? "—",
            customer_name: customerName ?? "—",
            pickup_address: restaurant?.Address ?? "",
            delivery_address: order.DeliveryAddress,
            customer: customerName,
            restaurant: restaurant?.Name,
            driver: driverName,

            items: data.order_items
                .filter(item => item.OrderID === order.OrderID)
                .map(item => ({
                    name: restaurant?.Menus?.find(
                        product => product.ItemID === item.MenuItemID
                    )?.Name ?? item.MenuItemID,

                    quantity: item.Amount
                }))
        };
    });
}

function saveDemoStatus(orderId, status) {
    const changes = JSON.parse(
        localStorage.getItem("foodgo_demo_status") || "{}"
    );

    changes[orderId] = status;

    localStorage.setItem(
        "foodgo_demo_status",
        JSON.stringify(changes)
    );
}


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

        const url = USE_MOCK_DATA
            ? "../databases/nosql/mock_data.json"
            : `${API_URL}/restaurants/${REGION_ID}`;

        const response = USE_MOCK_DATA
            ? await fetch(url)
            : await apiFetch(url);

        if (!response.ok) {
            throw new Error("Unable to load restaurants");
        }

        const data = await response.json();

        restaurants = data.restaurants.filter(
            restaurant => restaurant.RegionID === REGION_ID
        );

        if (USE_MOCK_DATA) {

            const savedMenu = localStorage.getItem(
                "foodgoRestaurantMenu"
            );

            const restaurant = restaurants.find(
                r => r.RestaurantID === DEMO_RESTAURANT_ID
            );

            if (savedMenu && restaurant) {
                restaurant.Menus = JSON.parse(savedMenu);
            }
        }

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

function checkout() {

    const cart = getCart();

    if (cart.length === 0) {
        return;
    }

    const paymentMethod = document.querySelector(
        'input[name="payment"]:checked'
    ).value;

    const order = {
        regionId: REGION_ID,
        items: cart,
        paymentMethod: paymentMethod,

        total: cart.reduce(
            (sum, item) => sum + item.price * item.quantity,
            0
        )
    };

    if (USE_MOCK_DATA) {

        console.log("Demo order:", order);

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

        document.getElementById("confirmation-note").hidden = false;

        confirmation.hidden = false;

        document.querySelectorAll(".cart-link")
            .forEach(link => link.classList.remove("active"));

        document.querySelector(
            '.cart-link[href="#confirmation-section"]'
        ).classList.add("active");

        confirmation.scrollIntoView({
            behavior: "smooth"
        });

    } else {

        alert("Checkout API is not connected yet.");
    }
}


// restaurant

let restaurantOrders = [];
let restaurantMenu = [];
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

        if (USE_MOCK_DATA) {

            restaurantOrders = (await loadDemoOrders()).filter(
                order => order.restaurant_id === DEMO_RESTAURANT_ID
            );

        } else {

            const response = await apiFetch(
                `${API_URL}/restaurants/${accountId("restaurant_id")}/orders`
            );

            if (!response.ok) {
                throw new Error("Unable to load orders");
            }

            const data = await response.json();

            restaurantOrders = data.orders;
        }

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
                item.quantity + " × " + item.name;

            items.appendChild(product);
        });

        const total = document.createElement("strong");
        total.className = "restaurant-order-total";

        total.textContent =
            Number(order.total).toFixed(2) + "€";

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

        if (USE_MOCK_DATA) {

            saveDemoStatus(orderId, status);

        } else {

            const response = await apiFetch(
                `${API_URL}/orders/${orderId}/status`,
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

        if (USE_MOCK_DATA) {

            const savedMenu = localStorage.getItem(
                "foodgoRestaurantMenu"
            );

            if (savedMenu) {

                restaurantMenu = JSON.parse(savedMenu);

            } else {

                const data = await loadDemoData();

                const restaurant = data.restaurants.find(
                    item => item.RestaurantID === DEMO_RESTAURANT_ID
                );

                restaurantMenu = restaurant?.Menus || [];
            }

        } else {

            const response = await apiFetch(
                `${API_URL}/restaurants/${accountId("restaurant_id")}/menu`
            );

            if (!response.ok) {
                throw new Error("Unable to load menu");
            }

            const data = await response.json();

            restaurantMenu = data.menu;
        }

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

    const name = prompt(
        "Product name:",
        product?.Name || ""
    );

    if (!name || !name.trim()) return;

    const category = prompt(
        "Category:",
        product?.Category || ""
    );

    if (!category || !category.trim()) return;

    const description = prompt(
        "Description:",
        product?.Description || ""
    );

    if (description === null) return;

    const priceInput = prompt(
        "Price:",
        product?.Price ?? ""
    );

    if (priceInput === null || !priceInput.trim()) return;

    const price = Number(priceInput.replace(",", "."));

    if (!Number.isFinite(price) || price < 0) {

        alert("Invalid price.");
        return;
    }

    const available = prompt(
        "Available? (yes/no)",
        product?.Available === false ? "no" : "yes"
    );

    if (available === null) return;

    const availability = available.trim().toLowerCase();

    if (!["yes", "no"].includes(availability)) {

        alert("Please enter yes or no.");
        return;
    }

    const updatedProduct = {
        Name: name.trim(),
        Category: category.trim(),
        Description: description,
        Price: price,
        Available: availability === "yes"
    };

    try {

        if (USE_MOCK_DATA) {

            if (product) {

                Object.assign(product, updatedProduct);

            } else {

                restaurantMenu.push({
                    ItemID: "ITEM-" + Date.now(),
                    ...updatedProduct
                });
            }

            saveRestaurantMockMenu();

        } else {

            const url = product
                ? `${API_URL}/restaurants/${accountId("restaurant_id")}/menu/${product.ItemID}`
                : `${API_URL}/restaurants/${accountId("restaurant_id")}/menu`;

            const response = await apiFetch(url, {

                method: product ? "PATCH" : "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(updatedProduct)
            });

            if (!response.ok) {
                throw new Error("Unable to save product");
            }
        }

        await loadRestaurantMenu();

    } catch (error) {

        console.error(error);
        alert("Unable to save product.");
    }
}

async function deleteRestaurantProduct(itemId) {

    if (!confirm("Delete this product?")) return;

    try {

        if (USE_MOCK_DATA) {

            restaurantMenu = restaurantMenu.filter(
                product => product.ItemID !== itemId
            );

            saveRestaurantMockMenu();

        } else {

            const response = await apiFetch(
                `${API_URL}/restaurants/${accountId("restaurant_id")}/menu/${itemId}`,
                {
                    method: "DELETE"
                }
            );

            if (!response.ok) {
                throw new Error("Unable to delete product");
            }
        }

        await loadRestaurantMenu();

    } catch (error) {

        console.error(error);
        alert("Unable to delete product.");
    }
}

function saveRestaurantMockMenu() {

    localStorage.setItem(
        "foodgoRestaurantMenu",
        JSON.stringify(restaurantMenu)
    );
}


// admin

document.addEventListener("DOMContentLoaded", () => {

    if (!document.body.classList.contains("admin-page")) {
        return;
    }

    document.getElementById("admin-demo-notice").hidden =
        !USE_MOCK_DATA;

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

async function loadAdminDemoUsers() {

    const data = await loadDemoData();

    return data.users.map(user => ({
        id: user.UserID,
        name: user.Username,
        role: user.Role
    }));
}

async function loadAdminDemoDrivers() {

    const data = await loadDemoData();

    return data.drivers.map(driver => ({

        id: driver.DriverID,

        name: data.users.find(
            user => user.UserID === driver.UserID
        )?.Username,

        status: driver.IsActive ? "Active" : "Inactive"
    }));
}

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

async function loadAdminMockRestaurants() {

    const data = await loadDemoData();

    return data.restaurants || [];
}


// dashboard

async function loadAdminDashboard() {

    let statistics;
    let orders;

    try {

        if (USE_MOCK_DATA) {

            const data = await loadDemoData();
            const allOrders = await loadDemoOrders();

            statistics = {
                customers: data.customers.length,
                restaurants: data.restaurants.length,
                drivers: data.drivers.length,
                orders: allOrders.length
            };

            orders = allOrders
                .sort((a, b) =>
                    new Date(b.created_at) - new Date(a.created_at)
                )
                .slice(0, 10);

        } else {

            const [statsData, ordersData] = await Promise.all([
                adminFetch("/admin/statistics"),
                adminFetch("/admin/orders?limit=10")
            ]);

            statistics = statsData;
            orders = ordersData.orders;
        }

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
            order.customer || "—";

        row.insertCell().textContent =
            order.restaurant || "—";

        row.insertCell().textContent =
            order.driver || "—";

        row.insertCell().appendChild(
            createAdminStatus(order.status)
        );

        row.insertCell().textContent =
            order.total == null
                ? "—"
                : Number(order.total).toFixed(2) + "€";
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

                data = USE_MOCK_DATA
                    ? await loadAdminDemoUsers()
                    : (await adminFetch("/admin/users")).users;

                displayAdminTable(
                    content,
                    ["ID", "Name", "Role"],

                    data.map(user => [
                        user.id,
                        user.name,
                        user.role
                    ])
                );

                break;

            case "restaurants":

                data = USE_MOCK_DATA
                    ? await loadAdminMockRestaurants()
                    : (await adminFetch("/admin/restaurants"))
                        .restaurants;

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

                data = USE_MOCK_DATA
                    ? await loadAdminDemoDrivers()
                    : (await adminFetch("/admin/drivers")).drivers;

                displayAdminTable(
                    content,
                    ["ID", "Name", "Status"],

                    data.map(driver => [
                        driver.id,
                        driver.name,
                        driver.status
                    ])
                );

                break;

            case "orders":

                data = USE_MOCK_DATA
                    ? await loadDemoOrders()
                    : (await adminFetch("/admin/orders")).orders;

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

                if (USE_MOCK_DATA) {

                    content.textContent =
                        "Database status is unavailable in demo mode.";

                    break;
                }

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

    const DEMO_DRIVER_ID = "DRV-002";

    let driverOrders = [];
    let selectedOrderId = null;

    document.addEventListener("DOMContentLoaded", () => {

        if (!document.body.classList.contains("driver-page")) {
            return;
        }

        document.getElementById("driver-demo-label").hidden =
            !USE_MOCK_DATA;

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

            if (USE_MOCK_DATA) {

                driverOrders = (await loadDemoOrders()).filter(
                    order => order.driver_id === DEMO_DRIVER_ID
                );

            } else {

                const response = await apiFetch(
                    `${API_URL}/drivers/${accountId("driver_id")}/orders`
                );

                if (!response.ok) {
                    throw new Error("Unable to load orders");
                }

                const data = await response.json();

                driverOrders = data.orders;
            }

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

                pickupButton.addEventListener("click", () => {

                    showDriverRoute(order);

                    const collected = confirm(
                        "Have you collected the order?"
                    );

                    if (collected) {

                        updateDriverOrderStatus(
                            order.order_id,
                            "ON_THE_WAY"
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

                deliveredButton.addEventListener("click", () => {

                    if (confirm("Confirm delivery?")) {

                        updateDriverOrderStatus(
                            order.order_id,
                            "DELIVERED"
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

    function showDriverDetails(order) {

        const container = document.getElementById(
            "driver-details-content"
        );

        container.innerHTML = "";

        const details = [
            "Order: #" + order.order_id,
            "Customer: " + order.customer_name,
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
                item.quantity + " × " + item.name;

            container.appendChild(paragraph);
        });

        const total = document.createElement("strong");

        total.textContent =
            "Total: " + Number(order.total).toFixed(2) + "€";

        container.appendChild(total);

        document.getElementById(
            "driver-details-dialog"
        ).showModal();
    }


    // update delivery status

    async function updateDriverOrderStatus(orderId, status) {

        try {

            if (USE_MOCK_DATA) {

                saveDemoStatus(orderId, status);

            } else {

                const response = await apiFetch(
                    `${API_URL}/orders/${orderId}/status`,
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

    Object.keys(rolePages).forEach(role => {

        const button = document.getElementById(role);

        button.hidden = !USE_MOCK_DATA;

        button.addEventListener("click", () => {

            if (USE_MOCK_DATA) {

                window.location.href = rolePages[role];
            }
        });
    });

    loginForm.addEventListener("submit", async event => {

        event.preventDefault();

        const username = document.getElementById("username").value;
        const password = document.getElementById("password").value;

        if (USE_MOCK_DATA) {

            alert("Demo mode: select a user role below.");
            return;
        }

        try {

            const response = await apiFetch(
                `${API_URL}/login`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        username: username,
                        password: password
                    })
                }
            );

            if (!response.ok) {
                throw new Error("Login failed");
            }

            const data = await response.json();

            const role = data.role.toLowerCase();

            if (Object.hasOwn(rolePages, role)) {

                sessionStorage.setItem(
                    "foodgo_account",
                    JSON.stringify({
                        restaurant_id: data.restaurant_id,
                        driver_id: data.driver_id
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