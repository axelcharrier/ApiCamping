from flask import Flask, jsonify, request
from supabase import create_client, Client
from dotenv import load_dotenv
from flask_cors import CORS
import os
import json

load_dotenv()

app = Flask(__name__)
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

CORS(app, origins=["https://camping-gilt.vercel.app/"], supports_credentials=True)

@app.errorhandler(Exception)
def handle_exception(e):
    from flask import Response
    import traceback
    traceback.print_exc()
    response = jsonify({"error": str(e)})
    response.status_code = 500
    response.headers["Access-Control-Allow-Origin"] = "https://camping-gilt.vercel.app/"
    return response

def error(message, code=400):
    return jsonify({"error": message}), code


# ─────────────────────────────────────────────
#  ORDERS
# ─────────────────────────────────────────────

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    try:
        res = supabase.auth.sign_in_with_password({
            "email": data["email"],
            "password": data["password"]
        })
        return jsonify({
            "token": res.session.access_token,
            "user": {
                "id": res.user.id,
                "email": res.user.email,
            }
        })
    except Exception as e:
        return error(str(e), 401)
    
@app.route("/logout", methods=["POST"])
def logout():
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    try:
        supabase.auth.sign_out(token)
        return jsonify({"message": "Déconnecté avec succès"}), 200
    except Exception as e:
        return error(str(e), 500)

@app.route("/orders", methods=["GET"])
def get_orders():
    """Liste toutes les commandes avec leurs articles."""
    status = request.args.get("status")  # ?status=pending|ready
    query = supabase.table("orders").select("*, order_items(*)")

    if status:
        if status not in ("pending", "ready"):
            return error("status doit être 'pending' ou 'ready'")
        query = query.eq("status", status)

    res = query.order("created_at", desc=True).execute()
    return jsonify(res.data), 200


@app.route("/orders/<string:order_id>", methods=["GET"])
def get_order(order_id):
    """Récupère une commande et ses articles par ID."""
    res = (
        supabase.table("orders")
        .select("*, order_items(*)")
        .eq("id", order_id)
        .single()
        .execute()
    )
    if not res.data:
        return error("Commande introuvable", 404)
    return jsonify(res.data), 200


@app.route("/orders", methods=["POST"])
def create_order():
    """
    Crée une commande avec ses articles.
    Body JSON attendu :
    {
        "customer_name": "Jean Dupont",
        "status": "pending",
        "time": "14:30",
        "desired_time": "15:00",   (optionnel)
        "table_number": "5",        (optionnel)
        "items": [
            { "name": "Café", "quantity": 2, "notes": null }
        ]
    }
    """
    data = request.get_json(silent=True)
    if not data:
        return error("Body JSON requis")

    required = ("customer_name", "status", "time")
    for field in required:
        if not data.get(field):
            return error(f"Champ requis manquant : {field}")

    if data["status"] not in ("pending", "ready"):
        return error("status doit être 'pending' ou 'ready'")

    order_payload = {
        "customer_name": data["customer_name"],
        "status": data["status"],
        "time": data["time"],
        "desired_time": data.get("desired_time"),
        "table_number": data.get("table_number"),
    }

    order_res = supabase.table("orders").insert(order_payload).execute()
    if not order_res.data:
        return error("Erreur lors de la création de la commande", 500)

    order = order_res.data[0]

    items = data.get("items", [])
    if items:
        for item in items:
            if not item.get("name") or not item.get("quantity"):
                return error("Chaque article doit avoir 'name' et 'quantity'")

        items_payload = [
            {
                "order_id": order["id"],
                "name": item["name"],
                "quantity": item["quantity"],
                "notes": item.get("notes"),
            }
            for item in items
        ]
        items_res = supabase.table("order_items").insert(items_payload).execute()
        order["order_items"] = items_res.data
    else:
        order["order_items"] = []

    return jsonify(order), 201


@app.route("/orders/<string:order_id>", methods=["PUT"])
def update_order(order_id):
    """
    Met à jour une commande (champs partiels acceptés).
    Body JSON :
    {
        "status": "ready",
        "desired_time": "16:00",
        ...
    }
    """
    data = request.get_json(silent=True)
    if not data:
        return error("Body JSON requis")

    allowed = {"customer_name", "status", "time", "desired_time", "table_number"}
    payload = {k: v for k, v in data.items() if k in allowed}

    if not payload:
        return error("Aucun champ modifiable fourni")

    if "status" in payload and payload["status"] not in ("pending", "ready"):
        return error("status doit être 'pending' ou 'ready'")

    res = (
        supabase.table("orders")
        .update(payload)
        .eq("id", order_id)
        .execute()
    )
    if not res.data:
        return error("Commande introuvable", 404)
    return jsonify(res.data[0]), 200


@app.route("/orders/<string:order_id>", methods=["DELETE"])
def delete_order(order_id):
    """Supprime une commande (et ses articles via ON DELETE CASCADE)."""
    res = supabase.table("orders").delete().eq("id", order_id).execute()
    if not res.data:
        return error("Commande introuvable", 404)
    return jsonify({"message": "Commande supprimée", "id": order_id}), 200


# ─────────────────────────────────────────────
#  ORDER ITEMS
# ─────────────────────────────────────────────

@app.route("/orders/<string:order_id>/items", methods=["GET"])
def get_order_items(order_id):
    """Liste tous les articles d'une commande."""
    res = (
        supabase.table("order_items")
        .select("*")
        .eq("order_id", order_id)
        .execute()
    )
    return jsonify(res.data), 200


@app.route("/orders/<string:order_id>/items", methods=["POST"])
def add_order_item(order_id):
    """
    Ajoute un article à une commande existante.
    Body JSON :
    { "name": "Café", "quantity": 2, "notes": "sans sucre" }
    """
    data = request.get_json(silent=True)
    if not data:
        return error("Body JSON requis")

    if not data.get("name") or not data.get("quantity"):
        return error("Champs requis : 'name' et 'quantity'")

    # Vérifier que la commande existe
    order_check = (
        supabase.table("orders").select("id").eq("id", order_id).single().execute()
    )
    if not order_check.data:
        return error("Commande introuvable", 404)

    payload = {
        "order_id": order_id,
        "name": data["name"],
        "quantity": data["quantity"],
        "notes": data.get("notes"),
    }
    res = supabase.table("order_items").insert(payload).execute()
    return jsonify(res.data[0]), 201


@app.route("/items/<string:item_id>", methods=["PUT"])
def update_order_item(item_id):
    """
    Met à jour un article.
    Body JSON :
    { "name": "Thé", "quantity": 1, "notes": "avec lait" }
    """
    data = request.get_json(silent=True)
    if not data:
        return error("Body JSON requis")

    allowed = {"name", "quantity", "notes"}
    payload = {k: v for k, v in data.items() if k in allowed}

    if not payload:
        return error("Aucun champ modifiable fourni")

    res = supabase.table("order_items").update(payload).eq("id", item_id).execute()
    if not res.data:
        return error("Article introuvable", 404)
    return jsonify(res.data[0]), 200


@app.route("/items/<string:item_id>", methods=["DELETE"])
def delete_order_item(item_id):
    """Supprime un article d'une commande."""
    res = supabase.table("order_items").delete().eq("id", item_id).execute()
    if not res.data:
        return error("Article introuvable", 404)
    return jsonify({"message": "Article supprimé", "id": item_id}), 200


# ─────────────────────────────────────────────

# ─────────────────────────────────────────────
#  DOCUMENTATION — Scalar UI
#  Ajoute ces imports en haut de app.py :
#    import json
#    from flask import send_from_directory
# ─────────────────────────────────────────────

@app.route("/openapi.json", methods=["GET"])
def openapi_spec():
    with open("openapi.json", "r") as f:
        spec = json.load(f)
    response = jsonify(spec)
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


@app.route("/docs", methods=["GET"])
def scalar_docs():
    """Interface Scalar pour tester l'API."""
    return """<!doctype html>
<html>
  <head>
    <title>Orders API — Docs</title>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
  </head>
  <body>
    <script
      id="api-reference"
      data-url="/openapi.json"
      data-configuration='{"theme":"purple"}'
    ></script>
    <script src="https://cdn.jsdelivr.net/npm/@scalar/api-reference"></script>
  </body>
</html>"""


if __name__ == "__main__":
    app.run(debug=True, port=5001)
