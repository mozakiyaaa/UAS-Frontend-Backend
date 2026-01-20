from flask import Flask, render_template, request, redirect, session, send_from_directory
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "emas_berkah_123"

# =====================
# KONEKSI MONGODB
# =====================
client = MongoClient("mongodb://localhost:27017/")
db = client["toko_emas"]

products_col = db["products"]
orders_col = db["orders"]

# =====================
# SERVE IMAGES
# =====================
@app.route("/img/<path:filename>")
def serve_image(filename):
    # Path ke folder img (sejajar dengan folder frontend)
    img_folder = os.path.join(os.path.dirname(__file__), '..', 'img')
    return send_from_directory(img_folder, filename)

# =====================
# HOME - LIST PRODUK
# =====================
@app.route("/")
def index():
    products = list(products_col.find())
    return render_template("index.html", products=products)

# =====================
# DETAIL PRODUK
# =====================
@app.route("/product/<id>")
def product_detail(id):
    product = products_col.find_one({"_id": ObjectId(id)})
    if not product:
        return redirect("/")
    return render_template("product_detail.html", product=product)

# =====================
# TAMBAH KE CART
# =====================
@app.route("/cart/add/<id>")
def add_to_cart(id):
    if "cart" not in session:
        session["cart"] = []

    session["cart"].append(id)
    session.modified = True
    return redirect("/cart")

# =====================
# CART
# =====================
@app.route("/cart")
def cart():
    cart_items = []
    total_weight = 0
    total_price = 0

    for pid in session.get("cart", []):
        item = products_col.find_one({"_id": ObjectId(pid)})
        if item:
            cart_items.append(item)
            total_weight += item.get("berat", 0)
            total_price += item.get("harga", 0)

    return render_template(
        "cart.html",
        cart_items=cart_items,
        total_weight=total_weight,
        total_price=total_price
    )

# =====================
# REMOVE ITEM CART
# =====================
@app.route("/cart/remove/<id>")
def remove_from_cart(id):
    if "cart" in session and id in session["cart"]:
        session["cart"].remove(id)
        session.modified = True
    return redirect("/cart")

# =====================
# CLEAR CART
# =====================
@app.route("/cart/clear")
def clear_cart():
    session["cart"] = []
    session.modified = True
    return redirect("/cart")

# =====================
# CHECKOUT
# =====================
@app.route("/checkout")
def checkout():
    if "cart" not in session or len(session["cart"]) == 0:
        return redirect("/cart")

    cart_items = []
    total_weight = 0
    total_price = 0

    for pid in session["cart"]:
        item = products_col.find_one({"_id": ObjectId(pid)})
        if item:
            cart_items.append(item)
            total_weight += item.get("berat", 0)
            total_price += item.get("harga", 0)

    return render_template(
        "checkout.html",
        cart_items=cart_items,
        total_weight=total_weight,
        total_price=total_price
    )

# =====================
# SUBMIT ORDER
# =====================
@app.route("/order/submit", methods=["POST"])
def submit_order():
    if "cart" not in session or len(session["cart"]) == 0:
        return redirect("/cart")

    order = {
        "customer_name": request.form.get("customer_name"),
        "customer_phone": request.form.get("customer_phone"),
        "customer_address": request.form.get("customer_address"),
        "items": [],
        "total_price": 0,
        "status": "pending",
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }

    for pid in session["cart"]:
        item = products_col.find_one({"_id": ObjectId(pid)})
        if item:
            order["items"].append({
                "product_id": item["_id"],
                "nama": item["nama"],
                "harga": item["harga"]
            })
            order["total_price"] += item["harga"]

    result = orders_col.insert_one(order)

    session["cart"] = []
    session.modified = True

    return redirect(f"/order/success/{result.inserted_id}")

# =====================
# ORDER SUCCESS
# =====================
@app.route("/order/success/<id>")
def order_success(id):
    order = orders_col.find_one({"_id": ObjectId(id)})
    return render_template("order_success.html", order=order)

# =====================
# PROFILE
# =====================
@app.route("/profile")
def profile():
    # Versi sederhana (tanpa login)
    dummy_user = {
        "nama": "Customer Toko Emas",
        "email": "customer@tokoemas.com"
    }

    stats = {
        "total_orders": orders_col.count_documents({}),
        "processing": orders_col.count_documents({"status": "pending"}),
        "favorites": 0
    }

    return render_template(
        "profile.html",
        user=dummy_user,
        stats=stats
    )

# =====================
# LOGOUT
# =====================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# =====================
# RUN APP
# =====================
if __name__ == "__main__":
    app.run(debug=True)