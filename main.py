
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="MY BUSINESS GLOBAL",
    description="Marketplace mondiale de commerce et de services",
    version="1.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Annonces fictives pour les premiers tests
products = [
    {
        "id": 1,
        "name": "Chaussures classiques homme",
        "category": "Mode",
        "condition": "Neuf",
        "size": "42",
        "city": "Conakry",
        "country": "Guinée",
        "currency": "GNF",
        "price": 350000,
        "seller": "Boutique Alpha"
    },
    {
        "id": 2,
        "name": "Chaussures sport homme",
        "category": "Mode",
        "condition": "Neuf",
        "size": "42",
        "city": "Nzérékoré",
        "country": "Guinée",
        "currency": "GNF",
        "price": 250000,
        "seller": "Boutique Beta"
    },
    {
        "id": 3,
        "name": "Sac à dos",
        "category": "Accessoires",
        "condition": "Neuf",
        "size": "",
        "city": "Conakry",
        "country": "Guinée",
        "currency": "GNF",
        "price": 180000,
        "seller": "Boutique Gamma"
    }
]


@app.get("/")
def accueil():
    return {
        "message": "Bienvenue sur MY BUSINESS GLOBAL !",
        "status": "En développement",
        "version": "1.1.0"
    }


@app.get("/api/v1/health")
def verification():
    return {
        "status": "OK",
        "application": "MY BUSINESS GLOBAL"
    }


@app.get("/api/v1/market/categories")
def categories():
    return {
        "categories": [
            "Tous",
            "Mode",
            "Téléphones",
            "Informatique",
            "Maison",
            "Véhicules",
            "Accessoires",
            "Voyages",
            "Immobilier",
            "Terrains",
            "Services"
        ]
    }


@app.get("/api/v1/market/products")
def rechercher_produits(
    keyword: str = "",
    category: str = "",
    country: str = "",
    currency: str = "",
    city: str = "",
    min_price: int = 0,
    max_price: int = 0,
    size: str = "",
    condition: str = ""
):
    results = products.copy()

    if keyword:
        results = [
            p for p in results
            if keyword.lower() in p["name"].lower()
        ]

    if category and category.lower() != "tous":
        results = [
            p for p in results
            if p["category"].lower() == category.lower()
        ]

    if country:
        results = [
            p for p in results
            if p["country"].lower() == country.lower()
        ]

    if currency:
        results = [
            p for p in results
            if p["currency"].lower() == currency.lower()
        ]

    if city:
        results = [
            p for p in results
            if p["city"].lower() == city.lower()
        ]

    if min_price:
        results = [
            p for p in results
            if p["price"] >= min_price
        ]

    if max_price:
        results = [
            p for p in results
            if p["price"] <= max_price
        ]

    if size:
        results = [
            p for p in results
            if p["size"] == size
        ]

    if condition:
        results = [
            p for p in results
            if p["condition"].lower() == condition.lower()
        ]

    return {
        "total": len(results),
        "products": results
    }
