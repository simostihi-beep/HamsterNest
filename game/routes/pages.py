"""HTML page routes."""

from flask import Blueprint, render_template

bp = Blueprint("pages", __name__)


@bp.get("/")
def home():
    return render_template("home.html", page="home")


@bp.get("/hamsters")
def hamsters():
    return render_template("hamsters.html", page="hamsters")


@bp.get("/cage")
def cage():
    return render_template("cage.html", page="cage")


@bp.get("/shop")
def shop():
    return render_template("shop.html", page="shop")
