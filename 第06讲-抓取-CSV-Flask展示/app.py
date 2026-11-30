# -*- coding: utf-8 -*-
"""app.py — Flask 读取 items.csv，渲染列表（书名/价格/星级/链接）+ 搜索过滤。"""
import csv

from flask import Flask, render_template, request

app = Flask(__name__)


def load_items():
    with open("items.csv", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    items = load_items()
    if q:
        low = q.lower()
        items = [it for it in items if low in it["title"].lower()]
    return render_template("index.html", items=items, q=q, total=len(items))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
