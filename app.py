from flask import Flask, request, jsonify
from flask_cors import CORS
from db import db
from models import User, Document
import jwt
import datetime
import os
import bcrypt
from zhipuai import ZhipuAI

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///data.db'
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "secret123")

db.init_app(app)

client = ZhipuAI(api_key=os.getenv("API_KEY"))

# 初始化数据库
with app.app_context():
    db.create_all()

# ================= 用户 =================

@app.route("/register", methods=["POST"])
def register():
    data = request.json
    hashed = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt())

    user = User(username=data["username"], password=hashed.decode())
    db.session.add(user)
    db.session.commit()
    return jsonify({"msg": "ok"})


@app.route("/login", methods=["POST"])
def login():
    data = request.json
    user = User.query.filter_by(username=data["username"]).first()

    if not user:
        return jsonify({"msg": "fail"})

    if not bcrypt.checkpw(data["password"].encode(), user.password.encode()):
        return jsonify({"msg": "fail"})

    token = jwt.encode({
        "user_id": user.id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7)
    }, app.config['SECRET_KEY'], algorithm="HS256")

    return jsonify({"token": token})


def get_user_id():
    token = request.headers.get("Authorization")
    data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
    return data["user_id"]

# ================= 文档 =================

@app.route("/docs", methods=["GET"])
def get_docs():
    uid = get_user_id()
    docs = Document.query.filter_by(user_id=uid).all()
    return jsonify([{"id": d.id, "title": d.title} for d in docs])


@app.route("/doc/<int:id>", methods=["GET"])
def get_doc(id):
    d = Document.query.get(id)
    return jsonify({"title": d.title, "content": d.content})


@app.route("/doc", methods=["POST"])
def save_doc():
    uid = get_user_id()
    data = request.json

    if data.get("id"):
        d = Document.query.get(data["id"])
        d.content = data["content"]
        d.updated_at = datetime.datetime.utcnow()
    else:
        d = Document(content=data["content"], user_id=uid)
        db.session.add(d)

    db.session.commit()
    return jsonify({"id": d.id})

# ================= AI =================

@app.route("/light", methods=["POST"])
def light():
    text = request.json.get("text", "")

    prompt = f"续写一句自然的话（不超过12字）：\\n{text[-150:]}"
    res = client.chat.completions.create(
        model="glm-4",
        messages=[{"role": "user", "content": prompt}]
    )

    return jsonify({"result": res.choices[0].message.content})


@app.route("/strong", methods=["POST"])
def strong():
    text = request.json.get("text", "")

    res = client.chat.completions.create(
        model="glm-4",
        messages=[{"role": "user", "content": text}],
        n=3
    )

    return jsonify({
        "result": [c.message.content for c in res.choices]
    })


if __name__ == "__main__":
    app.run()