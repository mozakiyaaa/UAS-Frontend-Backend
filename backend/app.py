from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from pymongo import MongoClient
from bson.objectid import ObjectId
from werkzeug.utils import secure_filename
import os
import time

app = Flask(__name__)
app.secret_key = "rahasia-toko-emas-2024-ganti-ini"

# =====================
# KONFIGURASI UPLOAD
# =====================
BASE_DIR = os.getcwd()
UPLOAD_FOLDER = os.path.join(BASE_DIR, "img")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# =====================
# KONEKSI MONGODB
# =====================
client = MongoClient("mongodb://localhost:27017/")
db = client["toko_emas"]
products_col = db["products"]

# =====================
# SERVE IMAGES
# =====================
@app.route('/img/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

# =====================
# HOME + SEARCH
# =====================
@app.route("/")
def index():
    keyword = request.args.get("q", "").strip()

    if keyword:
        products = list(products_col.find({
            "$or": [
                {"kode": {"$regex": keyword, "$options": "i"}},
                {"nama": {"$regex": keyword, "$options": "i"}},
                {"deskripsi": {"$regex": keyword, "$options": "i"}}
            ]
        }))
    else:
        products = list(products_col.find())

    return render_template("index.html", emas=products)

# =====================
# TAMBAH PRODUK
# =====================
@app.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        filename = ""
        file = request.files.get("gambar")

        if file and file.filename and allowed_file(file.filename):
            original = secure_filename(file.filename)
            name, ext = os.path.splitext(original)
            filename = f"{name}_{int(time.time())}{ext}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        try:
            products_col.insert_one({
                "kode": request.form.get("kode", ""),
                "nama": request.form.get("nama", ""),
                "deskripsi": request.form.get("deskripsi", ""),
                "berat": float(request.form.get("berat", 0)),
                "harga": float(request.form.get("harga", 0)),
                "stok": int(request.form.get("stok", 0)),
                "gambar": filename
            })
            flash("Produk berhasil ditambahkan!", "success")
        except Exception as e:
            flash(f"Gagal menambah: {str(e)}", "danger")

        return redirect(url_for("index"))

    return render_template("add.html")

# =====================
# EDIT PRODUK
# =====================
@app.route("/edit/<id>", methods=["GET", "POST"])
def edit(id):
    emas = products_col.find_one({"_id": ObjectId(id)})
    if not emas:
        flash("Produk tidak ditemukan", "danger")
        return redirect(url_for("index"))

    if request.method == "POST":
        update_data = {
            "kode": request.form.get("kode", ""),
            "nama": request.form.get("nama", ""),
            "deskripsi": request.form.get("deskripsi", ""),
            "berat": float(request.form.get("berat", 0)),
            "harga": float(request.form.get("harga", 0)),
            "stok": int(request.form.get("stok", 0))
        }

        file = request.files.get("gambar")
        if file and file.filename and allowed_file(file.filename):
            old = emas.get("gambar")
            if old:
                old_path = os.path.join(app.config["UPLOAD_FOLDER"], old)
                if os.path.exists(old_path):
                    os.remove(old_path)

            original = secure_filename(file.filename)
            name, ext = os.path.splitext(original)
            filename = f"{name}_{int(time.time())}{ext}"
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            update_data["gambar"] = filename

        products_col.update_one(
            {"_id": ObjectId(id)},
            {"$set": update_data}
        )
        flash("Produk berhasil diupdate!", "success")
        return redirect(url_for("index"))

    return render_template("edit.html", emas=emas)

# =====================
# DELETE PRODUK
# =====================
@app.route("/delete/<id>")
def delete(id):
    product = products_col.find_one({"_id": ObjectId(id)})
    if product:
        file = product.get("gambar")
        if file:
            path = os.path.join(app.config["UPLOAD_FOLDER"], file)
            if os.path.exists(path):
                os.remove(path)

        products_col.delete_one({"_id": ObjectId(id)})
        flash("Produk berhasil dihapus!", "success")
    else:
        flash("Produk tidak ditemukan", "danger")

    return redirect(url_for("index"))

# =====================
# RUN
# =====================
if __name__ == "__main__":
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    app.run(debug=True)