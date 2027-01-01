
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import sqlite3
import json
from datetime import datetime, timezone
from fastapi.staticfiles import StaticFiles
import os
import urllib.request
import urllib.parse
import urllib.error
from supabase import create_client
import uuid
import html as html_lib
from pathlib import Path
from fastapi import Form, UploadFile, File, Request
from fastapi import Body
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from pywebpush import webpush, WebPushException
app = FastAPI(
    title="MY BUSINESS GLOBAL",
    description="Marketplace mondiale de commerce et de services",
    version="1.1.0"
)
ADMIN_USER_ID = os.getenv("ADMIN_USER_ID", "")


def verifier_admin(request: Request):
    user_id = request.session.get("user_id")

    return (
        bool(ADMIN_USER_ID)
        and bool(user_id)
        and str(user_id) == str(ADMIN_USER_ID)
    )
    
LANGUES = {
    "fr": "Français",
    "en": "English",
    "ar": "العربية",
    "es": "Español",
    "pt": "Português",
    "de": "Deutsch",
    "zh": "中文",
    "it": "Italiano",
    "sw": "Kiswahili",
    "ha": "Hausa",
    "yo": "Yorùbá",
    "ff": "Fulfulde",
    "wo": "Wolof",
    "bm": "Bamanankan",
    "kri": "Krio"
}


def obtenir_langue(request: Request):
    langue = request.session.get("langue", "fr")

    if langue not in LANGUES:
        langue = "fr"

    return langue
LANGUES_TRADUCTION = [
    "fr", "en", "ar", "es", "pt",
    "de", "zh", "it", "sw", "ha",
    "yo", "ff", "wo", "bm", "kri"
]

def traduire_texte(texte, langue_source, langue_cible):
    if not texte or langue_source == langue_cible:
        return texte

    if langue_source not in LANGUES_TRADUCTION:
        return texte

    if langue_cible not in LANGUES_TRADUCTION:
        return texte

    try:
        parametres = urllib.parse.urlencode({
            "q": texte,
            "langpair": f"{langue_source}|{langue_cible}",
            "de": "postinokei888@gmail.com"
        })

        url = (
            "https://api.mymemory.translated.net/get?"
            + parametres
        )

        requete = urllib.request.Request(
            url,
            headers={
                "User-Agent": "MY-BUSINESS-GLOBAL"
            }
        )

        with urllib.request.urlopen(
            requete, timeout=15
        ) as reponse:
            donnees = json.loads(
                reponse.read().decode("utf-8")
            )

        if donnees.get("responseStatus") == 200:
            traduction = donnees.get(
                "responseData", {}
            ).get("translatedText", "")

            if traduction:
                return traduction

        print(
            "Réponse MyMemory :",
            donnees.get("responseStatus"),
            donnees.get("responseDetails")
        )

    except urllib.error.HTTPError as erreur:
        print(
            "Erreur HTTP traduction :",
            erreur.code
        )

    except Exception as erreur:
        print(
            "Erreur traduction :",
            repr(erreur)
        )

    return texte

def obtenir_traduction_produit(
    produit_id, texte, langue_source, langue_cible
):
    if not texte or langue_source == langue_cible:
        return texte

    try:
        cache = supabase.table(
            "product_translations"
        ).select(
            "translated_description"
        ).eq(
            "product_id", str(produit_id)
        ).eq(
            "target_language", langue_cible
        ).execute()

        if cache.data:
            return cache.data[0]["translated_description"]

    except Exception as erreur:
        print("Erreur lecture cache traduction :", repr(erreur))

    traduction = traduire_texte(
        texte, langue_source, langue_cible
    )

    if traduction and traduction != texte:
        try:
            supabase.table(
                "product_translations"
            ).upsert({
                "product_id": str(produit_id),
                "source_language": langue_source,
                "target_language": langue_cible,
                "translated_description": traduction
            }).execute()

        except Exception as erreur:
            print("Erreur sauvegarde traduction :", repr(erreur))

    return traduction


@app.get("/changer-langue/{langue}")
def changer_langue(langue: str, request: Request):
    if langue not in LANGUES:
        langue = "fr"

    request.session["langue"] = langue

    retour = request.headers.get("referer", "/")

    return RedirectResponse(retour, status_code=303)

app.mount("/static", StaticFiles(directory="static"), name="static")
def envoyer_notification_push(utilisateur_id: str, titre: str, message: str):
    try:
        resultat = supabase.table("push_subscriptions").select(
            "subscription"
        ).eq("user_id", utilisateur_id).execute()

        if not resultat.data:
            return

        for ligne in resultat.data:
            abonnement = ligne.get("subscription")

            if not abonnement:
                continue

            try:
                webpush(
                    subscription_info=abonnement,
                    data=json.dumps({
                        "title": titre,
                        "body": message,
                        "url": "/messagerie"
                    }),
                    vapid_private_key=os.environ["VAPID_PRIVATE_KEY"],
                    vapid_claims={
                        "sub": os.environ["VAPID_SUBJECT"]
                    }
                )

            except WebPushException as erreur:
                print("Erreur notification push :", erreur)

    except Exception as erreur:
        print("Erreur lecture abonnement :", erreur)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("SESSION_SECRET_KEY", "cle-temporaire-a-remplacer"),
    same_site="lax",
    https_only=True
)
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_SECRET_KEY = os.environ.get("SUPABASE_SECRET_KEY")
print("SUPABASE SECRET KEY PRESENT:", bool(SUPABASE_SECRET_KEY))
print("SUPABASE SECRET KEY PREFIX:", SUPABASE_SECRET_KEY[:10] if SUPABASE_SECRET_KEY else "ABSENTE")

supabase = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)

client_profil = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)



DATABASE = "my_business.db"



@app.get("/inscription", response_class=HTMLResponse)
def inscription(request: Request):
    langue = obtenir_langue(request)

    
    cles_textes = [
        "titre", "nom", "nom_placeholder", "email",
        "email_placeholder", "mot_de_passe",
        "mot_de_passe_placeholder", "question", "choix",
        "acheteur", "vendeur", "immobilier", "voyage",
        "services", "autre", "bouton"
    ]

    traductions_inscription = {
        "fr": [
            "Créer un compte MY BUSINESS",
            "Nom complet", "Nom complet",
            "Adresse email", "Adresse email",
            "Mot de passe", "Mot de passe",
            "Comment souhaitez-vous utiliser MY BUSINESS ?",
            "Vous pouvez choisir plusieurs activités.",
            "Acheter des produits et services",
            "Vendre des produits / gérer une boutique",
            "Vendre ou louer des maisons et parcelles",
            "Agent de voyage", "Proposer des services",
            "Autre activité", "Créer mon compte"
        ],
        "en": [
            "Create a MY BUSINESS account",
            "Full name", "Full name",
            "Email address", "Email address",
            "Password", "Password",
            "How would you like to use MY BUSINESS?",
            "You can choose several activities.",
            "Buy products and services",
            "Sell products / manage a shop",
            "Sell or rent houses and land",
            "Travel agent", "Offer services",
            "Other activity", "Create my account"
        ],
        "es": [
            "Crear una cuenta de MY BUSINESS",
            "Nombre completo", "Nombre completo",
            "Correo electrónico", "Correo electrónico",
            "Contraseña", "Contraseña",
            "¿Cómo desea utilizar MY BUSINESS?",
            "Puede elegir varias actividades.",
            "Comprar productos y servicios",
            "Vender productos / gestionar una tienda",
            "Vender o alquilar casas y terrenos",
            "Agente de viajes", "Ofrecer servicios",
            "Otra actividad", "Crear mi cuenta"
        ],
        "de": [
            "Ein MY BUSINESS-Konto erstellen",
            "Vollständiger Name", "Vollständiger Name",
            "E-Mail-Adresse", "E-Mail-Adresse",
            "Passwort", "Passwort",
            "Wie möchten Sie MY BUSINESS nutzen?",
            "Sie können mehrere Aktivitäten auswählen.",
            "Produkte und Dienstleistungen kaufen",
            "Produkte verkaufen / ein Geschäft verwalten",
            "Häuser und Grundstücke verkaufen oder vermieten",
            "Reisevermittler", "Dienstleistungen anbieten",
            "Andere Aktivität", "Mein Konto erstellen"
        ],
        "it": [
            "Crea un account MY BUSINESS",
            "Nome completo", "Nome completo",
            "Indirizzo email", "Indirizzo email",
            "Password", "Password",
            "Come desideri utilizzare MY BUSINESS?",
            "Puoi scegliere più attività.",
            "Acquistare prodotti e servizi",
            "Vendere prodotti / gestire un negozio",
            "Vendere o affittare case e terreni",
            "Agente di viaggio", "Offrire servizi",
            "Altra attività", "Crea il mio account"
        ],
        "pt": [
            "Criar uma conta MY BUSINESS",
            "Nome completo", "Nome completo",
            "Endereço de email", "Endereço de email",
            "Palavra-passe", "Palavra-passe",
            "Como deseja utilizar o MY BUSINESS?",
            "Pode escolher várias atividades.",
            "Comprar produtos e serviços",
            "Vender produtos / gerir uma loja",
            "Vender ou alugar casas e terrenos",
            "Agente de viagens", "Oferecer serviços",
            "Outra atividade", "Criar a minha conta"
        ],
        "zh": [
            "创建 MY BUSINESS 账户",
            "全名", "全名",
            "电子邮箱", "电子邮箱",
            "密码", "密码",
            "您想如何使用 MY BUSINESS？",
            "您可以选择多项活动。",
            "购买产品和服务",
            "销售产品 / 管理商店",
            "出售或出租房屋和土地",
            "旅行代理", "提供服务",
            "其他活动", "创建我的账户"
        ],
        "ar": [
            "إنشاء حساب MY BUSINESS",
            "الاسم الكامل", "الاسم الكامل",
            "البريد الإلكتروني", "البريد الإلكتروني",
            "كلمة المرور", "كلمة المرور",
            "كيف تريد استخدام MY BUSINESS؟",
            "يمكنك اختيار عدة أنشطة.",
            "شراء المنتجات والخدمات",
            "بيع المنتجات / إدارة متجر",
            "بيع أو تأجير المنازل والأراضي",
            "وكيل سفر", "تقديم الخدمات",
            "نشاط آخر", "إنشاء حسابي"
        ],
        "sw": [
            "Fungua akaunti ya MY BUSINESS",
            "Jina kamili", "Jina kamili",
            "Barua pepe", "Barua pepe",
            "Nenosiri", "Nenosiri",
            "Ungependa kutumia MY BUSINESS vipi?",
            "Unaweza kuchagua shughuli kadhaa.",
            "Nunua bidhaa na huduma",
            "Uza bidhaa / simamia duka",
            "Uza au kodisha nyumba na viwanja",
            "Wakala wa usafiri", "Toa huduma",
            "Shughuli nyingine", "Fungua akaunti yangu"
        ],
        "ha": [
            "Ƙirƙiri asusun MY BUSINESS",
            "Cikakken suna", "Cikakken suna",
            "Adireshin imel", "Adireshin imel",
            "Kalmar sirri", "Kalmar sirri",
            "Yaya kake son amfani da MY BUSINESS?",
            "Za ka iya zaɓar ayyuka da yawa.",
            "Siyan kaya da ayyuka",
            "Sayar da kaya / gudanar da shago",
            "Sayarwa ko hayar gidaje da filaye",
            "Wakilin tafiye-tafiye", "Bayar da ayyuka",
            "Wani aiki", "Ƙirƙiri asusuna"
        ],
        "yo": [
            "Ṣẹ̀dá àkọọ́lẹ̀ MY BUSINESS",
            "Orúkọ kíkún", "Orúkọ kíkún",
            "Àdírẹ́sì ímeèlì", "Àdírẹ́sì ímeèlì",
            "Ọ̀rọ̀ aṣínà", "Ọ̀rọ̀ aṣínà",
            "Báwo ni o ṣe fẹ́ lo MY BUSINESS?",
            "O lè yan ọ̀pọ̀lọpọ̀ iṣẹ́.",
            "Ra ọjà àti iṣẹ́",
            "Ta ọjà / ṣàkóso ilé ìtajà",
            "Ta tàbí yá ilé àti ilẹ̀",
            "Aṣojú ìrìnàjò", "Pèsè iṣẹ́",
            "Iṣẹ́ mìíràn", "Ṣẹ̀dá àkọọ́lẹ̀ mi"
        ],
        "ff": [
            "Sosde konte MY BUSINESS",
            "Innde timmunde", "Innde timmunde",
            "Ñiiɓirde email", "Ñiiɓirde email",
            "Finnde", "Finnde",
            "Hol no mbiy-ɗaa huutoraade MY BUSINESS?",
            "A waawi suɓaade golle keewɗe.",
            "Soode jawdi e carwe",
            "Yeeyde jawdi / reende suudu yeeyirdu",
            "Yeeyde walla rentinde cuuɗi e leeso",
            "Jannginoowo jahaangal", "Hokku carwe",
            "Golle goɗɗe", "Sosde konte am"
        ],
        "wo": [
            "Sos konto MY BUSINESS",
            "Tur wu mat", "Tur wu mat",
            "Adres email", "Adres email",
            "Baatu sirri", "Baatu sirri",
            "Naka nga bëgg a jëfandikoo MY BUSINESS?",
            "Mën nga tànn ay liggéey yu bari.",
            "Jënd jumtukaay ak serwiis",
            "Jaay jumtukaay / saytu butig",
            "Jaay walla nangu kër ak suuf",
            "Agentu tukki", "Jox serwiis",
            "Liggéey bu beneen", "Sos sama konto"
        ],
        "bm": [
            "MY BUSINESS ka jatebɔ daminɛ",
            "Tɔgɔ dafalen", "Tɔgɔ dafalen",
            "Email adrɛsi", "Email adrɛsi",
            "Sɛgɛsɛgɛlan", "Sɛgɛsɛgɛlan",
            "I b'a fɛ ka MY BUSINESS kɛ cogo di?",
            "I bɛ se ka baara caman sugandi.",
            "Wari sara fɛn ni baara san",
            "Fɛn feere / butik ɲɛnabɔ",
            "So ni dugukolo feere walima lɔ",
            "Tukɛli agent", "Baara di",
            "Baara wɛrɛ", "N ka jatebɔ daminɛ"
        ],
        "kri": [
            "Mek wan MY BUSINESS akawnt",
            "Ful nem", "Ful nem",
            "Email adres", "Email adres",
            "Paswod", "Paswod",
            "Aw yu wan yuz MY BUSINESS fɔ?",
            "Yu kin chuz plenti aktiviti.",
            "Bay prodɔkt ɛn sɛrvis",
            "Sɛl prodɔkt / manej wan shop",
            "Sɛl ɔ rɛnt os ɛn lɛn",
            "Trɛvul ejɛnt", "Ofr sɛrvis",
            "Nɔda aktiviti", "Mek mi akawnt"
        ]
    }

    textes = dict(zip(
        cles_textes,
        traductions_inscription.get(
            langue, traductions_inscription["fr"]
        )
    ))


    return HTMLResponse("""
    <h1>__TITRE__</h1>

    <form action="/inscription" method="post">

        <label>__NOM__</label>
        <input type="text" name="nom" placeholder="__NOM_PLACEHOLDER__" required>

        <label>__EMAIL__</label>
        <input type="email" name="email" placeholder="__EMAIL_PLACEHOLDER__" required>

        <label>__MOT_DE_PASSE__</label>
        <input type="password" name="mot_de_passe" placeholder="__MOT_DE_PASSE_PLACEHOLDER__" required>

        <h3>__QUESTION__</h3>
        <p>__CHOIX__</p>

        <label><input type="checkbox" name="activites" value="Acheteur"> __ACHETEUR__</label><br>

        <label><input type="checkbox" name="activites" value="Vendeur de produits"> __VENDEUR__</label><br>

        <label><input type="checkbox" name="activites" value="Immobilier"> __IMMOBILIER__</label><br>

        <label><input type="checkbox" name="activites" value="Agent de voyage"> __VOYAGE__</label><br>

        <label><input type="checkbox" name="activites" value="Prestataire de services"> __SERVICES__</label><br>

        <label><input type="checkbox" name="activites" value="Autre"> __AUTRE__</label><br><br>

        <button type="submit">__BOUTON__</button>
    </form>
    """.replace("__TITRE__", textes["titre"]).replace(
        "__NOM__", textes["nom"]
    ).replace(
        "__NOM_PLACEHOLDER__", textes["nom_placeholder"]
    ).replace(
        "__EMAIL__", textes["email"]
    ).replace(
        "__EMAIL_PLACEHOLDER__", textes["email_placeholder"]
    ).replace(
        "__MOT_DE_PASSE__", textes["mot_de_passe"]
    ).replace(
        "__MOT_DE_PASSE_PLACEHOLDER__", textes["mot_de_passe_placeholder"]
    ).replace(
        "__QUESTION__", textes["question"]
    ).replace(
        "__CHOIX__", textes["choix"]
    ).replace(
        "__ACHETEUR__", textes["acheteur"]
    ).replace(
        "__VENDEUR__", textes["vendeur"]
    ).replace(
        "__IMMOBILIER__", textes["immobilier"]
    ).replace(
        "__VOYAGE__", textes["voyage"]
    ).replace(
        "__SERVICES__", textes["services"]
    ).replace(
        "__AUTRE__", textes["autre"]
    ).replace(
        "__BOUTON__", textes["bouton"]
    ))





@app.post("/inscription", response_class=HTMLResponse)
def creer_compte(
    request: Request,
    nom: str = Form(...),
    email: str = Form(...),
    mot_de_passe: str = Form(...),
    activites: list[str] = Form(default=[])
):
    langue = obtenir_langue(request)

    messages = {
        "fr": ("Compte créé ! Vérifie ton email pour confirmer ton inscription.",
               "Erreur lors de l'inscription : "),
        "en": ("Account created! Check your email to confirm your registration.",
               "Registration error: "),
        "es": ("¡Cuenta creada! Revisa tu correo electrónico para confirmar tu registro.",
               "Error durante el registro: "),
        "de": ("Konto erstellt! Überprüfe deine E-Mail, um deine Registrierung zu bestätigen.",
               "Fehler bei der Registrierung: "),
        "it": ("Account creato! Controlla la tua email per confermare la registrazione.",
               "Errore durante la registrazione: "),
        "pt": ("Conta criada! Verifique seu email para confirmar seu cadastro.",
               "Erro durante o cadastro: "),
        "zh": ("账户已创建！请检查您的电子邮件以确认注册。",
               "注册时出错："),
        "ar": ("تم إنشاء الحساب! تحقق من بريدك الإلكتروني لتأكيد التسجيل.",
               "حدث خطأ أثناء التسجيل: "),
        "sw": ("Akaunti imeundwa! Angalia barua pepe yako ili kuthibitisha usajili.",
               "Hitilafu wakati wa kujisajili: "),
        "ha": ("An ƙirƙiri asusu! Duba imel ɗinka don tabbatar da rajista.",
               "Kuskure yayin rajista: "),
        "yo": ("A ti ṣẹ̀dá àkọọ́lẹ̀! Ṣàyẹ̀wò ímeèlì rẹ láti jẹ́rìí ìforúkọsílẹ̀.",
               "Àṣìṣe nígbà ìforúkọsílẹ̀: "),
        "ff": ("Konte sosaaɓii! Ƴeewto email maa ngam tabbitinde winnditagol maa.",
               "Juumre e winnditagol: "),
        "wo": ("Konto bi sos na! Seetal sa email ngir dëggal sa bindu.",
               "Njumte ci bindu: "),
        "bm": ("Jatebɔ daminɛna! I ka email lajɛ walasa ka i ka sɛbɛnni dafa.",
               "Fili kɛra sɛbɛnni kɔnɔ: "),
        "kri": ("Akawnt don! Chɛk yu email fɔ konfɔm yu rɛjistreshɔn.",
                "Ɛrɔ na rɛjistreshɔn: ")
    }

    message = messages.get(langue, messages["fr"])

    try:
        supabase.auth.sign_up({
            "email": email,
            "password": mot_de_passe,
            "options": {
                "data": {
                    "nom": nom,
                    "activites": activites
                }
            }
        })

        return HTMLResponse(message[0])

    except Exception as e:
        erreur = html_lib.escape(str(e))
        return HTMLResponse(
            message[1] + erreur,
            status_code=400
        )




@app.get("/connexion", response_class=HTMLResponse)
def page_connexion(request: Request):
    langue = obtenir_langue(request)

    traductions = {
        "fr": [
            "Connexion MY BUSINESS", "Adresse email",
            "Mot de passe", "Se connecter"
        ],
        "en": [
            "MY BUSINESS Login", "Email address",
            "Password", "Log in"
        ],
        "es": [
            "Iniciar sesión en MY BUSINESS", "Correo electrónico",
            "Contraseña", "Iniciar sesión"
        ],
        "de": [
            "MY BUSINESS Anmeldung", "E-Mail-Adresse",
            "Passwort", "Anmelden"
        ],
        "it": [
            "Accesso a MY BUSINESS", "Indirizzo email",
            "Password", "Accedi"
        ],
        "pt": [
            "Entrar no MY BUSINESS", "Endereço de email",
            "Palavra-passe", "Entrar"
        ],
        "zh": [
            "登录 MY BUSINESS", "电子邮箱",
            "密码", "登录"
        ],
        "ar": [
            "تسجيل الدخول إلى MY BUSINESS", "البريد الإلكتروني",
            "كلمة المرور", "تسجيل الدخول"
        ],
        "sw": [
            "Ingia kwenye MY BUSINESS", "Barua pepe",
            "Nenosiri", "Ingia"
        ],
        "ha": [
            "Shiga MY BUSINESS", "Adireshin imel",
            "Kalmar sirri", "Shiga"
        ],
        "yo": [
            "Wọlé sí MY BUSINESS", "Àdírẹ́sì ímeèlì",
            "Ọ̀rọ̀ aṣínà", "Wọlé"
        ],
        "ff": [
            "Naato e MY BUSINESS", "Ñiiɓirde email",
            "Finnde", "Naato"
        ],
        "wo": [
            "Duggu ci MY BUSINESS", "Adres email",
            "Baatu sirri", "Duggu"
        ],
        "bm": [
            "Don MY BUSINESS kɔnɔ", "Email adrɛsi",
            "Sɛgɛsɛgɛlan", "Don"
        ],
        "kri": [
            "Lɔgin na MY BUSINESS", "Email adres",
            "Paswod", "Lɔgin"
        ]
    }

    textes = traductions.get(langue, traductions["fr"])

    titre, email, mot_de_passe, bouton = textes

    return HTMLResponse("""
    <h1>__TITRE__</h1>
    <form action="/connexion" method="post">
        <input type="email" name="email" placeholder="__EMAIL__" required>
        <input type="password" name="mot_de_passe" placeholder="__MOT_DE_PASSE__" required>
        <button type="submit">__BOUTON__</button>
    </form>
    """.replace("__TITRE__", titre).replace(
        "__EMAIL__", email
    ).replace(
        "__MOT_DE_PASSE__", mot_de_passe
    ).replace(
        "__BOUTON__", bouton
    ))




@app.post("/connexion", response_class=HTMLResponse)
def connecter_utilisateur(
    request: Request,
    email: str = Form(...),
    mot_de_passe: str = Form(...)
):
    langue = obtenir_langue(request)

    messages = {
        "fr": (
            "Connexion réussie ! Bienvenue sur MY BUSINESS.",
            "Email ou mot de passe incorrect."
        ),
        "en": (
            "Login successful! Welcome to MY BUSINESS.",
            "Incorrect email or password."
        ),
        "es": (
            "¡Inicio de sesión exitoso! Bienvenido a MY BUSINESS.",
            "Correo electrónico o contraseña incorrectos."
        ),
        "de": (
            "Anmeldung erfolgreich! Willkommen bei MY BUSINESS.",
            "E-Mail oder Passwort falsch."
        ),
        "it": (
            "Accesso riuscito! Benvenuto su MY BUSINESS.",
            "Email o password non corretti."
        ),
        "pt": (
            "Login realizado com sucesso! Bem-vindo ao MY BUSINESS.",
            "Email ou palavra-passe incorretos."
        ),
        "zh": (
            "登录成功！欢迎使用 MY BUSINESS。",
            "电子邮箱或密码不正确。"
        ),
        "ar": (
            "تم تسجيل الدخول بنجاح! مرحبًا بك في MY BUSINESS.",
            "البريد الإلكتروني أو كلمة المرور غير صحيحة."
        ),
        "sw": (
            "Umeingia kwa mafanikio! Karibu MY BUSINESS.",
            "Barua pepe au nenosiri si sahihi."
        ),
        "ha": (
            "An shiga cikin nasara! Barka da zuwa MY BUSINESS.",
            "Adireshin imel ko kalmar sirri ba daidai ba ce."
        ),
        "yo": (
            "O ti wọlé dáadáa! Káàbọ̀ sí MY BUSINESS.",
            "Àdírẹ́sì ímeèlì tàbí ọ̀rọ̀ aṣínà kò tọ́."
        ),
        "ff": (
            "Naato e jam! A jaɓɓaama e MY BUSINESS.",
            "Email walla finnde ndee moƴƴaani."
        ),
        "wo": (
            "Duggu nañu la! Dalal ak jàmm ci MY BUSINESS.",
            "Adres email walla baatu sirri bi baaxul."
        ),
        "bm": (
            "I don MY BUSINESS kɔnɔ ka ɲɛ!",
            "Email walima sɛgɛsɛgɛlan tɛ ɲɛ."
        ),
        "kri": (
            "Yu don lɔgin! Wɛlkɔm na MY BUSINESS.",
            "Email ɔ paswod nɔ gɔd."
        )
    }

    traduction = messages.get(langue, messages["fr"])

    try:
        client_auth = create_client(
            SUPABASE_URL,
            SUPABASE_SECRET_KEY
        )

        resultat = client_auth.auth.sign_in_with_password({
            "email": email,
            "password": mot_de_passe
        })

        request.session["user_id"] = str(resultat.user.id)
        request.session["user_email"] = email
        request.session["user_nom"] = (
            resultat.user.user_metadata or {}
        ).get("nom", "")
        request.session["user_activites"] = (
            resultat.user.user_metadata or {}
        ).get("activites", [])

        return HTMLResponse(
            f"<h2>{html_lib.escape(traduction[0])}</h2>"
        )

    except Exception:
        return HTMLResponse(
            html_lib.escape(traduction[1]),
            status_code=401
        )

      
@app.get("/mon-compte", response_class=HTMLResponse)
def mon_compte(request: Request):
    
    langue = obtenir_langue(request)

    traductions_compte = {
        "fr": {
            "lang": "fr", "titre": "Mon compte",
            "photo": "Ma photo de profil",
            "ajouter_photo": "Ajouter ma photo",
            "informations": "Mes informations",
            "nom": "Nom", "email": "Email",
            "pays": "Pays", "telephone": "Téléphone",
            "activites": "Mes activités sur MY BUSINESS",
            "modifier": "Modifier mon profil",
            "nom_complet": "Nom complet",
            "numero": "Numéro de téléphone",
            "choix": "Vous pouvez choisir plusieurs activités.",
            "enregistrer": "Enregistrer les modifications",
            "deconnexion": "Se déconnecter",
            "verifie": "Vendeur vérifié",
            "non_verifie": "Vérification vendeur non approuvée",
            "administration": "Administration MY BUSINESS",
            "panneau": "Accéder au panneau administrateur",
            "connexion": "Tu dois te connecter.",
            "se_connecter": "Se connecter",
            "non_renseigne": "Non renseigné",
            "acheteur": "Acheteur",
            "vendeur": "Vendeur de produits",
            "immobilier": "Immobilier",
            "voyage": "Agent de voyage",
            "services": "Prestataire de services",
            "autre": "Autre"
        },
        "en": {
            "lang": "en", "titre": "My account",
            "photo": "My profile photo",
            "ajouter_photo": "Add my photo",
            "informations": "My information",
            "nom": "Name", "email": "Email",
            "pays": "Country", "telephone": "Phone",
            "activites": "My activities on MY BUSINESS",
            "modifier": "Edit my profile",
            "nom_complet": "Full name",
            "numero": "Phone number",
            "choix": "You can choose several activities.",
            "enregistrer": "Save changes",
            "deconnexion": "Log out",
            "verifie": "Verified seller",
            "non_verifie": "Seller verification not approved",
            "administration": "MY BUSINESS Administration",
            "panneau": "Access the admin panel",
            "connexion": "You must log in.",
            "se_connecter": "Log in",
            "non_renseigne": "Not provided",
            "acheteur": "Buyer",
            "vendeur": "Product seller",
            "immobilier": "Real estate",
            "voyage": "Travel agent",
            "services": "Service provider",
            "autre": "Other"
        },
        "es": {
            "lang": "es", "titre": "Mi cuenta",
            "photo": "Mi foto de perfil",
            "ajouter_photo": "Añadir mi foto",
            "informations": "Mi información",
            "nom": "Nombre", "email": "Correo electrónico",
            "pays": "País", "telephone": "Teléfono",
            "activites": "Mis actividades en MY BUSINESS",
            "modifier": "Editar mi perfil",
            "nom_complet": "Nombre completo",
            "numero": "Número de teléfono",
            "choix": "Puede elegir varias actividades.",
            "enregistrer": "Guardar cambios",
            "deconnexion": "Cerrar sesión",
            "verifie": "Vendedor verificado",
            "non_verifie": "Verificación del vendedor no aprobada",
            "administration": "Administración de MY BUSINESS",
            "panneau": "Acceder al panel de administración",
            "connexion": "Debes iniciar sesión.",
            "se_connecter": "Iniciar sesión",
            "non_renseigne": "No indicado",
            "acheteur": "Comprador",
            "vendeur": "Vendedor de productos",
            "immobilier": "Inmobiliaria",
            "voyage": "Agente de viajes",
            "services": "Proveedor de servicios",
            "autre": "Otro"
        },
        "de": {
            "lang": "de", "titre": "Mein Konto",
            "photo": "Mein Profilbild",
            "ajouter_photo": "Mein Foto hinzufügen",
            "informations": "Meine Informationen",
            "nom": "Name", "email": "E-Mail",
            "pays": "Land", "telephone": "Telefon",
            "activites": "Meine Aktivitäten bei MY BUSINESS",
            "modifier": "Mein Profil bearbeiten",
            "nom_complet": "Vollständiger Name",
            "numero": "Telefonnummer",
            "choix": "Sie können mehrere Aktivitäten auswählen.",
            "enregistrer": "Änderungen speichern",
            "deconnexion": "Abmelden",
            "verifie": "Verifizierter Verkäufer",
            "non_verifie": "Verkäuferverifizierung nicht genehmigt",
            "administration": "MY BUSINESS Verwaltung",
            "panneau": "Zum Admin-Bereich",
            "connexion": "Sie müssen sich anmelden.",
            "se_connecter": "Anmelden",
            "non_renseigne": "Nicht angegeben",
            "acheteur": "Käufer",
            "vendeur": "Produktverkäufer",
            "immobilier": "Immobilien",
            "voyage": "Reisevermittler",
            "services": "Dienstleister",
            "autre": "Andere"
        },
        "it": {
            "lang": "it", "titre": "Il mio account",
            "photo": "La mia foto profilo",
            "ajouter_photo": "Aggiungi la mia foto",
            "informations": "Le mie informazioni",
            "nom": "Nome", "email": "Email",
            "pays": "Paese", "telephone": "Telefono",
            "activites": "Le mie attività su MY BUSINESS",
            "modifier": "Modifica il mio profilo",
            "nom_complet": "Nome completo",
            "numero": "Numero di telefono",
            "choix": "Puoi scegliere più attività.",
            "enregistrer": "Salva modifiche",
            "deconnexion": "Esci",
            "verifie": "Venditore verificato",
            "non_verifie": "Verifica del venditore non approvata",
            "administration": "Amministrazione MY BUSINESS",
            "panneau": "Accedi al pannello amministratore",
            "connexion": "Devi accedere.",
            "se_connecter": "Accedi",
            "non_renseigne": "Non specificato",
            "acheteur": "Acquirente",
            "vendeur": "Venditore di prodotti",
            "immobilier": "Immobiliare",
            "voyage": "Agente di viaggio",
            "services": "Fornitore di servizi",
            "autre": "Altro"
        },
        "pt": {
            "lang": "pt", "titre": "Minha conta",
            "photo": "Minha foto de perfil",
            "ajouter_photo": "Adicionar minha foto",
            "informations": "Minhas informações",
            "nom": "Nome", "email": "Email",
            "pays": "País", "telephone": "Telefone",
            "activites": "Minhas atividades no MY BUSINESS",
            "modifier": "Editar meu perfil",
            "nom_complet": "Nome completo",
            "numero": "Número de telefone",
            "choix": "Pode escolher várias atividades.",
            "enregistrer": "Guardar alterações",
            "deconnexion": "Terminar sessão",
            "verifie": "Vendedor verificado",
            "non_verifie": "Verificação do vendedor não aprovada",
            "administration": "Administração MY BUSINESS",
            "panneau": "Aceder ao painel de administração",
            "connexion": "Você precisa entrar.",
            "se_connecter": "Entrar",
            "non_renseigne": "Não informado",
            "acheteur": "Comprador",
            "vendeur": "Vendedor de produtos",
            "immobilier": "Imobiliário",
            "voyage": "Agente de viagens",
            "services": "Prestador de serviços",
            "autre": "Outro"
        },
        "zh": {
            "lang": "zh", "titre": "我的账户",
            "photo": "我的头像",
            "ajouter_photo": "添加我的照片",
            "informations": "我的信息",
            "nom": "姓名", "email": "电子邮箱",
            "pays": "国家", "telephone": "电话",
            "activites": "我在 MY BUSINESS 的活动",
            "modifier": "编辑我的个人资料",
            "nom_complet": "全名",
            "numero": "电话号码",
            "choix": "您可以选择多项活动。",
            "enregistrer": "保存更改",
            "deconnexion": "退出登录",
            "verifie": "已验证卖家",
            "non_verifie": "卖家验证尚未通过",
            "administration": "MY BUSINESS 管理",
            "panneau": "进入管理员面板",
            "connexion": "您必须先登录。",
            "se_connecter": "登录",
            "non_renseigne": "未填写",
            "acheteur": "买家",
            "vendeur": "产品卖家",
            "immobilier": "房地产",
            "voyage": "旅行代理",
            "services": "服务提供者",
            "autre": "其他"
        },
        "ar": {
            "lang": "ar", "titre": "حسابي",
            "photo": "صورتي الشخصية",
            "ajouter_photo": "إضافة صورتي",
            "informations": "معلوماتي",
            "nom": "الاسم", "email": "البريد الإلكتروني",
            "pays": "البلد", "telephone": "الهاتف",
            "activites": "أنشطتي على MY BUSINESS",
            "modifier": "تعديل ملفي الشخصي",
            "nom_complet": "الاسم الكامل",
            "numero": "رقم الهاتف",
            "choix": "يمكنك اختيار عدة أنشطة.",
            "enregistrer": "حفظ التغييرات",
            "deconnexion": "تسجيل الخروج",
            "verifie": "بائع موثّق",
            "non_verifie": "لم تتم الموافقة على التحقق من البائع",
            "administration": "إدارة MY BUSINESS",
            "panneau": "الدخول إلى لوحة الإدارة",
            "connexion": "يجب تسجيل الدخول.",
            "se_connecter": "تسجيل الدخول",
            "non_renseigne": "غير محدد",
            "acheteur": "مشتري",
            "vendeur": "بائع منتجات",
            "immobilier": "عقارات",
            "voyage": "وكيل سفر",
            "services": "مقدم خدمات",
            "autre": "أخرى"
        },
        "sw": {
            "lang": "sw", "titre": "Akaunti yangu",
            "photo": "Picha yangu ya wasifu",
            "ajouter_photo": "Ongeza picha yangu",
            "informations": "Taarifa zangu",
            "nom": "Jina", "email": "Barua pepe",
            "pays": "Nchi", "telephone": "Simu",
            "activites": "Shughuli zangu kwenye MY BUSINESS",
            "modifier": "Hariri wasifu wangu",
            "nom_complet": "Jina kamili",
            "numero": "Nambari ya simu",
            "choix": "Unaweza kuchagua shughuli kadhaa.",
            "enregistrer": "Hifadhi mabadiliko",
            "deconnexion": "Ondoka",
            "verifie": "Muuzaji amethibitishwa",
            "non_verifie": "Uthibitishaji wa muuzaji haujaidhinishwa",
            "administration": "Usimamizi wa MY BUSINESS",
            "panneau": "Fungua paneli ya msimamizi",
            "connexion": "Lazima uingie.",
            "se_connecter": "Ingia",
            "non_renseigne": "Haijawekwa",
            "acheteur": "Mnunuzi",
            "vendeur": "Muuzaji wa bidhaa",
            "immobilier": "Mali isiyohamishika",
            "voyage": "Wakala wa usafiri",
            "services": "Mtoa huduma",
            "autre": "Nyingine"
        },
        "ha": {
            "lang": "ha", "titre": "Asusuna",
            "photo": "Hoton bayanin martaba na",
            "ajouter_photo": "Ƙara hotona",
            "informations": "Bayanaina",
            "nom": "Suna", "email": "Imel",
            "pays": "Ƙasa", "telephone": "Waya",
            "activites": "Ayyukana a MY BUSINESS",
            "modifier": "Gyara bayanin martabata",
            "nom_complet": "Cikakken suna",
            "numero": "Lambar waya",
            "choix": "Za ka iya zaɓar ayyuka da yawa.",
            "enregistrer": "Ajiye canje-canje",
            "deconnexion": "Fita",
            "verifie": "An tabbatar da mai sayarwa",
            "non_verifie": "Ba a amince da tantance mai sayarwa ba",
            "administration": "Gudanar da MY BUSINESS",
            "panneau": "Buɗe sashen gudanarwa",
            "connexion": "Dole ne ka shiga.",
            "se_connecter": "Shiga",
            "non_renseigne": "Ba a bayar ba",
            "acheteur": "Mai saya",
            "vendeur": "Mai sayar da kaya",
            "immobilier": "Gidaje da filaye",
            "voyage": "Wakilin tafiye-tafiye",
            "services": "Mai ba da sabis",
            "autre": "Wani"
        },
        "yo": {
            "lang": "yo", "titre": "Àkọọ́lẹ̀ mi",
            "photo": "Fọ́tò àwòrán mi",
            "ajouter_photo": "Fi fọ́tò mi kún",
            "informations": "Ìwífún mi",
            "nom": "Orúkọ", "email": "Ímeèlì",
            "pays": "Orílẹ̀-èdè", "telephone": "Fóònù",
            "activites": "Àwọn iṣẹ́ mi lórí MY BUSINESS",
            "modifier": "Ṣàtúnṣe àkọọ́lẹ̀ mi",
            "nom_complet": "Orúkọ kíkún",
            "numero": "Nọ́mbà fóònù",
            "choix": "O lè yan ọ̀pọ̀lọpọ̀ iṣẹ́.",
            "enregistrer": "Fi àwọn àyípadà pamọ́",
            "deconnexion": "Jáde",
            "verifie": "Olùtajà tí a fìdí rẹ̀ múlẹ̀",
            "non_verifie": "A kò tíì fọwọ́ sí ìjẹ́rìí olùtajà",
            "administration": "Ìṣàkóso MY BUSINESS",
            "panneau": "Wọlé sí pánẹ́ẹ̀lì alákóso",
            "connexion": "O gbọ́dọ̀ wọlé.",
            "se_connecter": "Wọlé",
            "non_renseigne": "A kò sọ",
            "acheteur": "Olùrà",
            "vendeur": "Olùtajà ọjà",
            "immobilier": "Ilé àti ilẹ̀",
            "voyage": "Aṣojú ìrìnàjò",
            "services": "Olùpèsè iṣẹ́",
            "autre": "Mìíràn"
        },
        "ff": {
            "lang": "ff", "titre": "Konte am",
            "photo": "Natal am",
            "ajouter_photo": "Ɓeydu natal am",
            "informations": "Kumpital am",
            "nom": "Innde", "email": "Email",
            "pays": "Leydi", "telephone": "Telefon",
            "activites": "Golle am e MY BUSINESS",
            "modifier": "Waylu profil am",
            "nom_complet": "Innde timmunde",
            "numero": "Tonngoode telefon",
            "choix": "A waawi suɓaade golle keewɗe.",
            "enregistrer": "Danndu bayle ɗee",
            "deconnexion": "Yaltu",
            "verifie": "Yeeyɗo ƴeewtaama",
            "non_verifie": "Ƴeewtagol yeeyɗo jaɓaaka",
            "administration": "Yuɓɓinde MY BUSINESS",
            "panneau": "Naato e bannge jiiloowo",
            "connexion": "Aɗa foti naatde.",
            "se_connecter": "Naato",
            "non_renseigne": "Hollitaaka",
            "acheteur": "Soodotooɗo",
            "vendeur": "Yeeyɗo jawdi",
            "immobilier": "Cuuɗi e leeso",
            "voyage": "Jannginoowo jahaangal",
            "services": "Hokkuɗo carwe",
            "autre": "Goɗɗum"
        },
        "wo": {
            "lang": "wo", "titre": "Sama konto",
            "photo": "Sama nataal profil",
            "ajouter_photo": "Yokk sama nataal",
            "informations": "Sama xibaar",
            "nom": "Tur", "email": "Email",
            "pays": "Réew", "telephone": "Telefon",
            "activites": "Sama liggéey ci MY BUSINESS",
            "modifier": "Soppi sama profil",
            "nom_complet": "Tur wu mat",
            "numero": "Nimero telefon",
            "choix": "Mën nga tànn ay liggéey yu bari.",
            "enregistrer": "Denc soppi yi",
            "deconnexion": "Génn",
            "verifie": "Jaaykat bu ñu seet",
            "non_verifie": "Ñu nanguwul seetlu jaaykat bi",
            "administration": "Saytu MY BUSINESS",
            "panneau": "Duggu ci pano admin",
            "connexion": "War nga duggu.",
            "se_connecter": "Duggu",
            "non_renseigne": "Tëralewul",
            "acheteur": "Jëndkat",
            "vendeur": "Jaaykat jumtukaay",
            "immobilier": "Kër ak suuf",
            "voyage": "Agentu tukki",
            "services": "Joxkat serwiis",
            "autre": "Beneen"
        },
        "bm": {
            "lang": "bm", "titre": "N ka jatebɔ",
            "photo": "N ka profil nata",
            "ajouter_photo": "N ka nata fara",
            "informations": "N ka kunnafoniw",
            "nom": "Tɔgɔ", "email": "Email",
            "pays": "Jamana", "telephone": "Telefɔni",
            "activites": "N ka baara MY BUSINESS kɔnɔ",
            "modifier": "N ka profil yɛlɛma",
            "nom_complet": "Tɔgɔ dafalen",
            "numero": "Telefɔni nimɔrɔ",
            "choix": "I bɛ se ka baara caman sugandi.",
            "enregistrer": "Yɛlɛma dɔn",
            "deconnexion": "Bɔ",
            "verifie": "Feerebaa sɛgɛsɛgɛra",
            "non_verifie": "Feerebaa sɛgɛsɛgɛ ma dafa",
            "administration": "MY BUSINESS ɲɛnabɔ",
            "panneau": "Don ɲɛnabɔ baarakɛyɔrɔ la",
            "connexion": "I ka don.",
            "se_connecter": "Don",
            "non_renseigne": "Ma sɛbɛn",
            "acheteur": "Sanbaa",
            "vendeur": "Feerebaa",
            "immobilier": "So ni dugukolo",
            "voyage": "Tukɛli agent",
            "services": "Baara di",
            "autre": "Wɛrɛ"
        },
        "kri": {
            "lang": "kri", "titre": "Mi akawnt",
            "photo": "Mi profail foto",
            "ajouter_photo": "Add mi foto",
            "informations": "Mi infɔmeshɔn",
            "nom": "Nem", "email": "Email",
            "pays": "Kɔntri", "telephone": "Fɔn",
            "activites": "Mi aktiviti dɛn na MY BUSINESS",
            "modifier": "Ɛdit mi profail",
            "nom_complet": "Ful nem",
            "numero": "Fɔn nɔmba",
            "choix": "Yu kin chuz plenti aktiviti.",
            "enregistrer": "Sev chenj dɛn",
            "deconnexion": "Lɔgɔt",
            "verifie": "Vɛrifaid sɛla",
            "non_verifie": "Dɛn nɔ aproov sɛla vɛrifikeshɔn",
            "administration": "MY BUSINESS Administréshɔn",
            "panneau": "Gɔ insaid admin panɛl",
            "connexion": "Yu fɔ lɔgin.",
            "se_connecter": "Lɔgin",
            "non_renseigne": "Nɔ gi",
            "acheteur": "Bayɛ",
            "vendeur": "Prodɔkt sɛla",
            "immobilier": "Os ɛn lɛn",
            "voyage": "Trɛvul ejɛnt",
            "services": "Sɛrvis provayda",
            "autre": "Nɔda"
        }
    }

    textes = traductions_compte.get(
        langue, traductions_compte["fr"]
    )

    
    user_id = request.session.get("user_id")
    email = request.session.get("user_email")
    nom = request.session.get("user_nom")
    activites = request.session.get("user_activites") or []

    if not isinstance(activites, list):
        activites = []

    
    correspondance_activites = {
        "Acheteur": "acheteur",
        "Vendeur de produits": "vendeur",
        "Immobilier": "immobilier",
        "Agent de voyage": "voyage",
        "Prestataire de services": "services",
        "Autre": "autre"
    }

    activites_html = ", ".join(
        html_lib.escape(
            textes.get(
                correspondance_activites.get(a, ""),
                str(a)
            )
        )
        for a in activites
    ) if activites else textes["non_renseigne"]

    options_activites = list(correspondance_activites.keys())

    cases_activites_html = ""

    for activite in options_activites:
        coche = "checked" if activite in activites else ""
        libelle = textes[
            correspondance_activites[activite]
        ]

        cases_activites_html += (
            f'<label><input type="checkbox" name="activites" '
            f'value="{html_lib.escape(activite, quote=True)}" '
            f'{coche}> {html_lib.escape(libelle)}</label><br>'
        )


    if not user_id:
        return HTMLResponse(
            f"<h2>{html_lib.escape(textes['connexion'])}</h2>"
            f"<a href='/connexion'>{html_lib.escape(textes['se_connecter'])}</a>",
            status_code=401
        )


    resultat = supabase.table("profiles").select("*").eq(
        "id", user_id
    ).execute()

    profil = resultat.data[0] if resultat.data else {}

    pays = html_lib.escape(str(profil.get("country") or ""))
    telephone = html_lib.escape(str(profil.get("phone") or ""))
    avatar_url = html_lib.escape(str(profil.get("avatar_url") or ""))
    avatar_html = (
        f'<img src="{avatar_url}" style="width:75px;height:75px;border-radius:50%;object-fit:cover;">'
        if avatar_url else "👤"
    )

    vendeur_verifie = bool(profil.get("seller_verified"))

    statut_verification_html = (
        '<p style="color:#16803c;font-weight:bold;">'
        f'✓ {html_lib.escape(textes["verifie"])}</p>'
        if vendeur_verifie
        else
        '<p style="color:#b7791f;font-weight:bold;">'
        f'{html_lib.escape(textes["non_verifie"])}</p>'
    )

    admin_html = ""

    if verifier_admin(request):
        admin_html = f"""
        <div class="card">
            <h2>{html_lib.escape(textes['administration'])}</h2>
            <a href="/admin">
                {html_lib.escape(textes['panneau'])}
            </a>
        </div>
        """
    
    return HTMLResponse(
        f"""
        <!DOCTYPE html>
        <html lang="{textes['lang']}">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{textes['titre']} - MY BUSINESS</title>
            <style>
                body {{
                    margin: 0;
                    padding: 20px;
                    font-family: Arial, sans-serif;
                    background: #f2f5f9;
                    color: #172033;
                }}
                .container {{
                    max-width: 600px;
                    margin: 30px auto;
                }}
                .header {{
                    background: #102b50;
                    color: white;
                    padding: 25px;
                    border-radius: 16px;
                    text-align: center;
                }}
                .card {{
                    background: white;
                    padding: 22px;
                    margin-top: 18px;
                    border-radius: 16px;
                    box-shadow: 0 3px 15px rgba(0,0,0,0.06);
                }}
                .avatar {{
                    width: 75px;
                    height: 75px;
                    margin: 0 auto 12px;
                    border-radius: 50%;
                    background: #e5edfa;
                    color: #102b50;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 32px;
                }}
                input {{
                    width: 100%;
                    box-sizing: border-box;
                    padding: 14px;
                    margin: 8px 0 15px;
                    border: 1px solid #d5dce5;
                    border-radius: 9px;
                    font-size: 16px;
                }}
                button {{
                    width: 100%;
                    padding: 14px;
                    border: none;
                    border-radius: 9px;
                    background: #1456a0;
                    color: white;
                    font-size: 16px;
                    font-weight: bold;
                    cursor: pointer;
                }}
                .logout {{
                    background: #b42318;
                }}
                .info {{
                    color: #657184;
                    margin-bottom: 18px;
                    overflow-wrap: anywhere;
                }}
            </style>
        </head>
        <body dir="{'rtl' if langue == 'ar' else 'ltr'}">
            <div class="container">
                <div class="header">
                    <div class="avatar">{avatar_html}</div>
                    <h1>{textes['titre']}</h1>
                    <p>MY BUSINESS GLOBAL</p>
                </div>
                <div class="card">
    <h2>{textes['photo']}</h2>
    <form action="/profil/photo" method="post" enctype="multipart/form-data">
        <input type="file" name="photo" accept="image/jpeg,image/png,image/webp" required>
        <button type="submit">{textes['ajouter_photo']}</button>
    </form>
</div>

                <div class="card">
                    <h2>{textes['informations']}</h2>
                    {statut_verification_html}
                    <p><strong>{textes['nom']} :</strong></p>
                    <p class="info">{html_lib.escape(str(nom or textes['non_renseigne']))}</p>

                    <p><strong>{textes['email']} :</strong></p>
                    <p class="info">{html_lib.escape(str(email or ''))}</p>

                    <p><strong>{textes['pays']} :</strong></p>
                    <p class="info">{pays or html_lib.escape(textes['non_renseigne'])}</p>

                    <p><strong>{textes['telephone']} :</strong></p>
                    <p class="info">{telephone or html_lib.escape(textes['non_renseigne'])}</p>
                    <p><strong>{textes['activites']} :</strong></p>
                    <p class="info">{activites_html}</p>
                </div>

                <div class="card">
                    <h2>{textes['modifier']}</h2>
                    
<form action="/profil/modifier" method="post">
    <label>{textes['nom_complet']}</label>
    <input type="text" name="nom_complet"
           value="{html_lib.escape(str(nom or ''))}" required>

    <label>{textes['pays']}</label>
    <input type="text" name="pays"
           value="{html_lib.escape(str(pays or ''), quote=True)}" required>

    <label>{textes['numero']}</label>
    <input type="tel" name="telephone"
           value="{html_lib.escape(str(telephone or ''), quote=True)}" required>
           <h3>{textes['activites']}</h3>
<p>{textes['choix']}</p>
{cases_activites_html}
<br>

    <button type="submit">{textes['enregistrer']}</button>
</form>

                </div>
                {admin_html}

                <div class="card">
                    <form action="/deconnexion" method="post">
                        <button class="logout" type="submit">
    {textes['deconnexion']}
</button>
                    </form>
                </div>
            </div>
        </body>
        </html>
        """
    )
    
@app.get("/verification-vendeur", response_class=HTMLResponse)
def page_verification_vendeur(request: Request):

    if not request.session.get("user_id"):
        return RedirectResponse(
            url="/connexion",
            status_code=303
        )

    return HTMLResponse("""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>MY BUSINESS TRUST</title>
    </head>
    <body style="font-family:Arial;background:#f2f5f9;padding:20px;">

        <div style="max-width:550px;margin:auto;background:white;
                    padding:22px;border-radius:15px;">

            <h1>MY BUSINESS TRUST</h1>

            <h2>Vérification du vendeur</h2>

            <p>
                Faites vérifier votre identité pour renforcer
                la confiance des acheteurs.
            </p>

            <form action="/verification-vendeur"
                  method="post"
                  enctype="multipart/form-data">

                <label>Type de compte</label>

                <select name="verification_type" required
                        style="width:100%;padding:12px;margin:10px 0;">
                    <option value="">Choisir</option>
                    <option value="individual">Particulier</option>
                    <option value="business">Entreprise</option>
                </select>

                <label>Nom de l'entreprise (si applicable)</label>

                <input type="text" name="business_name"
                       placeholder="Nom de l'entreprise"
                       style="width:100%;padding:12px;margin:10px 0;">

                <label>Document justificatif</label>

                <input type="file" name="document"
                       accept=".jpg,.jpeg,.png,.webp,.pdf"
                       required
                       style="width:100%;padding:12px;margin:10px 0;">

                <p style="font-size:13px;color:#666;">
                    Formats acceptés : JPG, PNG, WEBP et PDF.
                    Taille maximale : 10 Mo.
                </p>

                <button type="submit"
                        style="width:100%;padding:14px;
                               background:#1456a0;color:white;
                               border:0;border-radius:8px;">
                    Envoyer ma demande
                </button>

            </form>

            <p><a href="/mon-compte">Retour à mon profil</a></p>

        </div>
    </body>
    </html>
    """)
    
@app.post("/verification-vendeur", response_class=HTMLResponse)
async def enregistrer_verification_vendeur(
    request: Request,
    verification_type: str = Form(...),
    business_name: str = Form(""),
    document: UploadFile = File(...)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    if verification_type not in ["individual", "business"]:
        return HTMLResponse("Type de compte invalide.", status_code=400)

    if verification_type == "business" and not business_name.strip():
        return HTMLResponse("Le nom de l'entreprise est obligatoire.", status_code=400)

    types_autorises = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "application/pdf": ".pdf"
    }

    content_type = document.content_type or ""

    if content_type not in types_autorises:
        return HTMLResponse("Format de document non autorisé.", status_code=400)

    contenu = await document.read()

    if not contenu or len(contenu) > 10 * 1024 * 1024:
        return HTMLResponse("Document vide ou supérieur à 10 Mo.", status_code=400)

    chemin = None

    try:
        deja = supabase.table(
            "seller_verification_requests"
        ).select("id").eq(
            "user_id", user_id
        ).eq(
            "status", "pending"
        ).execute()

        if deja.data:
            return HTMLResponse(
                "Tu as déjà une demande en attente de traitement.",
                status_code=409
            )

        nom_fichier = str(uuid.uuid4()) + types_autorises[content_type]
        chemin = f"{user_id}/{nom_fichier}"

        supabase.storage.from_(
            "seller-verification-documents"
        ).upload(
            chemin,
            contenu,
            file_options={"content-type": content_type}
        )

        supabase.table(
            "seller_verification_requests"
        ).insert({
            "user_id": user_id,
            "verification_type": verification_type,
            "business_name": business_name.strip() or None,
            "status": "pending",
            "document_path": chemin
        }).execute()

        return HTMLResponse("""
            <h2>Demande envoyée avec succès !</h2>
            <p>Ton dossier est en attente de vérification.</p>
            <a href="/mon-compte">Retour à mon profil</a>
        """)

    except Exception as erreur:
        print("Erreur vérification vendeur :", repr(erreur))

        if chemin:
            try:
                supabase.storage.from_(
                    "seller-verification-documents"
                ).remove([chemin])
            except Exception as erreur_suppression:
                print("Erreur suppression document :", repr(erreur_suppression))

        return HTMLResponse(
            "Impossible d'enregistrer la demande. Réessaie plus tard.",
            status_code=500
        )


@app.get("/admin", response_class=HTMLResponse)
def panneau_admin(request: Request):

    if not verifier_admin(request):
        return HTMLResponse(
            "<h2>Accès interdit</h2>",
            status_code=403
        )

    try:
        resultat = supabase.table(
            "seller_verification_requests"
        ).select(
            "id,user_id,verification_type,business_name,status,document_path,submitted_at"
        ).order(
            "submitted_at",
            desc=True
        ).execute()

        demandes = resultat.data or []

    except Exception as erreur:
        print("Erreur panneau admin :", repr(erreur))
        return HTMLResponse(
            "<h2>Erreur lors du chargement des demandes.</h2>",
            status_code=500
        )

    demandes_html = ""

    for demande in demandes:

        document_html = "<p>Aucun document disponible.</p>"

        chemin = demande.get("document_path")

        if chemin:
            try:
                resultat_url = supabase.storage.from_(
                    "seller-verification-documents"
                ).create_signed_url(
                    chemin,
                    300
                )

                donnees_url = (
                    getattr(resultat_url, "data", None)
                    or resultat_url
                )

                if isinstance(donnees_url, dict):
                    url_document = (
                        donnees_url.get("signedURL")
                        or donnees_url.get("signedUrl")
                        or ""
                    )
                else:
                    url_document = ""

                if url_document:
                    url_securisee = html_lib.escape(
                        str(url_document),
                        quote=True
                    )

                    document_html = f"""
                    <a href="{url_securisee}"
                       target="_blank"
                       rel="noopener noreferrer">
                       Consulter le document sécurisé
                    </a>
                    """
                else:
                    document_html = "<p>Lien temporaire indisponible.</p>"

            except Exception as erreur:
                print("Erreur document privé :", repr(erreur))
                document_html = "<p>Document momentanément inaccessible.</p>"

        
        demande_id_html = html_lib.escape(
            str(demande.get("id") or ""),
            quote=True
        )

        demandes_html += f"""
        <div style="background:white;padding:18px;
                    margin:15px 0;border-radius:12px;">

            <h3>Demande de vérification</h3>

            <p><strong>Utilisateur :</strong>
            {html_lib.escape(str(demande.get('user_id') or ''))}</p>

            <p><strong>Type :</strong>
            {html_lib.escape(str(demande.get('verification_type') or ''))}</p>

            <p><strong>Entreprise :</strong>
            {html_lib.escape(str(demande.get('business_name') or 'Non renseignée'))}</p>

            <p><strong>Statut :</strong>
            {html_lib.escape(str(demande.get('status') or ''))}</p>

            <p><strong>Date :</strong>
            {html_lib.escape(str(demande.get('submitted_at') or ''))}</p>

            <p><strong>Document justificatif :</strong></p>
            {document_html}

            <hr>

            {(
                f'''
                <form action="/admin/verification/{demande_id_html}"
                      method="post">

                    <input type="hidden" name="decision"
                           value="approved">

                    <button type="submit"
                            style="background:green;color:white;
                                   padding:12px;border:0;border-radius:8px;">
                        Approuver le vendeur
                    </button>
                </form>

                <form action="/admin/verification/{demande_id_html}"
                      method="post">

                    <input type="hidden" name="decision"
                           value="rejected">

                    <textarea name="rejection_reason"
                              placeholder="Motif du refus"
                              required
                              style="width:100%;padding:10px;
                                     margin-top:12px;"></textarea>

                    <button type="submit"
                            style="background:#b42318;color:white;
                                   padding:12px;border:0;border-radius:8px;">
                        Refuser le dossier
                    </button>
                </form>
                '''
                if demande.get("status") == "pending"
                else "<p>Cette demande a déjà été traitée.</p>"
            )}

        </div>
        """


    if not demandes:
        demandes_html = """
        <p>Aucune demande de vérification pour le moment.</p>
        """

    return HTMLResponse(f"""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Administration MY BUSINESS</title>
    </head>

    <body style="font-family:Arial;background:#f2f5f9;padding:20px;">

        <h1>Administration MY BUSINESS</h1>

        <h2>Demandes de vérification des vendeurs</h2>

        {demandes_html}

        <a href="/mon-compte">Retour à mon profil</a>

    </body>
    </html>
    """)
    
@app.post("/admin/verification/{demande_id}")
def traiter_verification(
    demande_id: str,
    request: Request,
    decision: str = Form(...),
    rejection_reason: str = Form("")
):
    if not verifier_admin(request):
        return HTMLResponse(
            "Accès interdit.",
            status_code=403
        )

    if decision not in ["approved", "rejected"]:
        return HTMLResponse(
            "Décision invalide.",
            status_code=400
        )

    motif = rejection_reason.strip()

    if decision == "rejected" and not motif:
        return HTMLResponse(
            "Le motif du refus est obligatoire.",
            status_code=400
        )

    try:
        verification = supabase.table(
            "seller_verification_requests"
        ).select("id,user_id").eq(
            "id", demande_id
        ).eq(
            "status", "pending"
        ).execute()

        if not verification.data:
            return HTMLResponse(
                "Demande introuvable ou déjà traitée.",
                status_code=404
            )

        mise_a_jour = {
            "status": decision,
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "reviewed_by": request.session.get("user_id"),
            "rejection_reason": motif if decision == "rejected" else None
        }

        resultat = supabase.table(
            "seller_verification_requests"
        ).update(
            mise_a_jour
        ).eq(
            "id", demande_id
        ).eq(
            "status", "pending"
        ).select("id").execute()

        if not resultat.data:
            return HTMLResponse(
                "Cette demande a déjà été traitée.",
                status_code=409
            )
        if decision == "approved":
            supabase.table("profiles").update({
                "seller_verified": True,
                "seller_verified_at": datetime.now(timezone.utc).isoformat()
            }).eq(
                "id", verification.data[0]["user_id"]
            ).execute()

        return RedirectResponse(
            url="/admin",
            status_code=303
        )

    except Exception as erreur:
        print("Erreur décision vérification :", repr(erreur))
        return HTMLResponse(
            "Erreur pendant le traitement de la demande.",
            status_code=500
        )







@app.post("/deconnexion")
def deconnexion(request: Request):
    request.session.clear()
    return RedirectResponse(
        url="/connexion",
        status_code=303
    )


@app.post("/profil/modifier", response_class=HTMLResponse)
def modifier_profil(
    request: Request,
    nom_complet: str = Form(...),
    pays: str = Form(...),
    telephone: str = Form(...),
    activites: list[str] = Form(default=[])
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)
    activites_autorisees = [
        "Acheteur",
        "Vendeur de produits",
        "Immobilier",
        "Agent de voyage",
        "Prestataire de services",
        "Autre"
    ]

    if any(a not in activites_autorisees for a in activites):
        return HTMLResponse(
            "Activité non autorisée.",
            status_code=400
        )

    activites = list(dict.fromkeys(activites))

    try:
        client_profil.table("profiles").upsert({
            "id": user_id,
            "full_name": nom_complet,
            "country": pays,
            "phone": telephone
        }).execute()

        client_profil.auth.admin.update_user_by_id(
            user_id,
            {
                "user_metadata": {
                    "nom": nom_complet,
                    "activites": activites
                }
            }
        )

        request.session["user_nom"] = nom_complet
        request.session["user_activites"] = activites

        return RedirectResponse("/mon-compte", status_code=303)

    except Exception as e:
        print("ERREUR PROFIL :", repr(e))
        return HTMLResponse(
            f"Erreur profil : {html_lib.escape(str(e))}",
            status_code=400
        )


        
@app.post("/profil/photo")
async def ajouter_photo_profil(
    request: Request,
    photo: UploadFile = File(...)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        types_autorises = [
            "image/jpeg",
            "image/png",
            "image/webp"
        ]

        if photo.content_type not in types_autorises:
            return HTMLResponse(
                "Format accepté : JPG, PNG ou WEBP.",
                status_code=400
            )

        contenu_photo = await photo.read()

        if not contenu_photo or len(contenu_photo) > 5 * 1024 * 1024:
            return HTMLResponse(
                "La photo ne doit pas dépasser 5 Mo.",
                status_code=400
            )

        extensions = {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp"
        }

        filename = str(uuid.uuid4()) + extensions[photo.content_type]

        client_profil.storage.from_("profilephotos").upload(
            filename,
            contenu_photo,
            file_options={"content-type": photo.content_type}
        )

        photo_url = client_profil.storage.from_(
            "profilephotos"
        ).get_public_url(filename)

        client_profil.table("profiles").update({
            "avatar_url": photo_url
        }).eq("id", user_id).execute()

        return RedirectResponse("/mon-compte", status_code=303)

    except Exception as e:
        print("ERREUR PHOTO PROFIL :", repr(e))
        return HTMLResponse(
            f"Erreur photo : {html_lib.escape(str(e))}",
            status_code=400
        )
        
@app.get("/vendeur/{vendeur_id}", response_class=HTMLResponse)
def profil_public_vendeur(vendeur_id: str, request: Request):
    langue = obtenir_langue(request)
    traductions_vendeur = {
        "fr": {
            "vendeur": "Vendeur",
            "verifie": "✓ Vendeur vérifié",
            "annonces": "Les annonces du vendeur",
            "aucune": "Aucune annonce publiée.",
            "voir": "Voir l'annonce",
            "retour": "Retour au marché",
"introuvable": "Vendeur introuvable.",
"erreur": "Impossible de charger le profil du vendeur."
        },
        "en": {
            "vendeur": "Seller",
            "verifie": "✓ Verified seller",
            "annonces": "Seller's listings",
            "aucune": "No listings published.",
            "voir": "View listing",
            "retour": "Back to marketplace",
"introuvable": "Seller not found.",
"erreur": "Unable to load seller profile."
        },
        "es": {
            "vendeur": "Vendedor",
            "verifie": "✓ Vendedor verificado",
            "annonces": "Anuncios del vendedor",
            "aucune": "No hay anuncios publicados.",
            "voir": "Ver anuncio",
            "retour": "Volver al mercado",
"introuvable": "Vendedor no encontrado.",
"erreur": "No se pudo cargar el perfil del vendedor."
        },
        "de": {
            "vendeur": "Verkäufer",
            "verifie": "✓ Verifizierter Verkäufer",
            "annonces": "Angebote des Verkäufers",
            "aucune": "Keine Angebote veröffentlicht.",
            "voir": "Angebot ansehen",
            "introuvable": "Verkäufer nicht gefunden.",
"erreur": "Das Verkäuferprofil konnte nicht geladen werden."
        },
        "it": {
            "vendeur": "Venditore",
            "verifie": "✓ Venditore verificato",
            "annonces": "Annunci del venditore",
            "aucune": "Nessun annuncio pubblicato.",
            "voir": "Visualizza annuncio",
            "introuvable": "Venditore non trovato.",
"erreur": "Impossibile caricare il profilo del venditore."
        },
        "pt": {
            "vendeur": "Vendedor",
            "verifie": "✓ Vendedor verificado",
            "annonces": "Anúncios do vendedor",
            "aucune": "Nenhum anúncio publicado.",
            "voir": "Ver anúncio",
            "introuvable": "Vendedor não encontrado.",
"erreur": "Não foi possível carregar o perfil do vendedor."
        },
        "zh": {
            "vendeur": "卖家",
            "verifie": "✓ 已认证卖家",
            "annonces": "卖家的商品",
            "aucune": "暂无发布的商品。",
            "voir": "查看商品",
            "introuvable": "未找到卖家。",
"erreur": "无法加载卖家资料。"
        },
        "ar": {
            "vendeur": "البائع",
            "verifie": "✓ بائع موثّق",
            "annonces": "إعلانات البائع",
            "aucune": "لا توجد إعلانات منشورة.",
            "voir": "عرض الإعلان",
            "introuvable": "لم يتم العثور على البائع.",
"erreur": "تعذر تحميل ملف البائع."
        },
        "sw": {
            "vendeur": "Muuzaji",
            "verifie": "✓ Muuzaji aliyethibitishwa",
            "annonces": "Matangazo ya muuzaji",
            "aucune": "Hakuna matangazo yaliyochapishwa.",
            "voir": "Tazama tangazo",
            "introuvable": "Muuzaji hakupatikana.",
"erreur": "Imeshindwa kupakia wasifu wa muuzaji."
        },
        "ha": {
            "vendeur": "Mai sayarwa",
            "verifie": "✓ Tabbataccen mai sayarwa",
            "annonces": "Tallace-tallacen mai sayarwa",
            "aucune": "Babu tallace-tallace.",
            "voir": "Duba talla",
            "introuvable": "Ba a sami mai sayarwa ba.",
"erreur": "An kasa buɗe bayanan mai sayarwa."
        },
        "yo": {
            "vendeur": "Olùtajà",
            "verifie": "✓ Olùtajà tí a fìdí rẹ̀ múlẹ̀",
            "annonces": "Àwọn ọjà olùtajà",
            "aucune": "Kò sí ọjà tí a tẹ̀ jáde.",
            "voir": "Wo ọjà",
            "introuvable": "A kò rí olùtajà náà.",
"erreur": "A kò lè ṣí àkọọlẹ olùtajà náà."
        },
        "ff": {
            "vendeur": "Jannginoowo",
            "verifie": "✓ Jannginoowo ƴeewtaango",
            "annonces": "Jaayte jannginoowo",
            "aucune": "Alaa jaayte bayyinaande.",
            "voir": "Yiylo jaaynde",
            "introuvable": "Jannginoowo on yiytaaka.",
"erreur": "Horiima udditde profil jannginoowo."
        },
        "wo": {
            "vendeur": "Jaaykat",
            "verifie": "✓ Jaaykat buñ dëggal",
            "annonces": "Jaay yi jaaykat bi",
            "aucune": "Amul jaay buñ siiwal.",
            "voir": "Xool jaay bi",
            "introuvable": "Gisagul jaaykat bi.",
"erreur": "Manul yebbi profil jaaykat bi."
        },
        "bm": {
            "vendeur": "Feerela",
            "verifie": "✓ Feerela min sɛgɛsɛgɛra",
            "annonces": "Feerela ka feereliw",
            "aucune": "Feereli si bɔra.",
            "voir": "Feereli lajɛ",
            "introuvable": "Feerela ma sɔrɔ.",
"erreur": "Feerela ka profil ma dayɛlɛ."
        },
        "kri": {
            "vendeur": "Seller",
            "verifie": "✓ Verified seller",
            "annonces": "Seller dem listing dem",
            "aucune": "No listing dem yet.",
            "voir": "Look listing",
            "introuvable": "We nor fayn di seller.",
"erreur": "Noh able foh load di seller profile."
        }
    }

    textes = traductions_vendeur.get(
        langue,
        traductions_vendeur["fr"]
    )
    try:
        resultat = supabase.table("profiles").select(
            "full_name, avatar_url, country, seller_verified"
        ).eq("id", vendeur_id).execute()

        if not resultat.data:
            return HTMLResponse(
                html_lib.escape(textes["introuvable"]),
                status_code=404
            )

        profil = resultat.data[0]

        nom = html_lib.escape(
            str(profil.get("full_name") or textes["vendeur"])
        )

        pays = html_lib.escape(
            str(profil.get("country") or "")
        )

        photo = html_lib.escape(
            str(profil.get("avatar_url") or ""),
            quote=True
        )

        vendeur_verifie = bool(
            profil.get("seller_verified")
        )

        badge_html = (
            f'<p style="color:#1456a0;font-weight:bold;">'
            f'{html_lib.escape(textes["verifie"])}</p>'
            if vendeur_verifie else ""
        )

        photo_html = (
            f'<img src="{photo}" style="width:110px;height:110px;'
            'object-fit:cover;border-radius:50%;">'
            if photo else ""
        )

        annonces = supabase.table("products").select(
            "id, name, price, currency, city, photo"
        ).eq(
            "user_id", vendeur_id
        ).order("id", desc=True).execute()

        annonces_html = ""

        for produit in annonces.data:
            identifiant = produit.get("id")
            nom_produit = html_lib.escape(
                str(produit.get("name") or "")
            )
            prix = html_lib.escape(
                str(produit.get("price") or "")
            )
            devise = html_lib.escape(
                str(produit.get("currency") or "")
            )
            ville = html_lib.escape(
                str(produit.get("city") or "")
            )
            image = html_lib.escape(
                str(produit.get("photo") or ""),
                quote=True
            )

            image_html = (
                f'<img src="{image}" style="width:130px;height:130px;'
                'object-fit:cover;border-radius:10px;">'
                if image else ""
            )

            annonces_html += f"""
            <div style="background:white;padding:15px;
                        margin:12px 0;border-radius:12px;">
                {image_html}
                <h3>{nom_produit}</h3>
                <p>{prix} {devise}</p>
                <p>{ville}</p>
                <a href="/produit/{identifiant}">{html_lib.escape(textes["voir"])}</a>
            </div>
            """

        if not annonces_html:
            annonces_html = f"<p>{html_lib.escape(textes['aucune'])}</p>"

        return HTMLResponse(f"""
<div dir="{'rtl' if langue == 'ar' else 'ltr'}"
     lang="{html_lib.escape(langue)}"
     style="font-family:Arial;padding:20px;
                        background:#f4f7fb;min-height:100vh;">
                <div style="background:white;padding:20px;
                            border-radius:12px;">
                    {photo_html}
                    <h2>{nom}</h2>
                    {badge_html}
                    <p>{pays}</p>
                </div>

                <h2>{html_lib.escape(textes["annonces"])}</h2>
                {annonces_html}

                <a href="/market">{html_lib.escape(textes["retour"])}</a>
            </div>
        """)

    except Exception as erreur:
        print("Erreur profil public vendeur :", repr(erreur))
        return HTMLResponse(
            html_lib.escape(textes["erreur"]),
            status_code=500
        )

        
@app.get("/mes-annonces", response_class=HTMLResponse)
def mes_annonces(request: Request):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    resultat = supabase.table("products").select("*").eq(
        "user_id", user_id
    ).order("id", desc=True).execute()

    annonces_html = ""


    for produit in resultat.data:
        nom = html_lib.escape(str(produit.get("name") or ""))
        prix = produit.get("price", 0)
        devise = html_lib.escape(str(produit.get("currency") or ""))
        ville = html_lib.escape(str(produit.get("city") or ""))
        identifiant = produit.get("id")
        photo = html_lib.escape(str(produit.get("photo") or ""), quote=True)

        image_html = (
            f'<img src="{photo}" alt="{nom}" style="width:120px;height:120px;object-fit:cover;border-radius:10px;">'
            if photo else "<p>📦 Aucune photo</p>"
        )



        annonces_html += f"""
        <div style="background:white;padding:15px;margin:12px 0;border-radius:12px;">
    {image_html}
    <h3>{nom}</h3>
            <p>{prix} {devise}</p>
            <p>{ville}</p>
            <a href="/produit/{identifiant}">Voir mon annonce</a>
            <br><br>
            <a href="/annonce/modifier/{identifiant}">Modifier mon annonce</a>
<br><br>
<form action="/annonce/supprimer/{identifiant}" method="post"
      onsubmit="return confirm('Veux-tu vraiment supprimer cette annonce ?');">
    <button type="submit" style="background:#dc2626;color:white;padding:10px;border:0;border-radius:8px;">
        Supprimer mon annonce
    </button>
</form>
        </div>
        """

    if not annonces_html:
        annonces_html = "<p>Tu n'as pas encore publié d'annonce.</p>"

    return HTMLResponse(f"""
        <h1>Mes annonces</h1>
        {annonces_html}
        <a href="/publier">Publier une annonce</a>
        <br><br>
        <a href="/market">Retour au marché</a>
    """)
@app.get("/mes-commandes", response_class=HTMLResponse)
def mes_commandes(request: Request):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        achats = supabase.table("orders").select(
            "*"
        ).eq(
            "buyer_id", user_id
        ).order(
            "id", desc=True
        ).execute()

        ventes = supabase.table("orders").select(
            "*"
        ).eq(
            "seller_id", user_id
        ).order(
            "id", desc=True
        ).execute()
        liste_ventes = ventes.data or []

        total_ventes = len(liste_ventes)

        commandes_attente = sum(
            1 for c in liste_ventes
            if c.get("status") == "pending"
        )

        commandes_preparation = sum(
            1 for c in liste_ventes
            if c.get("status") == "preparing"
        )

        commandes_expediees = sum(
            1 for c in liste_ventes
            if c.get("status") == "shipped"
        )

        commandes_livrees = sum(
            1 for c in liste_ventes
            if c.get("status") == "delivered"
        )

        def afficher_commandes(liste):
            contenu = ""

            for commande in liste:
                produit_resultat = supabase.table("products").select(
                    "name, photo"
                ).eq(
                    "id", commande.get("product_id")
                ).execute()

                produit = (
                    produit_resultat.data[0]
                    if produit_resultat.data
                    else {}
                )

                nom = html_lib.escape(
                    str(produit.get("name") or "Produit")
                )

                photo = html_lib.escape(
                    str(produit.get("photo") or ""),
                    quote=True
                )

                montant = html_lib.escape(
                    str(commande.get("amount") or "")
                )

                devise = html_lib.escape(
                    str(commande.get("currency") or "")
                )
                statut = html_lib.escape(
                    str(commande.get("status") or "")
                )

                dates_html = ""

                etapes = [
                    ("pending", "Commande créée", commande.get("created_at")),
                    ("preparing", "Préparation", commande.get("preparing_at")),
                    ("shipped", "Expédition", commande.get("shipped_at")),
                    ("delivered", "Réception", commande.get("delivered_at"))
                ]

                for code, nom_etape, date_etape in etapes:
                    if date_etape:
                        date_brute = str(date_etape)

                        try:
                            date_obj = datetime.fromisoformat(
                                date_brute.replace("Z", "+00:00")
                            )
                            date_affichee = date_obj.strftime(
                                "%d/%m/%Y à %H:%M"
                            )
                        except Exception:
                            date_affichee = date_brute

                        date_affichee = html_lib.escape(date_affichee)

                        dates_html += f"""
                        <p>✅ {nom_etape} : {date_affichee}</p>
                        """
                    else:
                        dates_html += f"""
                        <p>⏳ {nom_etape} : En attente</p>
                        """

                image_html = (
                    f'<img src="{photo}" style="width:100px;height:100px;object-fit:cover;border-radius:10px;">'
                    if photo else ""
                )
                actions_html = ""
                statut_brut = commande.get("status")

                if str(user_id) == str(commande.get("seller_id")):

                    if statut_brut == "pending":
                        actions_html = f"""
                        <form method="post"
                            action="/commande/{commande.get('id')}/statut">
                            <input type="hidden" name="nouveau_statut"
                                value="preparing">
                            <button type="submit">
                                Confirmer la préparation
                            </button>
                        </form>
                        """

                    elif statut_brut == "preparing":
                        actions_html = f"""
                        <form method="post"
                            action="/commande/{commande.get('id')}/statut">
                            <input type="hidden" name="nouveau_statut"
                                value="shipped">
                            <button type="submit">
                                Marquer comme expédiée
                            </button>
                        </form>
                        """

                elif str(user_id) == str(commande.get("buyer_id")):
                    if statut_brut == "shipped":
                        actions_html = f"""
                        <form method="post"
                            action="/commande/{commande.get('id')}/statut">
                            <input type="hidden" name="nouveau_statut"
                                value="delivered">
                            <button type="submit">
                                Confirmer la réception
                            </button>
                        </form>
                        """

                contenu += f"""
                <div style="background:white;padding:15px;margin:12px 0;border-radius:12px;border:1px solid #ddd;">
                    {image_html}
                    <h3>{nom}</h3>
                    <h2>{montant} {devise}</h2>
                    <p>Commande n° {commande.get("id")}</p>
                    <p>Statut : {statut}</p>
                    <h4>Historique de la commande</h4>
                    {dates_html}

                    {actions_html}
                </div>
                """

            return contenu or "<p>Aucune commande pour le moment.</p>"

        return HTMLResponse(f"""
        <html>
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Mes commandes - MY BUSINESS GLOBAL</title>
        </head>
        <body style="font-family:Arial;background:#f4f7fb;padding:15px;">
            <h1>Mes commandes</h1>
            
<h2>Gestion de mes ventes</h2>

<div style="display:grid;grid-template-columns:repeat(2,1fr);gap:12px;">

    <div style="background:#e8f0ff;padding:15px;border-radius:10px;">
        <h3>Total des commandes</h3>
        <h1>{total_ventes}</h1>
    </div>

    <div style="background:#fff3cd;padding:15px;border-radius:10px;">
        <h3>En attente</h3>
        <h1>{commandes_attente}</h1>
    </div>

    <div style="background:#e0f2fe;padding:15px;border-radius:10px;">
        <h3>En préparation</h3>
        <h1>{commandes_preparation}</h1>
    </div>

    <div style="background:#ede9fe;padding:15px;border-radius:10px;">
        <h3>Expédiées</h3>
        <h1>{commandes_expediees}</h1>
    </div>

    <div style="background:#dcfce7;padding:15px;border-radius:10px;">
        <h3>Livrées</h3>
        <h1>{commandes_livrees}</h1>
    </div>

</div>

<h2>Historique de mes ventes</h2>
{afficher_commandes(liste_ventes)}

            {afficher_commandes(achats.data or [])}

            <h2>Mes ventes</h2>
            {afficher_commandes(ventes.data or [])}

            <br>
            <a href="/mon-compte">Mon compte</a>
            <br><br>
            <a href="/market">Retour au marché</a>
        </body>
        </html>
        """)

    except Exception as erreur:
        print("ERREUR MES COMMANDES :", repr(erreur))
        return HTMLResponse(
            "Impossible de charger les commandes.",
            status_code=500
        )
@app.post("/commande/{order_id}/statut")
def modifier_statut_commande(
    order_id: int,
    request: Request,
    nouveau_statut: str = Form(...)
):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        resultat = supabase.table("orders").select("*").eq(
            "id", order_id
        ).execute()

        if not resultat.data:
            return HTMLResponse(
                "Commande introuvable.",
                status_code=404
            )

        commande = resultat.data[0]

        acheteur_id = str(commande.get("buyer_id"))
        vendeur_id = str(commande.get("seller_id"))

        statut_actuel = commande.get("status")

        if str(utilisateur_id) == vendeur_id:
            transitions = {
                "pending": "preparing",
                "preparing": "shipped"
            }

            if transitions.get(statut_actuel) != nouveau_statut:
                return HTMLResponse(
                    "Action vendeur non autorisée.",
                    status_code=403
                )

            destinataire_id = acheteur_id

        elif str(utilisateur_id) == acheteur_id:
            if statut_actuel != "shipped" or nouveau_statut != "delivered":
                return HTMLResponse(
                    "Action acheteur non autorisée.",
                    status_code=403
                )

            destinataire_id = vendeur_id

        else:
            return HTMLResponse(
                "Accès refusé.",
                status_code=403
            )

        mise_a_jour = {
            "status": nouveau_statut
        }

        if nouveau_statut == "preparing":
            mise_a_jour["preparing_at"] = datetime.now(
                timezone.utc
            ).isoformat()

        elif nouveau_statut == "shipped":
            mise_a_jour["shipped_at"] = datetime.now(
                timezone.utc
            ).isoformat()

        elif nouveau_statut == "delivered":
            mise_a_jour["delivered_at"] = datetime.now(
                timezone.utc
            ).isoformat()

        supabase.table("orders").update(
            mise_a_jour
        ).eq(
            "id", order_id
        ).eq(
            "status", statut_actuel
        ).execute()

        envoyer_notification_push(
            destinataire_id,
            "Mise à jour de votre commande",
            f"Le statut de la commande n° {order_id} a changé."
        )

        return RedirectResponse(
            "/mes-commandes",
            status_code=303
        )

    except Exception as erreur:
        print("ERREUR STATUT COMMANDE :", repr(erreur))
        return HTMLResponse(
            "Impossible de modifier le statut.",
            status_code=500
        )
    
@app.get("/annonce/modifier/{identifiant}", response_class=HTMLResponse)
def page_modifier_annonce(identifiant: int, request: Request):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    resultat = supabase.table("products").select("*").eq(
        "id", identifiant
    ).eq("user_id", user_id).execute()

    if not resultat.data:
        return HTMLResponse("Annonce introuvable ou accès refusé.", status_code=404)

    produit = resultat.data[0]

    nom = html_lib.escape(str(produit.get("name") or ""), quote=True)
    categorie = html_lib.escape(str(produit.get("category") or ""), quote=True)
    etat = html_lib.escape(str(produit.get("state") or ""), quote=True)
    prix = produit.get("price") or 0
    devise = html_lib.escape(str(produit.get("currency") or ""), quote=True)
    pays = html_lib.escape(str(produit.get("country") or ""), quote=True)
    ville = html_lib.escape(str(produit.get("city") or ""), quote=True)
    taille = html_lib.escape(str(produit.get("size") or ""), quote=True)
    boutique = html_lib.escape(str(produit.get("shop") or ""), quote=True)

    return HTMLResponse(f"""
        <h1>Modifier mon annonce</h1>


<style>
    form {{
        max-width: 600px;
        margin: 20px auto;
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 12px;
    }}

    form label {{
        align-self: center;
    }}

    form input,
    form select {{
        width: 100%;
        box-sizing: border-box;
        padding: 12px;
        border: 1px solid #ccc;
        border-radius: 8px;
    }}

    form button {{
        grid-column: 1 / -1;
        padding: 14px;
    }}

    @media (max-width: 500px) {{
        form {{
            grid-template-columns: 1fr;
        }}
    }}
</style>


        <form action="/annonce/modifier/{identifiant}" method="post">
            <label>Nom du produit</label>
            <input type="text" name="name" value="{nom}" required>

            <label>Catégorie</label>
            <input type="text" name="category" value="{categorie}">

            <label>État</label>
            <input type="text" name="state" value="{etat}">

            <label>Prix</label>
            <input type="number" name="price" value="{prix}" required>

            <label>Devise</label>
<select name="currency" required>
    <option value="GNF" {"selected" if devise == "GNF" else ""}>GNF - Franc guinéen</option>
    <option value="SLE" {"selected" if devise == "SLE" else ""}>SLE - Leone</option>
    <option value="USD" {"selected" if devise == "USD" else ""}>USD - Dollar américain</option>
    <option value="EUR" {"selected" if devise == "EUR" else ""}>EUR - Euro</option>
</select>

            <label>Pays</label>
            <input type="text" name="country" value="{pays}" required>

            <label>Ville</label>
            <input type="text" name="city" value="{ville}" required>

            <label>Taille / Pointure</label>
            <input type="text" name="size" value="{taille}">

            <label>Boutique</label>
            <input type="text" name="shop" value="{boutique}" required>

            <button type="submit">Enregistrer les modifications</button>
        </form>

        <a href="/mes-annonces">Retour à mes annonces</a>
    """)
    
@app.post("/annonce/modifier/{identifiant}", response_class=HTMLResponse)
def enregistrer_modification_annonce(
    identifiant: int,
    request: Request,
    name: str = Form(...),
    category: str = Form(""),
    state: str = Form(""),
    price: float = Form(...),
    currency: str = Form(...),
    country: str = Form(...),
    city: str = Form(...),
    size: str = Form(""),
    shop: str = Form(...)
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        verification = supabase.table("products").select("id").eq(
            "id", identifiant
        ).eq("user_id", user_id).execute()

        if not verification.data:
            return HTMLResponse(
                "Annonce introuvable ou accès refusé.",
                status_code=404
            )

        supabase.table("products").update({
            "name": name,
            "category": category,
            "state": state,
            "price": price,
            "currency": currency,
            "country": country,
            "city": city,
            "size": size,
            "shop": shop
        }).eq("id", identifiant).eq(
            "user_id", user_id
        ).execute()

        return RedirectResponse("/mes-annonces", status_code=303)

    except Exception as e:
        return HTMLResponse(
            f"Erreur lors de la modification : {html_lib.escape(str(e))}",
            status_code=400
        )
        
@app.post("/annonce/supprimer/{identifiant}")
def supprimer_annonce(identifiant: int, request: Request):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        verification = supabase.table("products").select("id").eq(
            "id", identifiant
        ).eq("user_id", user_id).execute()

        if not verification.data:
            return HTMLResponse(
                "Annonce introuvable ou accès refusé.",
                status_code=404
            )

        supabase.table("products").delete().eq(
            "id", identifiant
        ).eq("user_id", user_id).execute()

        return RedirectResponse("/mes-annonces", status_code=303)

    except Exception as e:
        return HTMLResponse(
            f"Erreur lors de la suppression : {html_lib.escape(str(e))}",
            status_code=400
        )
        

@app.get("/tableau-de-bord", response_class=HTMLResponse)
def tableau_de_bord(request: Request):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    activites = request.session.get("user_activites", [])

    resultat = supabase.table("products").select("id").eq(
        "user_id", user_id
    ).execute()

    nombre_annonces = len(resultat.data or [])

    espace_activites = ""

    if any(a in activites for a in [
        "Vendeur de produits", "Immobilier",
        "Agent de voyage", "Prestataire de services", "Autre"
    ]):
        espace_activites = """
        <div style="background:#eaf2ff;padding:20px;border-radius:12px;margin-top:15px;">
            <h2>Mon espace vendeur et prestataire</h2>
            <a href="/mes-annonces">Gérer mes annonces</a><br><br>
            <a href="/publier">Publier une nouvelle annonce</a>
        </div>
        """

    activites_html = ", ".join(
        html_lib.escape(str(a)) for a in activites
    ) if activites else "Aucune activité renseignée"

    return HTMLResponse(f"""
        <!DOCTYPE html>
        <html lang="fr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Mon tableau de bord</title>
        </head>
        <body style="font-family:Arial;padding:20px;background:#f2f5f9;">

            <h1>Mon tableau de bord</h1>
            <h2>MY BUSINESS GLOBAL</h2>

            <div style="background:white;padding:20px;border-radius:12px;">
                <h3>Mes activités</h3>
                <p>{activites_html}</p>
            </div>

            <div style="background:white;padding:20px;border-radius:12px;margin-top:15px;">
                <h3>Mon espace acheteur</h3>
                <a href="/market">Découvrir les produits et services</a><br><br>
                <a href="/mes-commandes">Voir mes achats et commandes</a>
            </div>

            {espace_activites}

            <div style="background:white;padding:20px;border-radius:12px;margin-top:15px;">
                <h3>Mes annonces publiées</h3>
                <h1>{nombre_annonces}</h1>
            </div>

            <div style="background:white;padding:20px;border-radius:12px;margin-top:15px;">
                <h3>Mes ventes</h3>
                <a href="/mes-commandes">Gérer mes ventes et commandes</a>
            </div>

            <div style="background:white;padding:20px;border-radius:12px;margin-top:15px;">
                <h3>Mon profil</h3>
                <a href="/mon-compte">Modifier mon compte et mes activités</a>
            </div>

            <br>
            <form action="/deconnexion" method="post">
                <button type="submit">Déconnexion</button>
            </form>

        </body>
        </html>
    """)






@app.post("/conversation/creer/{identifiant}")
def creer_conversation(identifiant: int, request: Request):
    acheteur_id = request.session.get("user_id")

    if not acheteur_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        resultat = supabase.table("products").select(
            "id, user_id"
        ).eq("id", identifiant).execute()

        if not resultat.data:
            return HTMLResponse("Produit introuvable.", status_code=404)

        produit = resultat.data[0]
        vendeur_id = produit.get("user_id")

        if not vendeur_id:
            return HTMLResponse("Vendeur introuvable.", status_code=404)

        if str(acheteur_id) == str(vendeur_id):
            return HTMLResponse(
                "Tu ne peux pas contacter ton propre compte.",
                status_code=403
            )

        existante = supabase.table("conversations").select(
            "id"
        ).eq("product_id", identifiant).eq(
            "buyer_id", acheteur_id
        ).eq("seller_id", vendeur_id).execute()

        if existante.data:
            conversation_id = existante.data[0]["id"]
        else:
            nouvelle = supabase.table("conversations").insert({
                "product_id": identifiant,
                "buyer_id": acheteur_id,
                "seller_id": vendeur_id
            }).execute()

            conversation_id = nouvelle.data[0]["id"]

        return RedirectResponse(
            f"/conversation/{conversation_id}",
            status_code=303
        )

    except Exception:
        return HTMLResponse(
            "Impossible de créer la conversation pour le moment.",
            status_code=500
        )


@app.get("/conversation/{conversation_id}", response_class=HTMLResponse)
def afficher_conversation(conversation_id: int, request: Request):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        resultat = supabase.table("conversations").select("*").eq(
            "id", conversation_id
        ).execute()

        if not resultat.data:
            return HTMLResponse("Conversation introuvable.", status_code=404)

        conversation = resultat.data[0]

        if str(utilisateur_id) not in [
            str(conversation.get("buyer_id")),
            str(conversation.get("seller_id"))
        ]:
            return HTMLResponse("Accès refusé.", status_code=403)

        supabase.table("messages").update({
            "read_at": datetime.now(timezone.utc).isoformat()
        }).eq(
            "conversation_id", conversation_id
        ).neq(
            "sender_id", utilisateur_id
        ).is_(
            "read_at", "null"
        ).execute()

        messages = supabase.table("messages").select("*").eq(
            "conversation_id", conversation_id
        ).order("id").execute()

        messages_html = ""

        for message in messages.data or []:
            contenu = html_lib.escape(
                str(message.get("content") or "")
            )

            expediteur = (
                "Moi"
                if str(message.get("sender_id")) == str(utilisateur_id)
                else "Autre participant"
            )

            messages_html += f"""
                <div style="background:white;padding:12px;margin:10px 0;border-radius:10px;">
                    <strong>{expediteur}</strong>
                    <p>{contenu}</p>
                </div>
            """

        offres = supabase.table("price_offers").select("*").eq(
            "conversation_id", conversation_id
        ).order("id").execute()

        offres_html = ""

        for index, offre in enumerate(offres.data or []):
            expediteur_id = str(offre.get("sender_id"))

            expediteur = (
                "Moi"
                if expediteur_id == str(utilisateur_id)
                else "Autre participant"
            )

            type_offre = (
                "Contre-offre"
                if offre.get("offer_type") == "counter"
                else "Offre initiale"
            )

            montant = html_lib.escape(
                str(offre.get("amount") or "")
            )

            devise = html_lib.escape(
                str(offre.get("currency") or "")
            )

            statut_brut = offre.get("status") or ""

            statuts = {
                "pending": "En attente",
                "accepted": "Acceptée",
                "rejected": "Refusée",
                "countered": "Remplacée par une contre-offre"
            }

            statut = statuts.get(statut_brut, statut_brut)

            actions_html = ""

            if (
                expediteur_id != str(utilisateur_id)
                and statut_brut == "pending"
            ):
                offre_id = int(offre.get("id"))

                actions_html = f"""
                    <form method="post"
                        action="/conversation/{conversation_id}/offre/{offre_id}/decision">

                        <button type="submit" name="decision" value="accepted">
                            Accepter
                        </button>

                        <button type="submit" name="decision" value="rejected">
                            Refuser
                        </button>
                    </form>

                    <form method="post"
                        action="/conversation/{conversation_id}/offre/{offre_id}/contre-offre">

                        <input type="number" name="amount"
                            min="1" step="0.01"
                            placeholder="Nouveau prix" required>

                        <select name="currency" required>
                            <option value="GNF">GNF</option>
                            <option value="SLE">SLE</option>
                            <option value="USD">USD</option>
                            <option value="EUR">EUR</option>
                        </select>

                        <button type="submit">
                            Faire une contre-offre
                        </button>
                    </form>
                """

            offres_html += f"""
                <div style="background:white;padding:15px;margin:12px 0;border-radius:12px;border:1px solid #ddd;">

                    <strong>{type_offre}</strong>

                    <p>Expéditeur : {expediteur}</p>

                    <h3>{montant} {devise}</h3>

                    <p>Statut : {statut}</p>

                    {actions_html}

                </div>
            """

        return HTMLResponse(f"""
            <!DOCTYPE html>
            <html lang="fr">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Messagerie MY BUSINESS</title>
            </head>

            <body style="font-family:Arial;background:#f4f6f9;padding:20px;">

                <h1>Messagerie privée</h1>

                <h2>Messages</h2>

                <div id="messages">
                    {messages_html}
                </div>

                <form action="/conversation/{conversation_id}/message" method="post">

                    <textarea name="contenu" required maxlength="5000"
                        placeholder="Écrire un message..."
                        style="width:100%;height:100px;padding:10px;box-sizing:border-box;"></textarea>

                    <button type="submit">Envoyer</button>
                </form>

                <hr>

                <h2>Offres et négociations</h2>

                <div id="offres">
                    {offres_html}
                </div>

                <h3>Proposer un prix</h3>

                <form action="/conversation/{conversation_id}/offre" method="post">

                    <input type="number" name="amount" min="1" step="0.01"
                        placeholder="Montant proposé" required
                        style="width:100%;padding:12px;box-sizing:border-box;">

                    <select name="currency" required
                        style="width:100%;padding:12px;margin-top:10px;">

                        <option value="GNF">GNF</option>
                        <option value="SLE">SLE</option>
                        <option value="USD">USD</option>
                        <option value="EUR">EUR</option>

                    </select>

                    <button type="submit" style="margin-top:10px;">
                        Envoyer une offre
                    </button>
                </form>

                <br>

                <a href="/market">Retour au marché</a>

                <script>
                setInterval(async function() {{
                    try {{

                        const champActif = document.activeElement;

                        if (
                            champActif &&
                            ["INPUT", "TEXTAREA", "SELECT"].includes(
                                champActif.tagName
                            )
                        ) {{
                            return;
                        }}

                        const reponse = await fetch(window.location.href, {{
                            cache: "no-store"
                        }});

                        if (!reponse.ok) return;

                        const page = await reponse.text();

                        const doc = new DOMParser().parseFromString(
                            page, "text/html"
                        );

                        for (const id of ["messages", "offres"]) {{
                            const nouveau = doc.getElementById(id);
                            const actuel = document.getElementById(id);

                            if (nouveau && actuel) {{
                                actuel.innerHTML = nouveau.innerHTML;
                            }}
                        }}

                    }} catch (erreur) {{
                        console.log("Actualisation :", erreur);
                    }}
                }}, 3000);
                </script>

            </body>
            </html>
        """)

    except Exception as erreur:
        print("ERREUR CONVERSATION :", repr(erreur))

        return HTMLResponse(
            "Erreur lors de l'ouverture de la conversation.",
            status_code=500
        )

        
@app.post("/conversation/{conversation_id}/offre")
def envoyer_offre(
    conversation_id: int,
    request: Request,
    amount: float = Form(...),
    currency: str = Form(...)
):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return RedirectResponse("/connexion", status_code=303)

    if amount <= 0 or amount > 999999999999999:
        return HTMLResponse("Montant invalide.", status_code=400)

    if currency not in ["GNF", "SLE", "USD", "EUR"]:
        return HTMLResponse("Devise invalide.", status_code=400)

    try:
        resultat = supabase.table("conversations").select("*").eq(
            "id", conversation_id
        ).execute()

        if not resultat.data:
            return HTMLResponse("Conversation introuvable.", status_code=404)

        conversation = resultat.data[0]

        acheteur_id = str(conversation.get("buyer_id"))
        vendeur_id = str(conversation.get("seller_id"))

        if str(utilisateur_id) not in [acheteur_id, vendeur_id]:
            return HTMLResponse("Accès refusé.", status_code=403)

        supabase.table("price_offers").insert({
            "conversation_id": conversation_id,
            "sender_id": utilisateur_id,
            "amount": amount,
            "currency": currency,
            "status": "pending"
        }).execute()

        destinataire_id = (
            vendeur_id
            if str(utilisateur_id) == acheteur_id
            else acheteur_id
        )

        envoyer_notification_push(
            destinataire_id,
            "Nouvelle offre de prix - MY BUSINESS GLOBAL",
            f"Vous avez reçu une offre de {amount:g} {currency}."
        )

        return RedirectResponse(
            f"/conversation/{conversation_id}",
            status_code=303
        )

    except Exception as erreur:
        print("ERREUR ENVOI OFFRE :", repr(erreur))
        return HTMLResponse(
            "Impossible d'envoyer l'offre pour le moment.",
            status_code=500
        )
        
@app.post("/conversation/{conversation_id}/offre/{offre_id}/decision")
def traiter_decision_offre(
    conversation_id: int,
    offre_id: int,
    request: Request,
    decision: str = Form(...)
):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return RedirectResponse("/connexion", status_code=303)

    if decision not in ["accepted", "rejected"]:
        return HTMLResponse("Décision invalide.", status_code=400)

    try:
        resultat = supabase.table("conversations").select("*").eq(
            "id", conversation_id
        ).execute()

        if not resultat.data:
            return HTMLResponse("Conversation introuvable.", status_code=404)

        conversation = resultat.data[0]

        acheteur_id = str(conversation.get("buyer_id"))
        vendeur_id = str(conversation.get("seller_id"))

        if str(utilisateur_id) not in [acheteur_id, vendeur_id]:
            return HTMLResponse("Accès refusé.", status_code=403)

        resultat_offre = supabase.table("price_offers").select("*").eq(
            "id", offre_id
        ).eq(
            "conversation_id", conversation_id
        ).execute()

        if not resultat_offre.data:
            return HTMLResponse("Offre introuvable.", status_code=404)

        offre = resultat_offre.data[0]

        if str(offre.get("sender_id")) == str(utilisateur_id):
            return HTMLResponse(
                "Tu ne peux pas décider de ta propre offre.",
                status_code=403
            )

        if offre.get("status") != "pending":
            return HTMLResponse(
                "Cette offre a déjà été traitée.",
                status_code=400
            )

        supabase.table("price_offers").update({
            "status": decision
        }).eq(
            "id", offre_id
        ).eq(
            "conversation_id", conversation_id
        ).eq(
            "status", "pending"
        ).execute()

        if decision == "accepted":
            product_id = conversation.get("product_id")

            if not product_id:
                raise Exception("Produit introuvable dans la conversation.")

            supabase.table("orders").upsert({
                "conversation_id": conversation_id,
                "product_id": product_id,
                "buyer_id": acheteur_id,
                "seller_id": vendeur_id,
                "amount": offre.get("amount"),
                "currency": offre.get("currency"),
                "status": "pending"
            }, on_conflict="conversation_id").execute()

            envoyer_notification_push(
                acheteur_id,
                "Commande créée - MY BUSINESS GLOBAL",
                "Votre commande a été créée automatiquement."
            )

            envoyer_notification_push(
                vendeur_id,
                "Nouvelle commande - MY BUSINESS GLOBAL",
                "Une offre a été acceptée. Votre commande est créée."
            )

        envoyer_notification_push(
            str(offre.get("sender_id")),
            "Réponse à votre offre - MY BUSINESS GLOBAL",
            "Votre offre a été acceptée."
            if decision == "accepted"
            else "Votre offre a été refusée."
        )

        return RedirectResponse(
            f"/conversation/{conversation_id}",
            status_code=303
        )

    except Exception as erreur:
        print("ERREUR DECISION OFFRE :", repr(erreur))
        return HTMLResponse(
            "Impossible de traiter cette offre.",
            status_code=500
        )
@app.post("/conversation/{conversation_id}/offre/{offre_id}/contre-offre")
def envoyer_contre_offre(
    conversation_id: int,
    offre_id: int,
    request: Request,
    amount: float = Form(...),
    currency: str = Form(...)
):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return RedirectResponse("/connexion", status_code=303)

    if amount <= 0 or amount > 999999999999999:
        return HTMLResponse("Montant invalide.", status_code=400)

    if currency not in ["GNF", "SLE", "USD", "EUR"]:
        return HTMLResponse("Devise invalide.", status_code=400)

    try:
        resultat = supabase.table("conversations").select("*").eq(
            "id", conversation_id
        ).execute()

        if not resultat.data:
            return HTMLResponse("Conversation introuvable.", status_code=404)

        conversation = resultat.data[0]

        if str(utilisateur_id) not in [
            str(conversation.get("buyer_id")),
            str(conversation.get("seller_id"))
        ]:
            return HTMLResponse("Accès refusé.", status_code=403)

        resultat_offre = supabase.table("price_offers").select("*").eq(
            "id", offre_id
        ).eq(
            "conversation_id", conversation_id
        ).execute()

        if not resultat_offre.data:
            return HTMLResponse("Offre introuvable.", status_code=404)

        offre = resultat_offre.data[0]

        if str(offre.get("sender_id")) == str(utilisateur_id):
            return HTMLResponse(
                "Tu ne peux pas contre-proposer ta propre offre.",
                status_code=403
            )

        if offre.get("status") != "pending":
            return HTMLResponse(
                "Cette offre n'est plus en attente.",
                status_code=400
            )

        supabase.table("price_offers").insert({
            "conversation_id": conversation_id,
            "sender_id": utilisateur_id,
            "amount": amount,
            "currency": currency,
            "status": "pending",
            "offer_type": "counter"
        }).execute()

        supabase.table("price_offers").update({
            "status": "countered"
        }).eq(
            "id", offre_id
        ).eq(
            "status", "pending"
        ).execute()

        envoyer_notification_push(
            str(offre.get("sender_id")),
            "Nouvelle contre-offre - MY BUSINESS GLOBAL",
            f"Nouvelle proposition : {amount:g} {currency}."
        )

        return RedirectResponse(
            f"/conversation/{conversation_id}",
            status_code=303
        )

    except Exception as erreur:
        print("ERREUR CONTRE-OFFRE :", repr(erreur))
        return HTMLResponse(
            "Impossible d'envoyer la contre-offre.",
            status_code=500
        )



@app.post("/conversation/{conversation_id}/message")
def envoyer_message(
    conversation_id: int,
    request: Request,
    contenu: str = Form(...)
):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return RedirectResponse("/connexion", status_code=303)

    contenu = contenu.strip()

    if not contenu or len(contenu) > 5000:
        return HTMLResponse("Message invalide.", status_code=400)

    try:
        resultat = supabase.table("conversations").select("*").eq(
            "id", conversation_id
        ).execute()

        if not resultat.data:
            return HTMLResponse("Conversation introuvable.", status_code=404)

        conversation = resultat.data[0]

        participants = [
            str(conversation.get("buyer_id")),
            str(conversation.get("seller_id"))
        ]

        if str(utilisateur_id) not in participants:
            return HTMLResponse("Accès refusé.", status_code=403)

        supabase.table("messages").insert({
            "conversation_id": conversation_id,
            "sender_id": utilisateur_id,
            "content": contenu
        }).execute()
        acheteur_id = str(conversation.get("buyer_id"))
        vendeur_id = str(conversation.get("seller_id"))

        destinataire_id = (
            vendeur_id
            if str(utilisateur_id) == acheteur_id
            else acheteur_id
        )

        envoyer_notification_push(
            destinataire_id,
            "Nouveau message - MY BUSINESS GLOBAL",
            contenu[:150]
        )

        return RedirectResponse(
            f"/conversation/{conversation_id}",
            status_code=303
        )

    except Exception as erreur:
        print("ERREUR ENVOI MESSAGE :", repr(erreur))
        return HTMLResponse(
            "Impossible d'envoyer le message pour le moment.",
            status_code=500
        )
        

@app.post("/notifications/abonnement")
def enregistrer_abonnement(
    request: Request,
    abonnement: dict = Body(...)
):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return HTMLResponse(
            "Connecte-toi pour activer les notifications.",
            status_code=401
        )

    try:
        supabase.table("push_subscriptions").upsert({
            "user_id": utilisateur_id,
            "subscription": abonnement,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }, on_conflict="user_id").execute()

        return {"message": "Abonnement enregistré."}

    except Exception as erreur:
        print("Erreur abonnement push :", erreur)
        return HTMLResponse(
            "Erreur lors de l'enregistrement.",
            status_code=500
        )

@app.get("/messagerie", response_class=HTMLResponse)
def ma_messagerie(request: Request):
    utilisateur_id = request.session.get("user_id")

    if not utilisateur_id:
        return RedirectResponse("/connexion", status_code=303)

    try:
        conversations_acheteur = supabase.table("conversations").select(
            "*"
        ).eq("buyer_id", utilisateur_id).execute()

        conversations_vendeur = supabase.table("conversations").select(
            "*"
        ).eq("seller_id", utilisateur_id).execute()

        toutes = (conversations_acheteur.data or []) + (
            conversations_vendeur.data or []
        )

        annonces_html = ""

        for conversation in toutes:
            conversation_id = conversation.get("id")
            produit_id = conversation.get("product_id")

            resultat_produit = supabase.table("products").select(
                "name"
            ).eq("id", produit_id).execute()

            nom_produit = (
                resultat_produit.data[0].get("name")
                if resultat_produit.data else "Produit supprimé"
            )

            nom_produit = html_lib.escape(str(nom_produit))

            role = (
                "Acheteur"
                if str(conversation.get("buyer_id")) == str(utilisateur_id)
                else "Vendeur"
            )

            messages_non_lus = supabase.table("messages").select(
                "id"
            ).eq(
                "conversation_id", conversation_id
            ).neq(
                "sender_id", utilisateur_id
            ).is_(
                "read_at", "null"
            ).execute()

            nombre_non_lus = len(messages_non_lus.data or [])

            badge_html = (
                f'<p style="color:#087b48;font-weight:bold;">'
                f'{nombre_non_lus} message(s) non lu(s)</p>'
                if nombre_non_lus > 0 else ""
            )

            annonces_html += f"""
                <div style="background:white;padding:15px;margin:12px 0;border-radius:12px;">
                    <h3>{nom_produit}</h3>
                    <p>Vous êtes : {role}</p>
                    {badge_html}
                    <a href="/conversation/{conversation_id}">
                        Ouvrir la conversation
                    </a>
                </div>
            """

        if not annonces_html:
            annonces_html = "<p>Aucune conversation pour le moment.</p>"

        return HTMLResponse(f"""
            <html lang="fr">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Ma messagerie</title>
            </head>
            <body style="font-family:Arial;background:#f4f6f9;padding:20px;">
                <h1>Ma messagerie</h1>
                {annonces_html}
                <a href="/mon-compte">Retour à mon profil</a>
            </body>
            </html>
        """)

    except Exception:
        return HTMLResponse(
            "Impossible de charger la messagerie.",
            status_code=500
        )



    

def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            state TEXT,
            price REAL NOT NULL,
            currency TEXT NOT NULL,
            country TEXT NOT NULL,
            city TEXT NOT NULL,
            size TEXT,
            shop TEXT NOT NULL,
            photo TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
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



@app.get("/", response_class=HTMLResponse)
def accueil(request: Request):
    langue = obtenir_langue(request)

    traductions = {
        "fr": {
            "slogan": "Le commerce sans frontières",
            "bienvenue": "Bienvenue sur MY BUSINESS GLOBAL",
            "description": "Achetez, vendez et développez votre activité. Découvrez des produits et des vendeurs dans plusieurs pays.",
            "rechercher": "Rechercher",
            "placeholder": "Rechercher un produit...",
            "decouvrir": "Découvrir MY MARKET",
            "inscription": "Créer un compte",
            "connexion": "Connexion",
            "categories": "Nos catégories",
            "notifications": "Activer les notifications",
            "mode": "Mode",
"electronique": "Électronique",
"accessoires": "Accessoires",
"maison": "Maison",
"beaute": "Beauté",
"autres": "Autres produits"
        },
        "en": {
            "slogan": "Trade without borders",
            "bienvenue": "Welcome to MY BUSINESS GLOBAL",
            "description": "Buy, sell and grow your business. Discover products and sellers in multiple countries.",
            "rechercher": "Search",
            "placeholder": "Search for a product...",
            "decouvrir": "Discover MY MARKET",
            "inscription": "Create an account",
            "connexion": "Login",
            "categories": "Our categories",
            "notifications": "Enable notifications",
            "mode": "Fashion",
"electronique": "Electronics",
"accessoires": "Accessories",
"maison": "Home",
"beaute": "Beauty",
"autres": "Other products"
        },
        "es": {
            "slogan": "Comercio sin fronteras",
            "bienvenue": "Bienvenido a MY BUSINESS GLOBAL",
            "description": "Compra, vende y desarrolla tu negocio. Descubre productos y vendedores en varios países.",
            "rechercher": "Buscar",
            "placeholder": "Buscar un producto...",
            "decouvrir": "Descubrir MY MARKET",
            "inscription": "Crear una cuenta",
            "connexion": "Iniciar sesión",
            "categories": "Nuestras categorías",
            "notifications": "Activar las notificaciones",
            "mode": "Moda",
            "electronique": "Electrónica",
            "accessoires": "Accesorios",
            "maison": "Hogar",
            "beaute": "Belleza",
            "autres": "Otros productos"
        },
        "pt": {
            "slogan": "Comércio sem fronteiras",
            "bienvenue": "Bem-vindo à MY BUSINESS GLOBAL",
            "description": "Compre, venda e desenvolva o seu negócio. Descubra produtos e vendedores em vários países.",
            "rechercher": "Pesquisar",
            "placeholder": "Pesquisar um produto...",
            "decouvrir": "Descobrir MY MARKET",
            "inscription": "Criar uma conta",
            "connexion": "Entrar",
            "categories": "As nossas categorias",
            "notifications": "Ativar as notificações",
            "mode": "Moda",
            "electronique": "Eletrónica",
            "accessoires": "Acessórios",
            "maison": "Casa",
            "beaute": "Beleza",
            "autres": "Outros produtos"
        },
        "de": {
            "slogan": "Handel ohne Grenzen",
            "bienvenue": "Willkommen bei MY BUSINESS GLOBAL",
            "description": "Kaufen, verkaufen und entwickeln Sie Ihr Geschäft. Entdecken Sie Produkte und Verkäufer in mehreren Ländern.",
            "rechercher": "Suchen",
            "placeholder": "Produkt suchen...",
            "decouvrir": "MY MARKET entdecken",
            "inscription": "Konto erstellen",
            "connexion": "Anmelden",
            "categories": "Unsere Kategorien",
            "notifications": "Benachrichtigungen aktivieren",
            "mode": "Mode",
            "electronique": "Elektronik",
            "accessoires": "Accessoires",
            "maison": "Haus",
            "beaute": "Schönheit",
            "autres": "Andere Produkte"
        
        },
        "it": {
            "slogan": "Commercio senza frontiere",
            "bienvenue": "Benvenuto su MY BUSINESS GLOBAL",
            "description": "Compra, vendi e fai crescere la tua attività. Scopri prodotti e venditori in diversi paesi.",
            "rechercher": "Cerca",
            "placeholder": "Cerca un prodotto...",
            "decouvrir": "Scopri MY MARKET",
            "inscription": "Crea un account",
            "connexion": "Accedi",
            "categories": "Le nostre categorie",
            "notifications": "Attiva le notifiche",
            "mode": "Moda",
            "electronique": "Elettronica",
            "accessoires": "Accessori",
            "maison": "Casa",
            "beaute": "Bellezza",
            "autres": "Altri prodotti"
        },
        "ar": {
            "slogan": "تجارة بلا حدود",
            "bienvenue": "مرحبًا بك في MY BUSINESS GLOBAL",
            "description": "اشترِ وبع وطوّر أعمالك. اكتشف المنتجات والبائعين في بلدان متعددة.",
            "rechercher": "بحث",
            "placeholder": "ابحث عن منتج...",
            "decouvrir": "اكتشف MY MARKET",
            "inscription": "إنشاء حساب",
            "connexion": "تسجيل الدخول",
            "categories": "فئاتنا",
            "notifications": "تفعيل الإشعارات",
            "mode": "الأزياء",
            "electronique": "الإلكترونيات",
            "accessoires": "الإكسسوارات",
            "maison": "المنزل",
            "beaute": "الجمال",
            "autres": "منتجات أخرى"
        },
        "zh": {
            "slogan": "无国界贸易",
            "bienvenue": "欢迎来到 MY BUSINESS GLOBAL",
            "description": "购买、销售并发展您的业务。探索多个国家的商品和卖家。",
            "rechercher": "搜索",
            "placeholder": "搜索商品...",
            "decouvrir": "探索 MY MARKET",
            "inscription": "创建账户",
            "connexion": "登录",
            "categories": "我们的分类",
            "notifications": "启用通知",
            "mode": "时尚",
            "electronique": "电子产品",
            "accessoires": "配饰",
            "maison": "家居",
            "beaute": "美容",
            "autres": "其他商品"
        },
        "sw": {
            "slogan": "Biashara bila mipaka",
            "bienvenue": "Karibu MY BUSINESS GLOBAL",
            "description": "Nunua, uza na ukuze biashara yako. Gundua bidhaa na wauzaji katika nchi mbalimbali.",
            "rechercher": "Tafuta",
            "placeholder": "Tafuta bidhaa...",
            "decouvrir": "Gundua MY MARKET",
            "inscription": "Fungua akaunti",
            "connexion": "Ingia",
            "categories": "Makundi yetu",
            "notifications": "Washa arifa",
            "mode": "Mitindo",
            "electronique": "Vifaa vya elektroniki",
            "accessoires": "Vifaa vya ziada",
            "maison": "Nyumbani",
            "beaute": "Urembo",
            "autres": "Bidhaa nyingine"
        },
        "ha": {
            "slogan": "Kasuwanci ba tare da iyaka ba",
            "bienvenue": "Barka da zuwa MY BUSINESS GLOBAL",
            "description": "Saya, sayar da kayayyaki kuma bunkasa kasuwancinka. Gano kayayyaki da masu sayarwa a ƙasashe daban-daban.",
            "rechercher": "Nema",
            "placeholder": "Nemi kaya...",
            "decouvrir": "Gano MY MARKET",
            "inscription": "Ƙirƙiri asusu",
            "connexion": "Shiga",
            "categories": "Rukunoninmu",
            "notifications": "Kunna sanarwa",
            "mode": "Kayan sawa",
            "electronique": "Kayan lantarki",
            "accessoires": "Na'urorin haɗi",
            "maison": "Gida",
            "beaute": "Kyakkyawa",
            "autres": "Sauran kayayyaki"
        },
        "yo": {
            "slogan": "Iṣòwò láìsí ààlà",
            "bienvenue": "Ẹ káàbọ̀ sí MY BUSINESS GLOBAL",
            "description": "Ra, ta, kí o sì mú iṣẹ́ rẹ dàgbàsókè. Ṣàwárí ọjà àti àwọn olùtajà ní orílẹ̀-èdè púpọ̀.",
            "rechercher": "Wá kiri",
            "placeholder": "Wá ọjà kan...",
            "decouvrir": "Ṣàwárí MY MARKET",
            "inscription": "Ṣẹ̀dá àkọọ́lẹ̀",
            "connexion": "Wọlé",
            "categories": "Àwọn ẹ̀ka wa",
            "notifications": "Tan àwọn ìfitónilétí",
            "mode": "Aṣọ",
            "electronique": "Ẹ̀rọ itanna",
            "accessoires": "Àwọn ohun èlò àfikún",
            "maison": "Ilé",
            "beaute": "Ẹwà",
            "autres": "Àwọn ọjà mìíràn"
        },
        "ff": {
            "slogan": "Julaaji tawaakaaki",
            "bienvenue": "A jaɓɓaama e MY BUSINESS GLOBAL",
            "description": "Soɗɗu, yeeyu, tee ɓeydu golle maa. Yiytu jawdi e jaayɓe e leydiiji keewɗi.",
            "rechercher": "Yiytu",
            "placeholder": "Yiytu jawdi...",
            "decouvrir": "Yiytu MY MARKET",
            "inscription": "Sos konte",
            "connexion": "Seŋo",
            "categories": "Fedde amen",
            "notifications": "Hurmin tintine",
            "mode": "Kolte",
            "electronique": "Kaɓirɗi elektronik",
            "accessoires": "Ɓeyditte",
            "maison": "Galle",
            "beaute": "Beauty",
            "autres": "Jawdi goɗɗi"
        },
        "wo": {
            "slogan": "Jënd ak jaay ci àddina bu amul diggante",
            "bienvenue": "Dalal ak jàmm ci MY BUSINESS GLOBAL",
            "description": "Jënd, jaay te yokk sa liggéey. Gis alal ak jaaykat yi ci réew yu bari.",
            "rechercher": "Wut",
            "placeholder": "Wut benn alal...",
            "decouvrir": "Gis MY MARKET",
            "inscription": "Sos konto",
            "connexion": "Dugg",
            "categories": "Sunu xeet yi",
            "notifications": "Tàmbali xibaar yi",
            "mode": "Yére",
            "electronique": "Elektronik",
            "accessoires": "Yëf yu yokk",
            "maison": "Kër",
            "beaute": "Tànk",
            "autres": "Yeneen alal"
        },
        "bm": {
            "slogan": "Jago la a tɛ duguma",
            "bienvenue": "I ni ce MY BUSINESS GLOBAL la",
            "description": "San, feere ani ka i ka jago yiriwa. Fɛn ni feerela dɔw ye jamana caman na.",
            "rechercher": "Ɲini",
            "placeholder": "Fɛn dɔ ɲini...",
            "decouvrir": "MY MARKET lajɛ",
            "inscription": "Account da",
            "connexion": "Don",
            "categories": "An ka sugandiliw",
            "notifications": "Kunna kibaruya",
            "mode": "Finiw",
            "electronique": "Elektronik fɛnw",
            "accessoires": "Fɛnw ɲɔgɔn na",
            "maison": "So",
            "beaute": "Cɛɲuman",
            "autres": "Fɛn wɛrɛw"
        },
        "kri": {
            "slogan": "Bisnis we no get border",
            "bienvenue": "Welkam to MY BUSINESS GLOBAL",
            "description": "Bay, sel an grow yu bisnis. Fayn out prɔdɔkt den selman na plenti kɔntri.",
            "rechercher": "Luk fɔ",
            "placeholder": "Luk fɔ wan prɔdɔkt...",
            "decouvrir": "Luk MY MARKET",
            "inscription": "Mek wan akaunt",
            "connexion": "Lɔgin",
            "categories": "Wi kategori dɛm",
            "notifications": "Aktivēt notifikeshɔn dɛm",
            "mode": "Klos",
            "electronique": "Elektronik",
            "accessoires": "Aksesori",
            "maison": "Os",
            "beaute": "Bɔdi fayn",
            "autres": "Nɔda prɔdɔkt dɛm"
        }
    }


    t = traductions.get(langue, traductions["fr"])
    page = """
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>MY BUSINESS GLOBAL</title>
        <link rel="manifest" href="/static/manifest.json">
<meta name="theme-color" content="#102b50">
        <style>
            body {
                margin: 0;
                font-family: Arial, sans-serif;
                background: #f4f7fb;
                color: #172033;
            }
            header {
                background: #102b50;
                color: white;
                padding: 25px 15px;
                text-align: center;
            }
            header h1 {
                margin: 0;
                font-size: 26px;
            }
            .container {
                max-width: 900px;
                margin: 30px auto;
                padding: 15px;
                text-align: center;
            }
            .hero {
                background: white;
                padding: 35px 20px;
                border-radius: 16px;
                box-shadow: 0 3px 15px rgba(0,0,0,0.06);
            }
            .hero h2 {
                color: #102b50;
                font-size: 28px;
            }
            .hero p {
                line-height: 1.7;
                color: #526174;
            }
            .search {
                width: 100%;
                max-width: 500px;
                padding: 15px;
                box-sizing: border-box;
                border: 1px solid #d5dce5;
                border-radius: 10px;
                font-size: 16px;
                margin: 15px 0;
            }
            .button {
                display: inline-block;
                padding: 13px 20px;
                margin: 7px;
                background: #1456a0;
                color: white;
                text-decoration: none;
                border-radius: 9px;
                font-weight: bold;
            }
            .secondary {
                background: #102b50;
            }
            .categories {
                margin-top: 25px;
                background: white;
                padding: 20px;
                border-radius: 16px;
            }
            .category {
                display: inline-block;
                background: #eaf1fa;
                padding: 12px 18px;
                margin: 6px;
                border-radius: 9px;
            }
            footer {
                text-align: center;
                padding: 25px;
                color: #657184;
            }
        </style>
    </head>
    <body>
        <header>
        <div style="text-align:right;margin-bottom:15px;">
    <select id="choixLangue"
    onchange="window.location.href='/changer-langue/'+this.value"
    style="padding:10px;border-radius:8px;font-size:15px;">
        <option value="fr">🇫🇷 Français</option>
        <option value="en">🇬🇧 English</option>
        <option value="ar">🇸🇦 العربية</option>
        <option value="es">🇪🇸 Español</option>
        <option value="pt">🇵🇹 Português</option>
        <option value="de">🇩🇪 Deutsch</option>
        <option value="zh">🇨🇳 中文</option>
        <option value="it">🇮🇹 Italiano</option>
        <option value="sw">🇰🇪 Kiswahili</option>
        <option value="ha">Hausa</option>
        <option value="yo">Yorùbá</option>
        <option value="ff">Fulfulde</option>
        <option value="wo">Wolof</option>
        <option value="bm">Bamanankan</option>
        <option value="kri">Krio</option>
</select>
</div>
            <h1>MY BUSINESS GLOBAL</h1>
            <p>{t["slogan"]}</p>
        </header>

        <div class="container">
            <div class="hero">
                <h2>{t["bienvenue"]}</h2>
                <p>
                   <p>{t["description"]}</p> 
                </p>

                <form action="/market" method="get">
                    <input class="search" type="search"
                           name="q" placeholder="{t["placeholder"]}"
                    <br>
                    <button class="button" type="submit">{t["rechercher"]}</button>
                </form>

                <a class="button" href="/market">{t["decouvrir"]}</a>
                <a class="button secondary" href="/inscription">{t["inscription"]}</a>
                <a class="button secondary" href="/connexion">{t["connexion"]}</a>
            </div>

            <div class="categories">
                <h2>{t["categories"]}</h2>
                <span class="category">{t["mode"]}</span>
                <span class="category">{t["electronique"]}</span>
                <span class="category">{t["accessoires"]}</span>
                <span class="category">{t["maison"]}</span>
                <span class="category">{t["beaute"]}</span>
                <span class="category">{t["autres"]}</span>
            </div>
        </div>

        <footer>
            MY BUSINESS GLOBAL © 2026
            <p>{t["slogan"]}</p>
        </footer>
        <div style="text-align:center;margin:25px;">
    <button id="activerNotifications"
        style="background:#1456a0;color:white;padding:14px 20px;border:0;border-radius:10px;font-weight:bold;">
        {t["notifications"]}
    </button>
</div>


<script>
const CLE_PUBLIQUE_VAPID = "BI5QqNE5ZZJP14SXCbcCaht7yLJy4hjL8NER00s0Zdkk7HZVoWz4AJ2l9kqPAwDEuq2lcqO6r03_K3nPacZmat4";

function convertirCle(base64String) {
    const padding = "=".repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding)
        .replace(/-/g, "+")
        .replace(/_/g, "/");

    const raw = window.atob(base64);
    return Uint8Array.from(raw, c => c.charCodeAt(0));
}

let inscriptionPush = null;
console.log("Notification disponible :", "Notification" in window);
console.log("PushManager disponible :", "PushManager" in window);
console.log("Service Worker disponible :", "serviceWorker" in navigator);
console.log("Mode application :", window.matchMedia("(display-mode: standalone)").matches);
alert(
    "Diagnostic MY BUSINESS GLOBAL\\n" +
    "Notification : " + ("Notification" in window) + "\\n" +
"PushManager : " + ("PushManager" in window) + "\\n" +
"Service Worker : " + ("serviceWorker" in navigator) + "\\n" +
    "Mode application : " +
    window.matchMedia("(display-mode: standalone)").matches
);

if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/static/sw.js")
        .then(registration => {
            inscriptionPush = registration;
        })
        .catch(error => {
            console.error("Erreur Service Worker :", error);
        });
}

alert("Le script des notifications est chargé.");

document.getElementById("activerNotifications")
.addEventListener("click", async function() {
    try {
        if (!("Notification" in window) ||
            !("PushManager" in window)) {
            alert("Les notifications push ne sont pas disponibles.");
            return;
        }

        const permission = await Notification.requestPermission();

        if (permission !== "granted") {
            alert("Autorisation des notifications refusée.");
            return;
        }

        const registration = inscriptionPush ||
            await navigator.serviceWorker.ready;

        const abonnement = await registration.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: convertirCle(CLE_PUBLIQUE_VAPID)
        });

        const reponse = await fetch("/notifications/abonnement", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(abonnement)
        });

        if (!reponse.ok) {
            throw new Error("Impossible d'enregistrer l'abonnement.");
        }

         alert("Notifications activées avec succès !");
    } catch (erreur) {
        console.error(erreur);
        alert("Erreur lors de l'activation : " + erreur.message);
    }
});
</script>
<script>
document.getElementById("choixLangue").value = "__LANGUE_ACTIVE__";
</script>

    </body>
    </html>
    """.replace('{t["slogan"]}', t["slogan"]).replace(
        '{t["bienvenue"]}', t["bienvenue"]
    ).replace(
        '{t["description"]}', t["description"]
    ).replace(
        '{t["placeholder"]}', t["placeholder"]
    ).replace(
        '{t["rechercher"]}', t["rechercher"]
    ).replace(
        '{t["decouvrir"]}', t["decouvrir"]
    ).replace(
        '{t["inscription"]}', t["inscription"]
    ).replace(
        '{t["connexion"]}', t["connexion"]
    ).replace(
        '{t["categories"]}', t["categories"]
    ).replace(
        '{t["mode"]}', t["mode"]
    ).replace(
        '{t["electronique"]}', t["electronique"]
    ).replace(
        '{t["accessoires"]}', t["accessoires"]
    ).replace(
        '{t["maison"]}', t["maison"]
    ).replace(
        '{t["beaute"]}', t["beaute"]
    ).replace(
        '{t["autres"]}', t["autres"]
    ).replace(
        '{t["notifications"]}', t["notifications"]
    ).replace(
        "__LANGUE_ACTIVE__", langue
    )

    return HTMLResponse(page)
@app.get("/test-render")
def test_render():
    return {
        "message": "NOUVEAU CODE EXECUTE !",
        "application": "MY BUSINESS GLOBAL",
        "version_test": "2026-12-16"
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


from fastapi.responses import HTMLResponse

@app.get("/market", response_class=HTMLResponse)
def market(request: Request, q: str = "", categorie: str = ""):
    
    langue = obtenir_langue(request)
    anglais = langue == "en"
    espagnol = langue == "es"

    textes_en = {
        "slogan": "Trade without borders",
        "guinee": "Guinea",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Search for a product...",
        "categories": "Categories",
        "tous": "All",
        "mode": "Fashion",
        "electronique": "Electronics",
        "informatique": "Computers",
        "maison": "Home",
        "vehicules": "Vehicles",
        "disponibles": "Available products",
        "filtres_avances": "Advanced filters",
        "filtres": "Filters",
        "types": "All types",
        "accessoires": "Accessories",
        "etats": "All conditions",
        "neuf": "New",
        "occasion": "Used",
        "pointure": "Shoe size",
        "pays": "All countries",
        "devises": "All currencies",
        "villes": "All cities",
        "minimum": "Minimum price",
        "maximum": "Maximum price",
        "filtrer": "Filter",
        "voir": "View listing",
        "verifie": "✓ Verified seller"
    }

    textes_es = {
        "slogan": "Comercio sin fronteras",
        "guinee": "Guinea",
        "sierra_leone": "Sierra Leona",
        "rechercher": "Buscar un producto...",
        "categories": "Categorías",
        "tous": "Todos",
        "mode": "Moda",
        "electronique": "Electrónica",
        "informatique": "Informática",
        "maison": "Hogar",
        "vehicules": "Vehículos",
        "disponibles": "Productos disponibles",
        "filtres_avances": "Filtros avanzados",
        "filtres": "Filtros",
        "types": "Todos los tipos",
        "accessoires": "Accesorios",
        "etats": "Todos los estados",
        "neuf": "Nuevo",
        "occasion": "Usado",
        "pointure": "Talla de calzado",
        "pays": "Todos los países",
        "devises": "Todas las monedas",
        "villes": "Todas las ciudades",
        "minimum": "Precio mínimo",
        "maximum": "Precio máximo",
        "filtrer": "Filtrar",
        "voir": "Ver anuncio",
        "verifie": "✓ Vendedor verificado"
    }

    textes_fr = {
        "slogan": "Le commerce sans frontières",
        "guinee": "Guinée",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Rechercher un produit...",
        "categories": "Catégories",
        "tous": "Tous",
        "mode": "Mode",
        "electronique": "Électronique",
        "informatique": "Informatique",
        "maison": "Maison",
        "vehicules": "Véhicules",
        "disponibles": "Produits disponibles",
        "filtres_avances": "Filtres avancés",
        "filtres": "Filtres",
        "types": "Tous les types",
        "accessoires": "Accessoires",
        "etats": "Tous les états",
        "neuf": "Neuf",
        "occasion": "Occasion",
        "pointure": "Pointure",
        "pays": "Tous les pays",
        "devises": "Toutes les devises",
        "villes": "Toutes les villes",
        "minimum": "Prix minimum",
        "maximum": "Prix maximum",
        "filtrer": "Filtrer",
        "voir": "Voir l'annonce",
        "verifie": "✓ Vendeur vérifié"
    }
    textes_pt = {
        "slogan": "Comércio sem fronteiras",
        "guinee": "Guiné",
        "sierra_leone": "Serra Leoa",
        "rechercher": "Pesquisar um produto...",
        "categories": "Categorias",
        "tous": "Todos",
        "mode": "Moda",
        "electronique": "Eletrônicos",
        "informatique": "Computadores",
        "maison": "Casa",
        "vehicules": "Veículos",
        "disponibles": "Produtos disponíveis",
        "filtres_avances": "Filtros avançados",
        "filtres": "Filtros",
        "types": "Todos os tipos",
        "accessoires": "Acessórios",
        "etats": "Todos os estados",
        "neuf": "Novo",
        "occasion": "Usado",
        "pointure": "Tamanho do calçado",
        "pays": "Todos os países",
        "devises": "Todas as moedas",
        "villes": "Todas as cidades",
        "minimum": "Preço mínimo",
        "maximum": "Preço máximo",
        "filtrer": "Filtrar",
        "voir": "Ver anúncio",
        "verifie": "✓ Vendedor verificado"
    }

    textes_de = {
        "slogan": "Handel ohne Grenzen",
        "guinee": "Guinea",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Produkt suchen...",
        "categories": "Kategorien",
        "tous": "Alle",
        "mode": "Mode",
        "electronique": "Elektronik",
        "informatique": "Computer",
        "maison": "Haus",
        "vehicules": "Fahrzeuge",
        "disponibles": "Verfügbare Produkte",
        "filtres_avances": "Erweiterte Filter",
        "filtres": "Filter",
        "types": "Alle Typen",
        "accessoires": "Accessoires",
        "etats": "Alle Zustände",
        "neuf": "Neu",
        "occasion": "Gebraucht",
        "pointure": "Schuhgröße",
        "pays": "Alle Länder",
        "devises": "Alle Währungen",
        "villes": "Alle Städte",
        "minimum": "Mindestpreis",
        "maximum": "Höchstpreis",
        "filtrer": "Filtern",
        "voir": "Anzeige ansehen",
        "verifie": "✓ Verifizierter Verkäufer"
    }

    textes_it = {
        "slogan": "Commercio senza frontiere",
        "guinee": "Guinea",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Cerca un prodotto...",
        "categories": "Categorie",
        "tous": "Tutti",
        "mode": "Moda",
        "electronique": "Elettronica",
        "informatique": "Computer",
        "maison": "Casa",
        "vehicules": "Veicoli",
        "disponibles": "Prodotti disponibili",
        "filtres_avances": "Filtri avanzati",
        "filtres": "Filtri",
        "types": "Tutti i tipi",
        "accessoires": "Accessori",
        "etats": "Tutti gli stati",
        "neuf": "Nuovo",
        "occasion": "Usato",
        "pointure": "Numero di scarpe",
        "pays": "Tutti i paesi",
        "devises": "Tutte le valute",
        "villes": "Tutte le città",
        "minimum": "Prezzo minimo",
        "maximum": "Prezzo massimo",
        "filtrer": "Filtra",
        "voir": "Vedi annuncio",
        "verifie": "✓ Venditore verificato"
    }

    textes_zh = {
        "slogan": "无国界贸易",
        "guinee": "几内亚",
        "sierra_leone": "塞拉利昂",
        "rechercher": "搜索商品...",
        "categories": "类别",
        "tous": "全部",
        "mode": "时尚",
        "electronique": "电子产品",
        "informatique": "电脑",
        "maison": "家居",
        "vehicules": "车辆",
        "disponibles": "可用商品",
        "filtres_avances": "高级筛选",
        "filtres": "筛选",
        "types": "所有类型",
        "accessoires": "配饰",
        "etats": "所有状态",
        "neuf": "全新",
        "occasion": "二手",
        "pointure": "鞋码",
        "pays": "所有国家",
        "devises": "所有货币",
        "villes": "所有城市",
        "minimum": "最低价格",
        "maximum": "最高价格",
        "filtrer": "筛选",
        "voir": "查看商品",
        "verifie": "✓ 已验证卖家"
    }

    textes_ar = {
        "slogan": "تجارة بلا حدود",
        "guinee": "غينيا",
        "sierra_leone": "سيراليون",
        "rechercher": "ابحث عن منتج...",
        "categories": "الفئات",
        "tous": "الكل",
        "mode": "الأزياء",
        "electronique": "الإلكترونيات",
        "informatique": "الحواسيب",
        "maison": "المنزل",
        "vehicules": "المركبات",
        "disponibles": "المنتجات المتاحة",
        "filtres_avances": "فلاتر متقدمة",
        "filtres": "الفلاتر",
        "types": "جميع الأنواع",
        "accessoires": "الإكسسوارات",
        "etats": "جميع الحالات",
        "neuf": "جديد",
        "occasion": "مستعمل",
        "pointure": "مقاس الحذاء",
        "pays": "جميع البلدان",
        "devises": "جميع العملات",
        "villes": "جميع المدن",
        "minimum": "السعر الأدنى",
        "maximum": "السعر الأقصى",
        "filtrer": "تصفية",
        "voir": "عرض الإعلان",
        "verifie": "✓ بائع موثّق"
    }

    textes_sw = {
        "slogan": "Biashara bila mipaka",
        "guinee": "Gine",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Tafuta bidhaa...",
        "categories": "Aina",
        "tous": "Zote",
        "mode": "Mitindo",
        "electronique": "Elektroniki",
        "informatique": "Kompyuta",
        "maison": "Nyumbani",
        "vehicules": "Magari",
        "disponibles": "Bidhaa zinazopatikana",
        "filtres_avances": "Vichujio vya hali ya juu",
        "filtres": "Vichujio",
        "types": "Aina zote",
        "accessoires": "Vifaa",
        "etats": "Hali zote",
        "neuf": "Mpya",
        "occasion": "Iliyotumika",
        "pointure": "Ukubwa wa kiatu",
        "pays": "Nchi zote",
        "devises": "Sarafu zote",
        "villes": "Miji yote",
        "minimum": "Bei ya chini",
        "maximum": "Bei ya juu",
        "filtrer": "Chuja",
        "voir": "Tazama tangazo",
        "verifie": "✓ Muuzaji amethibitishwa"
    }

    textes_ha = {
        "slogan": "Kasuwanci ba tare da iyaka ba",
        "guinee": "Gini",
        "sierra_leone": "Saliyo",
        "rechercher": "Nemo kaya...",
        "categories": "Rukuni",
        "tous": "Duka",
        "mode": "Kayan sawa",
        "electronique": "Na'urorin lantarki",
        "informatique": "Kwamfutoci",
        "maison": "Gida",
        "vehicules": "Motoci",
        "disponibles": "Kayayyakin da ake da su",
        "filtres_avances": "Ƙarin matatun bincike",
        "filtres": "Matatun bincike",
        "types": "Duk nau'o'i",
        "accessoires": "Na'urorin haɗi",
        "etats": "Duk yanayi",
        "neuf": "Sabo",
        "occasion": "An yi amfani da shi",
        "pointure": "Girman takalmi",
        "pays": "Duk ƙasashe",
        "devises": "Duk kuɗaɗe",
        "villes": "Duk birane",
        "minimum": "Mafi ƙarancin farashi",
        "maximum": "Mafi girman farashi",
        "filtrer": "Tace",
        "voir": "Duba talla",
        "verifie": "✓ An tabbatar da mai sayarwa"
    }

    textes_yo = {
        "slogan": "Iṣòwò láìsí ààlà",
        "guinee": "Guinea",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Wa ọja kan...",
        "categories": "Àwọn ẹ̀ka",
        "tous": "Gbogbo",
        "mode": "Aṣọ",
        "electronique": "Ẹ̀rọ itanna",
        "informatique": "Kọ̀ǹpútà",
        "maison": "Ilé",
        "vehicules": "Ọkọ̀",
        "disponibles": "Àwọn ọjà tó wà",
        "filtres_avances": "Àlẹ̀mọ́ tó tẹ̀síwájú",
        "filtres": "Àlẹ̀mọ́",
        "types": "Gbogbo irú",
        "accessoires": "Àwọn ohun èlò",
        "etats": "Gbogbo ipò",
        "neuf": "Tuntun",
        "occasion": "Tí a ti lò",
        "pointure": "Ìwọ̀n bàtà",
        "pays": "Gbogbo orílẹ̀-èdè",
        "devises": "Gbogbo owó",
        "villes": "Gbogbo ìlú",
        "minimum": "Owó tó kéré jù",
        "maximum": "Owó tó pọ̀ jù",
        "filtrer": "Ṣe àlẹ̀mọ́",
        "voir": "Wo ìpolówó",
        "verifie": "✓ Olùtajà tí a fọwọ́ sí"
    }

    textes_ff = {
        "slogan": "Julaade e nder ɗuuɗal",
        "guinee": "Gine",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Yiylo jawdi...",
        "categories": "Fedde",
        "tous": "Fof",
        "mode": "Kolte",
        "electronique": "Elektronik",
        "informatique": "Ordinateur",
        "maison": "Galle",
        "vehicules": "Motooji",
        "disponibles": "Jawdi ngonndi",
        "filtres_avances": "Filtres ɓurɗe",
        "filtres": "Filtres",
        "types": "Fof noone",
        "accessoires": "Kawtal",
        "etats": "Fof ɗiɗi",
        "neuf": "Kesum",
        "occasion": "Huuwi",
        "pointure": "Ɓetol koyɗe",
        "pays": "Leyɗe fof",
        "devises": "Kuuɗe fof",
        "villes": "Wurooji fof",
        "minimum": "Jooni ɓuri famɗude",
        "maximum": "Jooni ɓuri heewde",
        "filtrer": "Suɓo",
        "voir": "Yiy anndinal",
        "verifie": "✓ Julaaɗo ƴeewtaama"
    }

    textes_wo = {
        "slogan": "Jaayandoo ci kaw",
        "guinee": "Ginne",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Seet al...",
        "categories": "Xeet yi",
        "tous": "Yépp",
        "mode": "Yére",
        "electronique": "Elektronik",
        "informatique": "Ordinateer",
        "maison": "Kër",
        "vehicules": "Woto yi",
        "disponibles": "Al yi am",
        "filtres_avances": "Tànneef yu gën",
        "filtres": "Tànneef",
        "types": "Xeet yépp",
        "accessoires": "Jumtukaay yi",
        "etats": "Yaram yépp",
        "neuf": "Bees",
        "occasion": "Jëfandikoo nañu ko",
        "pointure": "Rëyaayu dàll",
        "pays": "Réew yépp",
        "devises": "Xaalis yépp",
        "villes": "Dëkk yépp",
        "minimum": "Njëg mi gën a néew",
        "maximum": "Njëg mi gën a réy",
        "filtrer": "Tànn",
        "voir": "Xool li ñu jaay",
        "verifie": "✓ Jaaykat bu wóor"
    }

    textes_bm = {
        "slogan": "Jago laɲini tɛ",
        "guinee": "Gine",
        "sierra_leone": "Sierra Leone",
        "rechercher": "Fɛn ɲini...",
        "categories": "Dɔgɔkunw",
        "tous": "Bɛɛ",
        "mode": "Faani",
        "electronique": "Elektroniki",
        "informatique": "Oridinatɛri",
        "maison": "So",
        "vehicules": "Mobiliw",
        "disponibles": "Fɛn minnu bɛ yen",
        "filtres_avances": "Filitiri ɲumanw",
        "filtres": "Filitiriw",
        "types": "Cɛsiri bɛɛ",
        "accessoires": "Fɛn nataw",
        "etats": "Ladaw bɛɛ",
        "neuf": "Kura",
        "occasion": "Baarakɛlen",
        "pointure": "Taa dɔgɔya",
        "pays": "Jamana bɛɛ",
        "devises": "Wari bɛɛ",
        "villes": "Dugu bɛɛ",
        "minimum": "Sɔngɔ fitini",
        "maximum": "Sɔngɔ bonya",
        "filtrer": "Filitiri",
        "voir": "Fɛn lajɛ",
        "verifie": "✓ Feerela lajɛra"
    }

    textes_kri = {
        "slogan": "Trade witout border",
        "guinee": "Guinea",
        "sierra_leone": "Salone",
        "rechercher": "Luk fo wan prodɔkt...",
        "categories": "Kategoris",
        "tous": "Ol",
        "mode": "Fashin",
        "electronique": "Elektronik",
        "informatique": "Kompita",
        "maison": "Ous",
        "vehicules": "Motoka",
        "disponibles": "Prodɔkt dɛn we de",
        "filtres_avances": "Mɔr filtah dɛn",
        "filtres": "Filtah dɛn",
        "types": "Ol kain",
        "accessoires": "Aksɛsori dɛn",
        "etats": "Ol kondishɔn dɛn",
        "neuf": "Nyu",
        "occasion": "Yuz",
        "pointure": "Shu saiz",
        "pays": "Ol kontri dɛn",
        "devises": "Ol mani dɛn",
        "villes": "Ol siti dɛn",
        "minimum": "Lɔwest prais",
        "maximum": "Haidest prais",
        "filtrer": "Filtah",
        "voir": "Luk di post",
        "verifie": "✓ Sɛlɛr we don pas verifikeshɔn"
    }

    dictionnaires_langues = {
        "fr": textes_fr,
        "en": textes_en,
        "es": textes_es,
        "pt": textes_pt,
        "de": textes_de,
        "it": textes_it,
        "zh": textes_zh,
        "ar": textes_ar,
        "sw": textes_sw,
        "ha": textes_ha,
        "yo": textes_yo,
        "ff": textes_ff,
        "wo": textes_wo,
        "bm": textes_bm,
        "kri": textes_kri
    }

    textes = dictionnaires_langues.get(langue, textes_fr)

    resultat = supabase.table("products").select("*").order("id", desc=True).execute()
    annonces = resultat.data
    produits_html = ""

    for a in annonces:
        identifiant = a.get("id")
        vendeur_id = a.get("user_id")

        vendeur_verifie = False

        if vendeur_id:
            try:
                profil_vendeur = supabase.table(
                    "profiles"
                ).select(
                    "seller_verified"
                ).eq(
                    "id", vendeur_id
                ).execute()

                if profil_vendeur.data:
                    vendeur_verifie = bool(
                        profil_vendeur.data[0].get("seller_verified")
                    )

            except Exception as erreur:
                print("Erreur badge vendeur :", repr(erreur))

        badge_vendeur_html = (
            '<span style="display:inline-block;margin:0 10px;'
            'background:#e5f0ff;color:#1456a0;padding:5px 9px;'
            'border-radius:15px;font-size:12px;font-weight:bold;">'
            f'{textes["verifie"]}</span>'
            if vendeur_verifie else ""
        )

        nom = a.get("name")
        categorie = a.get("category") or ""
        etat = a.get("state") or ""
        prix = a.get("price")
        devise = a.get("currency")
        pays = a.get("country")
        ville = a.get("city")
        taille = a.get("size") or ""
        boutique = a.get("shop")
        photo = a.get("photo")

        nom = html_lib.escape(str(nom))
        categorie = html_lib.escape(str(categorie or ""))
        etat = html_lib.escape(str(etat or ""))
        devise = html_lib.escape(str(devise or ""))
        pays = html_lib.escape(str(pays or ""))
        ville = html_lib.escape(str(ville or ""))
        taille = html_lib.escape(str(taille or ""))
        boutique = html_lib.escape(str(boutique or ""))
        photo = html_lib.escape(str(photo or ""))

        prix_affiche = f"{prix:,.0f}".replace(",", " ")
        categorie_affichee = categorie
        etat_affiche = etat
        pays_affiche = pays

        categories_traduites = {
            "en": {
                "véhicules": "Vehicles",
                "vêtement": "Clothing",
                "maison": "Home",
                "cosmétique": "Cosmetics",
                "alimentation": "Food",
                "électronique": "Electronics",
                "accessoires": "Accessories"
            },
            "es": {
                "véhicules": "Vehículos",
                "vêtement": "Ropa",
                "maison": "Hogar",
                "cosmétique": "Cosméticos",
                "alimentation": "Alimentos",
                "électronique": "Electrónica",
                "accessoires": "Accesorios"
            },
            "pt": {
                "véhicules": "Veículos",
                "vêtement": "Roupas",
                "maison": "Casa",
                "cosmétique": "Cosméticos",
                "alimentation": "Alimentos",
                "électronique": "Eletrônicos",
                "accessoires": "Acessórios"
            },
            "de": {
                "véhicules": "Fahrzeuge",
                "vêtement": "Kleidung",
                "maison": "Haus",
                "cosmétique": "Kosmetik",
                "alimentation": "Lebensmittel",
                "électronique": "Elektronik",
                "accessoires": "Accessoires"
            },
            "it": {
                "véhicules": "Veicoli",
                "vêtement": "Abbigliamento",
                "maison": "Casa",
                "cosmétique": "Cosmetici",
                "alimentation": "Alimentari",
                "électronique": "Elettronica",
                "accessoires": "Accessori"
            },
            "zh": {
                "véhicules": "车辆",
                "vêtement": "服装",
                "maison": "家居",
                "cosmétique": "化妆品",
                "alimentation": "食品",
                "électronique": "电子产品",
                "accessoires": "配饰"
            },
            "ar": {
                "véhicules": "المركبات",
                "vêtement": "الملابس",
                "maison": "المنزل",
                "cosmétique": "مستحضرات التجميل",
                "alimentation": "الأغذية",
                "électronique": "الإلكترونيات",
                "accessoires": "الإكسسوارات"
            },
            "sw": {
                "véhicules": "Magari",
                "vêtement": "Nguo",
                "maison": "Nyumbani",
                "cosmétique": "Vipodozi",
                "alimentation": "Chakula",
                "électronique": "Elektroniki",
                "accessoires": "Vifaa"
            },
            "ha": {
                "véhicules": "Motoci",
                "vêtement": "Tufafi",
                "maison": "Gida",
                "cosmétique": "Kayan kwalliya",
                "alimentation": "Abinci",
                "électronique": "Na'urorin lantarki",
                "accessoires": "Na'urorin haɗi"
            },
            "yo": {
                "véhicules": "Ọkọ̀",
                "vêtement": "Aṣọ",
                "maison": "Ilé",
                "cosmétique": "Ohun ìpara",
                "alimentation": "Oúnjẹ",
                "électronique": "Ẹ̀rọ itanna",
                "accessoires": "Àwọn ohun èlò"
            },
            "ff": {
                "véhicules": "Motooji",
                "vêtement": "Kolte",
                "maison": "Galle",
                "cosmétique": "Cosmetique",
                "alimentation": "Ñamri",
                "électronique": "Elektronik",
                "accessoires": "Kawtal"
            },
            "wo": {
                "véhicules": "Woto yi",
                "vêtement": "Yére yi",
                "maison": "Kër",
                "cosmétique": "Lëf yu rafet",
                "alimentation": "Lekkat yi",
                "électronique": "Elektronik",
                "accessoires": "Jumtukaay yi"
            },
            "bm": {
                "véhicules": "Mobiliw",
                "vêtement": "Faani",
                "maison": "So",
                "cosmétique": "Kɔlɔsi fɛn",
                "alimentation": "Dumuni",
                "électronique": "Elektroniki",
                "accessoires": "Fɛn nataw"
            },
            "kri": {
                "véhicules": "Motoka dɛn",
                "vêtement": "Klɔt dɛn",
                "maison": "Ous",
                "cosmétique": "Makɛ op",
                "alimentation": "It dɛn",
                "électronique": "Elektronik",
                "accessoires": "Aksɛsori dɛn"
            }
        }

        etats_traduits = {
            "en": {"neuf": "New", "occasion": "Used"},
            "es": {"neuf": "Nuevo", "occasion": "Usado"},
            "pt": {"neuf": "Novo", "occasion": "Usado"},
            "de": {"neuf": "Neu", "occasion": "Gebraucht"},
            "it": {"neuf": "Nuovo", "occasion": "Usato"},
            "zh": {"neuf": "全新", "occasion": "二手"},
            "ar": {"neuf": "جديد", "occasion": "مستعمل"},
            "sw": {"neuf": "Mpya", "occasion": "Iliyotumika"},
            "ha": {"neuf": "Sabo", "occasion": "An yi amfani da shi"},
            "yo": {"neuf": "Tuntun", "occasion": "Tí a ti lò"},
            "ff": {"neuf": "Kesum", "occasion": "Huuwi"},
            "wo": {"neuf": "Bees", "occasion": "Jëfandikoo nañu ko"},
            "bm": {"neuf": "Kura", "occasion": "Baarakɛlen"},
            "kri": {"neuf": "Nyu", "occasion": "Yuz"}
        }

        pays_traduits = {
            "en": {"guinée": "Guinea", "sierra leone": "Sierra Leone"},
            "es": {"guinée": "Guinea", "sierra leone": "Sierra Leona"},
            "pt": {"guinée": "Guiné", "sierra leone": "Serra Leoa"},
            "de": {"guinée": "Guinea", "sierra leone": "Sierra Leone"},
            "it": {"guinée": "Guinea", "sierra leone": "Sierra Leone"},
            "zh": {"guinée": "几内亚", "sierra leone": "塞拉利昂"},
            "ar": {"guinée": "غينيا", "sierra leone": "سيراليون"},
            "sw": {"guinée": "Gine", "sierra leone": "Sierra Leone"},
            "ha": {"guinée": "Gini", "sierra leone": "Saliyo"},
            "yo": {"guinée": "Guinea", "sierra leone": "Sierra Leone"},
            "ff": {"guinée": "Gine", "sierra leone": "Sierra Leone"},
            "wo": {"guinée": "Ginne", "sierra leone": "Sierra Leone"},
            "bm": {"guinée": "Gine", "sierra leone": "Sierra Leone"},
            "kri": {"guinée": "Guinea", "sierra leone": "Salone"}
        }

        categorie_affichee = categories_traduites.get(
            langue, {}
        ).get(categorie.lower(), categorie)

        etat_affiche = etats_traduits.get(
            langue, {}
        ).get(etat.lower(), etat)

        pays_affiche = pays_traduits.get(
            langue, {}
        ).get(pays.lower(), pays)

        if photo:
            image = f'<img src="{photo}" alt="{nom}">'
        else:
            image = "📦"
        couleur_badge = "#087b48" if etat.lower() == "neuf" else "#ea580c"
        produits_html += f"""
        <div class="product">
            <div class="photo" style="position:relative;">
    {image}
    <span style="position:absolute;top:10px;left:10px;background:{couleur_badge};color:white;padding:5px 10px;border-radius:6px;font-size:12px;font-weight:bold;">
        {etat_affiche}
    </span>
</div>
            <h3>{nom}</h3>
            {badge_vendeur_html}
            <p>{categorie_affichee}</p>
            <p>{etat_affiche}</p>
            <p>{taille}</p>
            <p class="price">{prix_affiche} {devise}</p>
            <p class="currency">{devise}</p>
            <p class="seller">{boutique} · {ville} · {pays_affiche}</p>
            <a href="/produit/{identifiant}" style="display:block;margin:10px;padding:10px;background:#123b70;color:white;text-align:center;text-decoration:none;border-radius:7px;">__VOIR__</a>
        </div>
        """

    page = """
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>MY MARKET - MY BUSINESS GLOBAL</title>
        <style>
            body {
                margin: 0;
                font-family: Arial, sans-serif;
                background: #f4f6f9;
                color: #222;
            }
            header {
                background: #123b70;
                color: white;
                padding: 22px 16px;
                text-align: center;
            }
            .search {
                width: 90%;
                max-width: 500px;
                padding: 14px;
                border: none;
                border-radius: 8px;
                margin-top: 12px;
                font-size: 16px;
            }
            main { padding: 18px; }
            .categories {
                display: flex;
                gap: 10px;
                overflow-x: auto;
                padding-bottom: 15px;
            }
            .category {
                background: white;
                padding: 12px 18px;
                border-radius: 20px;
                white-space: nowrap;
            }
            .products {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
}

@media (max-width: 600px) {
    .products {
        grid-template-columns: 1fr;
    }

    .photo {
        height: 240px;
    }
}
            .product {
    background: white;
    border-radius: 16px;
    overflow: hidden;
    padding-bottom: 16px;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.product:hover {
    transform: translateY(-3px);
    box-shadow: 0 7px 20px rgba(0, 0, 0, 0.12);
}
            .photo {
    height: 190px;
    background: #f1f4f8;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 42px;
    overflow: hidden;
}

.photo img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}
            
            .product h3 {
    margin: 12px 10px 8px;
    font-size: 16px;
    line-height: 1.4;
}

.product p {
    margin: 8px 10px;
    font-size: 14px;
}

.price {
    color: #087b48;
    font-weight: 800;
    font-size: 19px !important;
    margin-top: 12px;
}
            .seller {
                color: #666;
                font-size: 13px;
            }
            button {
    margin: 0 10px;
    padding: 12px 18px;
    border: none;
    border-radius: 9px;
    background: #1456a0;
    color: white;
    font-weight: bold;
    font-size: 14px;
    cursor: pointer;
    transition: background 0.2s ease;
}

button:hover {
    background: #0d3d75;
}
            .filters {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                margin-bottom: 20px;
            }
            .filters input, .filters select {
                padding: 10px;
                max-width: 100%;
            }
        </style>
    </head>
    <body onload="filterProducts(); applyCategoryFromUrl()">
        <header>
            <h1>MY MARKET</h1>
            <p>__SLOGAN__</p>
            <input class="search" id="search"
    placeholder="__RECHERCHER__"
    value="__RECHERCHE__"
    oninput="filterProducts()">
        </header>

        <main>
            <h2>__CATEGORIES__</h2>
            <div class="categories">
            <div class="category">__TOUS__</div>
<a class="category" href="/market?categorie=Mode">__MODE__</a>
<a class="category" href="/market?categorie=Électronique">__ELECTRONIQUE__</a>
<div class="category">__INFORMATIQUE__</div>
<div class="category">__MAISON__</div>
<div class="category">__VEHICULES__</div>
            </div>
            <h2>__DISPONIBLES__</h2>

            <details style="margin-bottom:20px;">
    <summary style="font-weight:bold;padding:12px;background:white;border-radius:8px;cursor:pointer;">
        __FILTRES_AVANCES__.
    </summary>
    <h2>__FILTRES__</h2>
    <div class="filters">
                <select id="type">
                    <option value="">__TYPES__</option>
                    <option value="Mode">__MODE__</option>
                    <option value="Accessoires">__ACCESSOIRES__</option>
                    <option value="Électronique">__ELECTRONIQUE__</option>
                </select>

                <select id="etat">
                    <option value="">__ETATS__</option>
                    <option value="Neuf">__NEUF__</option>
                    <option value="Occasion">__OCCASION__</option>
                </select>

                <input id="pointure" type="text" placeholder="__POINTURE__">

                <select id="pays">
                    <option value="">__PAYS__</option>
                    <option value="Guinée">__GUINEE__</option>
<option value="Sierra Leone">__SIERRA_LEONE__</option>
                </select>

                <select id="devise">
                    <option value="">__DEVISES__</option>
                    <option value="GNF">GNF</option>
                    <option value="SLE">SLE</option>
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                </select>

                <select id="ville">
                    <option value="">__VILLES__</option>
                    <optgroup label="__GUINEE__">
                        <option value="Conakry">Conakry</option>
                        <option value="Nzérékoré">Nzérékoré</option>
                        <option value="Beyla">Beyla</option>
                        <option value="Kindia">Kindia</option>
                        <option value="Labé">Labé</option>
                        <option value="Kankan">Kankan</option>
                        <option value="Mamou">Mamou</option>
                        <option value="Boké">Boké</option>
                        <option value="Faranah">Faranah</option>
                        <option value="Guéckédou">Guéckédou</option>
                        <option value="Kissidougou">Kissidougou</option>
                        <option value="Siguiri">Siguiri</option>
                        <option value="Macenta">Macenta</option>
                        <option value="Lola">Lola</option>
                    </optgroup>
                    <optgroup label="__SIERRA_LEONE__">
                        <option value="Freetown">Freetown</option>
                        <option value="Bo">Bo</option>
                        <option value="Kenema">Kenema</option>
                        <option value="Makeni">Makeni</option>
                        <option value="Koidu">Koidu</option>
                        <option value="Port Loko">Port Loko</option>
                        <option value="Waterloo">Waterloo</option>
                    </optgroup>
                </select>

                <input id="min" type="number" placeholder="__MINIMUM__">
                <input id="max" type="number" placeholder="__MAXIMUM__">
                <button onclick="applyFilters()">__FILTRER__</button>
            </div>
            </details>

            <div class="products" id="products">
                <!-- PRODUITS_DYNAMIQUES -->

                
            </div>
        </main>

        <script>
            
function filterProducts() {
    const query = document.getElementById("search").value
        .trim().toLowerCase();

    document.querySelectorAll("#products .product").forEach(product => {
        const nom = product.querySelector("h3")?.innerText.toLowerCase() || "";

product.style.display =
    query !== "" && nom.includes(query) ? "" : "none";
    });
}


            function applyFilters() {
                const type = document.getElementById("type").value.toLowerCase();
                const etat = document.getElementById("etat").value.toLowerCase();
                const pointure = document.getElementById("pointure").value.toLowerCase();
                const pays = document.getElementById("pays").value.toLowerCase();
                const devise = document.getElementById("devise").value.toLowerCase();
                const ville = document.getElementById("ville").value.toLowerCase();
                const min = Number(document.getElementById("min").value) || 0;
                const max = Number(document.getElementById("max").value) || Infinity;

                document.querySelectorAll(".product").forEach(card => {
                    const texte = card.innerText.toLowerCase();
                    const deviseProduit = card.querySelector(".currency")?.innerText.trim().toLowerCase() || "";
                    const prix = Number((card.querySelector(".price")?.innerText || "").replace(/[^\d]/g, "")) || 0;

                    const ok =
                        (!type || texte.includes(type)) &&
                        (!etat || texte.includes(etat)) &&
                        (!pointure || texte.includes(pointure)) &&
                        (!pays || texte.includes(pays)) &&
                        (!devise || deviseProduit === devise) &&
                        (!ville || texte.includes(ville)) &&
                        prix >= min && prix <= max;

                    card.style.display = ok ? "" : "none";
                });
            }
            function applyCategoryFromUrl() {
                const params = new URLSearchParams(window.location.search);
                const categorie = params.get("categorie");

                if (categorie) {
                    document.getElementById("type").value = categorie;
                    applyFilters();
                }
            }
        </script>
    </body>
    </html>
    """
    page = page.replace(
        '<html lang="fr">',
        f'<html lang="{langue}" dir="{"rtl" if langue == "ar" else "ltr"}">'
    )

    page = page.replace("<!-- PRODUITS_DYNAMIQUES -->", produits_html)

    recherche_securisee = html_lib.escape(q, quote=True)
    page = page.replace("__RECHERCHE__", recherche_securisee)

    remplacements = {
        "__SLOGAN__": textes["slogan"],
        "__RECHERCHER__": textes["rechercher"],
        "__CATEGORIES__": textes["categories"],
        "__TOUS__": textes["tous"],
        "__MODE__": textes["mode"],
        "__ELECTRONIQUE__": textes["electronique"],
        "__INFORMATIQUE__": textes["informatique"],
        "__MAISON__": textes["maison"],
        "__VEHICULES__": textes["vehicules"],
        "__DISPONIBLES__": textes["disponibles"],
        "__FILTRES_AVANCES__": textes["filtres_avances"],
        "__FILTRES__": textes["filtres"],
        "__TYPES__": textes["types"],
        "__ACCESSOIRES__": textes["accessoires"],
        "__ETATS__": textes["etats"],
        "__NEUF__": textes["neuf"],
        "__OCCASION__": textes["occasion"],
        "__POINTURE__": textes["pointure"],
        "__PAYS__": textes["pays"],
        "__GUINEE__": textes["guinee"],
        "__SIERRA_LEONE__": textes["sierra_leone"],
        "__DEVISES__": textes["devises"],
        "__VILLES__": textes["villes"],
        "__MINIMUM__": textes["minimum"],
        "__MAXIMUM__": textes["maximum"],
        "__FILTRER__": textes["filtrer"],
        "__VOIR__": textes["voir"]
    }

    for marqueur, traduction in remplacements.items():
        page = page.replace(
            marqueur,
            html_lib.escape(traduction)
        )

    return HTMLResponse(page)


@app.get("/publier", response_class=HTMLResponse)
def publier():
    return """
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Publier une annonce - MY BUSINESS GLOBAL</title>
        <style>
            body {font-family:Arial;background:#f4f7fb;padding:15px;}
            form {max-width:600px;margin:auto;background:white;padding:20px;border-radius:12px;}
            input,select,textarea {
                width:100%;padding:12px;margin:7px 0 15px;
                box-sizing:border-box;border:1px solid #ccc;border-radius:7px;
            }
            label {font-weight:bold;}
            h1 {text-align:center;}
            button {width:100%;padding:14px;background:#087f5b;color:white;
                border:0;border-radius:8px;font-size:17px;}
            .champ {display:none;}
        </style>
    </head>
    <body>
        <h1>Publier une annonce</h1>

        <form action="/publier" method="post" enctype="multipart/form-data">

            <label>Photo</label>
            <input type="file" name="photo" accept="image/*" required>

            <label>Type d'annonce</label>
            <select name="category" id="category" required>
                <option value="">Choisir une catégorie</option>
                <option value="Parcelle">Parcelle / Terrain</option>
                <option value="Vêtement">Vêtement</option>
                <option value="Maison">Maison</option>
                <option value="Cosmétique">Produit cosmétique</option>
                <option value="Alimentation">Nourriture / Aliment</option>
                <option value="Électronique">Électronique</option>
                <option value="Accessoires">Accessoires</option>
                <option value="Véhicules">Véhicules</option>
                </select>
            <label>Nom de l'annonce</label>
            <input type="text" name="name" required>

            <div id="parcelle" class="champ">
                <h3>Caractéristiques du terrain</h3>
                <label>Superficie (m²)</label>
                <input type="number" name="superficie" min="0">
                <label>Type de terrain</label>
                <select name="type_terrain">
                    <option value="">Choisir</option>
                    <option>Habitation</option>
                    <option>Agricole</option>
                    <option>Commercial</option>
                </select>
                <label>Document foncier</label>
                <select name="document_foncier">
                    <option value="">Choisir</option>
                    <option>Titre foncier</option>
                    <option>Attestation</option>
                    <option>Autre document</option>
                    <option>Aucun document</option>
                </select>
            </div>

            <div id="vetement" class="champ">
                <h3>Caractéristiques du vêtement</h3>
                <label>Pour qui ?</label>
                <select name="genre_vetement">
                    <option value="">Choisir</option>
                    <option>Homme</option>
                    <option>Femme</option>
                    <option>Enfant</option>
                </select>
                <label>Taille</label>
                <input type="text" name="taille_vetement" placeholder="S, M, L, XL...">
                <label>Couleur</label>
                <input type="text" name="couleur">
                <label>Matière</label>
                <input type="text" name="matiere">
            </div>

            
<div id="maison" class="champ">
    <h3>Caractéristiques de la maison</h3>

    <label>Type de transaction</label>
    <select name="transaction_maison">
        <option value="">Choisir</option>
        <option>Vente</option>
        <option>Location</option>
    </select>

    <label>Nombre de chambres</label>
    <input type="number" name="chambres" min="0">

    <label>Nombre de salles de bain</label>
    <input type="number" name="salles_bain" min="0">

    <label>Nombre de salons</label>
    <input type="number" name="salons" min="0">

    <label>Superficie de la maison (m²)</label>
    <input type="number" name="maison_superficie" min="0">

    <label>Nombre d'étages</label>
    <input type="number" name="etages" min="0">

    <label>Garage</label>
    <select name="garage">
        <option value="">Choisir</option>
        <option>Oui</option>
        <option>Non</option>
    </select>
</div>


            <div id="cosmetique" class="champ">
                <h3>Caractéristiques du cosmétique</h3>
                <label>Marque</label>
                <input type="text" name="marque">
                <label>Type de produit</label>
                <input type="text" name="type_cosmetique">
                <label>Contenance</label>
                <input type="text" name="contenance">
                <label>Type de peau</label>
                <select name="type_peau">
                    <option value="">Choisir</option>
                    <option>Tous types</option>
                    <option>Peau sèche</option>
                    <option>Peau grasse</option>
                    <option>Peau mixte</option>
                </select>
                <label>Date d'expiration</label>
                <input type="date" name="expiration">
            </div>

            <div id="alimentation" class="champ">
                <h3>Caractéristiques alimentaires</h3>
                <label>Type d'aliment</label>
                <input type="text" name="type_aliment">
                <label>Quantité / Poids</label>
                <input type="text" name="quantite">
                <label>État</label>
                <select name="etat_aliment">
                    <option value="">Choisir</option>
                    <option>Frais</option>
                    <option>Préparé</option>
                    <option>Emballé</option>
                </select>
                <label>Date de péremption</label>
                <input type="date" name="peremption">
                <label>Conservation</label>
                <input type="text" name="conservation">
            </div>
            
<div id="vehicules" class="champ">
    <h3>Caractéristiques du véhicule</h3>
        <label>Photos supplémentaires du véhicule (8 maximum)</label>
    <input
        type="file"
        name="photos"
        accept="image/jpeg,image/png,image/webp"
        multiple
    >
    <p>Ajoutez des photos de l'avant, de l'arrière, de l'intérieur, du moteur et du coffre.</p>

    <label>Type de véhicule</label>
    <select name="type_vehicule">
        <option value="">Choisir</option>
        <option>Voiture</option>
        <option>Moto</option>
        <option>Camion</option>
        <option>Bus</option>
        <option>Véhicule utilitaire</option>
    </select>

    <label>Marque</label>
    <input type="text" name="marque_vehicule">

    <label>Modèle</label>
    <input type="text" name="modele_vehicule">

    <label>Année</label>
    <input type="number" name="annee_vehicule" min="1900">

    <label>Kilométrage (km)</label>
    <input type="number" name="kilometrage" min="0">

    <label>Carburant</label>
    <select name="carburant">
        <option value="">Choisir</option>
        <option>Essence</option>
        <option>Diesel</option>
        <option>Électrique</option>
        <option>Hybride</option>
    </select>

    <label>Boîte de vitesse</label>
    <select name="boite_vitesse">
        <option value="">Choisir</option>
        <option>Manuelle</option>
        <option>Automatique</option>
    </select>

    <label>Nombre de portes</label>
    <input type="number" name="portes" min="0">
</div>


            
<div id="commun">
    <label>État général</label>
    <select name="state" required>
        <option value="Neuf">Neuf</option>
        <option value="Occasion">Occasion</option>
    </select>

    <label>Prix</label>
    <input type="number" name="price" min="0" step="0.01" required>

    <label>Devise</label>
    <select name="currency">
        <option value="GNF">GNF</option>
        <option value="SLE">SLE</option>
        <option value="USD">USD</option>
        <option value="EUR">EUR</option>
    </select>

    <label>Pays</label>
    <select name="country">
        <option>Guinée</option>
        <option>Sierra Leone</option>
    </select>

    <label>Ville</label>
    <input type="text" name="city" required>

    <div id="champ_taille">
        <label>Taille ou pointure (si applicable)</label>
        <input type="text" name="size">
    </div>

    <div id="champ_boutique">
        <label>Nom de la boutique</label>
        <input type="text" name="shop">
    </div>

    <label>Description supplémentaire</label>
    <textarea name="description" rows="4"></textarea>
</div>


            <button type="submit">Publier l'annonce</button>
        </form>
        
        <script>
        alert("JavaScript MY BUSINESS fonctionne !");
const categorie = document.getElementById("category");

const sections = {
    "Parcelle": "parcelle",
    "Vêtement": "vetement",
    "Maison": "maison",
    "Cosmétique": "cosmetique",
    "Alimentation": "alimentation",
    "Électronique": null,
    "Accessoires": null,
    "Véhicules": "vehicules"
};


function afficherChamps() {
    document.querySelectorAll(".champ").forEach(function(section) {
        section.style.display = "none";
    });

    const id = sections[categorie.value];

    if (id) {
        document.getElementById(id).style.display = "block";
    }
    document.getElementById("vehicules").style.display =
        categorie.value === "Véhicules" ? "block" : "none";

    // Masquer la taille sauf pour les vêtements et accessoires
    const champTaille = document.getElementById("champ_taille");
    champTaille.style.display =
        ["Vêtement", "Accessoires"].includes(categorie.value)
        ? "block" : "none";

    // Masquer la boutique pour les parcelles et les maisons
    const champBoutique = document.getElementById("champ_boutique");
    champBoutique.style.display =
        ["Parcelle", "Maison", "Véhicules"].includes(categorie.value)
        ? "none" : "block";
}

categorie.onchange = afficherChamps;

afficherChamps();


        </script>
    </body>
    </html>
    """




@app.post("/publier", response_class=HTMLResponse)
async def enregistrer_annonce(
    request: Request,
    name: str = Form(...),
    category: str = Form(...),
    state: str = Form(...),
    price: float = Form(...),
    currency: str = Form(...),
    country: str = Form(...),
    city: str = Form(...),
    size: str = Form(""),
    shop: str = Form(""),
    description: str = Form(""),

    superficie: str = Form(""),
    type_terrain: str = Form(""),
    document_foncier: str = Form(""),

    genre_vetement: str = Form(""),
    taille_vetement: str = Form(""),
    couleur: str = Form(""),
    matiere: str = Form(""),

    transaction_maison: str = Form(""),
    chambres: str = Form(""),
    salles_bain: str = Form(""),
    salons: str = Form(""),
    maison_superficie: str = Form(""),
    etages: str = Form(""),
    garage: str = Form(""),

    marque: str = Form(""),
    type_cosmetique: str = Form(""),
    contenance: str = Form(""),
    type_peau: str = Form(""),
    expiration: str = Form(""),

    type_aliment: str = Form(""),
    quantite: str = Form(""),
    etat_aliment: str = Form(""),
    peremption: str = Form(""),
    conservation: str = Form(""),
    type_vehicule: str = Form(""),
    marque_vehicule: str = Form(""),
    modele_vehicule: str = Form(""),
    annee_vehicule: str = Form(""),
    kilometrage: str = Form(""),
    carburant: str = Form(""),
    boite_vitesse: str = Form(""),
    portes: str = Form(""),

    photo: UploadFile = File(...),
    photos: list[UploadFile] = File(default=[]),
):
    user_id = request.session.get("user_id")

    if not user_id:
        return RedirectResponse("/connexion", status_code=303)

    if not photo.content_type or not photo.content_type.startswith("image/"):
        return HTMLResponse("Veuillez choisir une image valide.", status_code=400)

    extension = Path(photo.filename or "").suffix.lower()

    if extension not in [".jpg", ".jpeg", ".png", ".webp"]:
        return HTMLResponse("Format d'image non accepté.", status_code=400)

    
    filename = str(uuid.uuid4()) + extension

    contenu_photo = await photo.read()

    supabase.storage.from_("product-photos").upload(
        filename,
        contenu_photo,
        file_options={"content-type": photo.content_type}
    )


    photo_url = supabase.storage.from_(
        "product-photos"
    ).get_public_url(filename)

    photo_urls = []

    if category == "Véhicules":
        for photo_extra in photos[:8]:
            if not photo_extra.filename:
                continue

            extension_extra = Path(
                photo_extra.filename
            ).suffix.lower()

            if extension_extra not in [
                ".jpg", ".jpeg", ".png", ".webp"
            ]:
                continue

            if photo_extra.content_type not in [
                "image/jpeg", "image/png", "image/webp"
            ]:
                continue

            nom_photo = str(uuid.uuid4()) + extension_extra
            contenu_extra = await photo_extra.read()

            supabase.storage.from_(
                "product-photos"
            ).upload(
                nom_photo,
                contenu_extra,
                file_options={
                    "content-type": photo_extra.content_type
                }
            )

            url_photo = supabase.storage.from_(
                "product-photos"
            ).get_public_url(nom_photo)

            photo_urls.append(url_photo)

    details = {
        "description": description
    }

    champs_par_categorie = {
        "Parcelle": [
            "superficie",
            "type_terrain",
            "document_foncier"
        ],
        "Vêtement": [
            "genre_vetement",
            "taille_vetement",
            "couleur",
            "matiere"
        ],
        "Maison": [
            "transaction_maison",
            "chambres",
            "salles_bain",
            "salons",
            "maison_superficie",
            "etages",
            "garage"
        ],
        "Cosmétique": [
            "marque",
            "type_cosmetique",
            "contenance",
            "type_peau",
            "expiration"
        ],
        "Alimentation": [
            "type_aliment",
            "quantite",
            "etat_aliment",
            "peremption",
            "conservation"
        ],
        "Véhicules": [
            "type_vehicule",
            "marque_vehicule",
            "modele_vehicule",
            "annee_vehicule",
            "kilometrage",
            "carburant",
            "boite_vitesse",
            "portes"
        ]
    }
    valeurs_formulaire = {
        "superficie": superficie,
        "type_terrain": type_terrain,
        "document_foncier": document_foncier,
        "genre_vetement": genre_vetement,
        "taille_vetement": taille_vetement,
        "couleur": couleur,
        "matiere": matiere,
        "transaction_maison": transaction_maison,
        "chambres": chambres,
        "salles_bain": salles_bain,
        "salons": salons,
        "maison_superficie": maison_superficie,
        "etages": etages,
        "garage": garage,
        "marque": marque,
        "type_cosmetique": type_cosmetique,
        "contenance": contenance,
        "type_peau": type_peau,
        "expiration": expiration,
        "type_aliment": type_aliment,
        "quantite": quantite,
        "etat_aliment": etat_aliment,
        "peremption": peremption,
        "conservation": conservation,
        "type_vehicule": type_vehicule,
        "marque_vehicule": marque_vehicule,
        "modele_vehicule": modele_vehicule,
        "annee_vehicule": annee_vehicule,
        "kilometrage": kilometrage,
        "carburant": carburant,
        "boite_vitesse": boite_vitesse,
        "portes": portes
    }


    for champ in champs_par_categorie.get(category, []):
        if valeurs_formulaire.get(champ):
            details[champ] = valeurs_formulaire[champ]

    resultat = supabase.table("products").insert({
    
        "user_id": user_id,
        "name": name,
        "category": category,
        "state": state,
        "price": price,
        "currency": currency,
        "country": country,
        "city": city,
        "size": size,
        "shop": shop,
        "photo": photo_url,
        "photo_urls": photo_urls,
        "details": details
    }).execute()
    try:
        abonnements = supabase.table("push_subscriptions").select(
            "user_id"
        ).execute()

        for ligne in abonnements.data or []:
            destinataire_id = str(ligne.get("user_id"))

            if destinataire_id != str(user_id):
                envoyer_notification_push(
                    destinataire_id,
                    "Nouvelle annonce - MY BUSINESS GLOBAL",
                    f"{name} est disponible sur MY BUSINESS GLOBAL !"
                )

    except Exception as erreur:
        print("Erreur notification nouvelle annonce :", repr(erreur))

    return HTMLResponse("""
        <h1>Annonce enregistrée avec succès !</h1>
        <p>Votre produit est maintenant enregistré.</p>
        <a href="/market">Retour à MY MARKET</a>
    """)


@app.get("/produit/{identifiant}", response_class=HTMLResponse)
def details_produit(identifiant: int, request: Request):
    resultat = supabase.table("products").select("*").eq("id", identifiant).execute()

    if not resultat.data:
        return HTMLResponse("Produit introuvable.", status_code=404)

    produit = resultat.data[0]
    details = produit.get("details") or {}

    langue_cible = obtenir_langue(request)
    anglais = langue_cible == "en"
    espagnol = langue_cible == "es"

    textes_es = {
        "titre": "Detalles del producto",
        "description": "Descripción del producto",
        "prix_original": "Precio original del vendedor",
        "categorie": "Categoría",
        "convertisseur": "Convertidor de divisas",
        "montant": "Importe a convertir",
        "convertir": "Convertir",
        "etat": "Estado",
        "taille": "Talla",
        "vendeur": "Vendedor",
        "profil": "Ver perfil del vendedor",
        "connexion": "Inicia sesión para contactar al vendedor",
        "indisponible": "Contacto del vendedor no disponible.",
        "vous_vendeur": "Eres el vendedor de este anuncio.",
        "contacter": "Contactar al vendedor",
        "ville": "Ciudad",
        "pays": "País",
        "retour": "Volver a MY MARKET",
        "aucune_photo": "No hay fotos disponibles",
        "verifie": "Vendedor verificado",
        "calcul": "Calculando conversión...",
        "conversion_indisponible": "Conversión temporalmente no disponible.",
        "prix_devise": "Precio en tu moneda: ",
        "taux_indisponibles": "Tipos de cambio no disponibles.",
        "montant_invalide": "Introduce un importe válido."
    }

    textes_page = {
        "titre": "Product details" if anglais else "Détails du produit",
        "description": "Product description" if anglais else "Description du produit",
        "prix_original": "Seller's original price" if anglais else "Prix original du vendeur",
        "categorie": "Category" if anglais else "Catégorie",
        "convertisseur": "Currency converter" if anglais else "Convertisseur de devises",
        "montant": "Amount to convert" if anglais else "Montant à convertir",
        "convertir": "Convert" if anglais else "Convertir",
        "etat": "Condition" if anglais else "État",
        "taille": "Size" if anglais else "Pointure / Taille",
        "vendeur": "Seller" if anglais else "Vendeur",
        "profil": "View seller profile" if anglais else "Voir le profil du vendeur",
        "connexion": "Log in to contact the seller" if anglais else "Connectez-vous pour contacter le vendeur",
        "indisponible": "Seller contact unavailable." if anglais else "Contact vendeur indisponible.",
        "vous_vendeur": "You are the seller of this listing." if anglais else "Vous êtes le vendeur de cette annonce.",
        "contacter": "Contact the seller" if anglais else "Contacter le vendeur",
        "ville": "City" if anglais else "Ville",
        "pays": "Country" if anglais else "Pays",
        "retour": "Back to MY MARKET" if anglais else "Retour à MY MARKET",
        "aucune_photo": "No photo available" if anglais else "Aucune photo disponible",
        "verifie": "Verified seller" if anglais else "Vendeur vérifié",
        "calcul": "Calculating conversion..." if anglais else "Calcul de la conversion...",
        "conversion_indisponible": "Conversion temporarily unavailable." if anglais else "Conversion momentanément indisponible.",
        "prix_devise": "Price in your currency: " if anglais else "Prix dans votre devise : ",
        "taux_indisponibles": "Exchange rates unavailable." if anglais else "Taux de change indisponibles.",
        "montant_invalide": "Enter a valid amount." if anglais else "Entrez un montant valide."
    }
    
    textes_pt = {
        "titre": "Detalhes do produto",
        "description": "Descrição do produto",
        "prix_original": "Preço original do vendedor",
        "categorie": "Categoria",
        "convertisseur": "Conversor de moedas",
        "montant": "Valor a converter",
        "convertir": "Converter",
        "etat": "Estado",
        "taille": "Tamanho",
        "vendeur": "Vendedor",
        "profil": "Ver perfil do vendedor",
        "connexion": "Inicie sessão para contactar o vendedor",
        "indisponible": "Contacto do vendedor indisponível.",
        "vous_vendeur": "Você é o vendedor deste anúncio.",
        "contacter": "Contactar o vendedor",
        "ville": "Cidade",
        "pays": "País",
        "retour": "Voltar ao MY MARKET",
        "aucune_photo": "Nenhuma foto disponível",
        "verifie": "Vendedor verificado",
        "calcul": "A calcular conversão...",
        "conversion_indisponible": "Conversão temporariamente indisponível.",
        "prix_devise": "Preço na sua moeda: ",
        "taux_indisponibles": "Taxas de câmbio indisponíveis.",
        "montant_invalide": "Introduza um valor válido."
    }

    textes_de = {
        "titre": "Produktdetails",
        "description": "Produktbeschreibung",
        "prix_original": "Originalpreis des Verkäufers",
        "categorie": "Kategorie",
        "convertisseur": "Währungsrechner",
        "montant": "Umzurechnender Betrag",
        "convertir": "Umrechnen",
        "etat": "Zustand",
        "taille": "Größe",
        "vendeur": "Verkäufer",
        "profil": "Verkäuferprofil ansehen",
        "connexion": "Melden Sie sich an, um den Verkäufer zu kontaktieren",
        "indisponible": "Verkäuferkontakt nicht verfügbar.",
        "vous_vendeur": "Sie sind der Verkäufer dieser Anzeige.",
        "contacter": "Verkäufer kontaktieren",
        "ville": "Stadt",
        "pays": "Land",
        "retour": "Zurück zu MY MARKET",
        "aucune_photo": "Keine Fotos verfügbar",
        "verifie": "Verifizierter Verkäufer",
        "calcul": "Umrechnung wird berechnet...",
        "conversion_indisponible": "Umrechnung vorübergehend nicht verfügbar.",
        "prix_devise": "Preis in Ihrer Währung: ",
        "taux_indisponibles": "Wechselkurse nicht verfügbar.",
        "montant_invalide": "Geben Sie einen gültigen Betrag ein."
    }

    textes_it = {
        "titre": "Dettagli del prodotto",
        "description": "Descrizione del prodotto",
        "prix_original": "Prezzo originale del venditore",
        "categorie": "Categoria",
        "convertisseur": "Convertitore di valuta",
        "montant": "Importo da convertire",
        "convertir": "Converti",
        "etat": "Condizione",
        "taille": "Taglia",
        "vendeur": "Venditore",
        "profil": "Visualizza profilo del venditore",
        "connexion": "Accedi per contattare il venditore",
        "indisponible": "Contatto del venditore non disponibile.",
        "vous_vendeur": "Sei il venditore di questo annuncio.",
        "contacter": "Contatta il venditore",
        "ville": "Città",
        "pays": "Paese",
        "retour": "Torna a MY MARKET",
        "aucune_photo": "Nessuna foto disponibile",
        "verifie": "Venditore verificato",
        "calcul": "Calcolo della conversione...",
        "conversion_indisponible": "Conversione temporaneamente non disponibile.",
        "prix_devise": "Prezzo nella tua valuta: ",
        "taux_indisponibles": "Tassi di cambio non disponibili.",
        "montant_invalide": "Inserisci un importo valido."
    }

    textes_zh = {
        "titre": "商品详情",
        "description": "商品描述",
        "prix_original": "卖家原价",
        "categorie": "类别",
        "convertisseur": "货币转换器",
        "montant": "转换金额",
        "convertir": "转换",
        "etat": "商品状况",
        "taille": "尺寸",
        "vendeur": "卖家",
        "profil": "查看卖家资料",
        "connexion": "登录以联系卖家",
        "indisponible": "卖家联系方式不可用。",
        "vous_vendeur": "您是此商品的卖家。",
        "contacter": "联系卖家",
        "ville": "城市",
        "pays": "国家",
        "retour": "返回 MY MARKET",
        "aucune_photo": "没有可用照片",
        "verifie": "已认证卖家",
        "calcul": "正在计算汇率...",
        "conversion_indisponible": "暂时无法进行货币转换。",
        "prix_devise": "以您的货币计价：",
        "taux_indisponibles": "汇率不可用。",
        "montant_invalide": "请输入有效金额。"
    }

    textes_ar = {
        "titre": "تفاصيل المنتج",
        "description": "وصف المنتج",
        "prix_original": "السعر الأصلي للبائع",
        "categorie": "الفئة",
        "convertisseur": "محول العملات",
        "montant": "المبلغ المراد تحويله",
        "convertir": "تحويل",
        "etat": "الحالة",
        "taille": "المقاس",
        "vendeur": "البائع",
        "profil": "عرض ملف البائع",
        "connexion": "سجل الدخول للتواصل مع البائع",
        "indisponible": "وسيلة الاتصال بالبائع غير متاحة.",
        "vous_vendeur": "أنت بائع هذا الإعلان.",
        "contacter": "اتصل بالبائع",
        "ville": "المدينة",
        "pays": "البلد",
        "retour": "العودة إلى MY MARKET",
        "aucune_photo": "لا توجد صور متاحة",
        "verifie": "بائع موثّق",
        "calcul": "جارٍ حساب التحويل...",
        "conversion_indisponible": "التحويل غير متاح مؤقتًا.",
        "prix_devise": "السعر بعملتك: ",
        "taux_indisponibles": "أسعار الصرف غير متاحة.",
        "montant_invalide": "أدخل مبلغًا صالحًا."
    }

    textes_sw = {
        "titre": "Maelezo ya bidhaa",
        "description": "Maelezo ya bidhaa",
        "prix_original": "Bei ya awali ya muuzaji",
        "categorie": "Kategoria",
        "convertisseur": "Kibadilishaji cha sarafu",
        "montant": "Kiasi cha kubadilisha",
        "convertir": "Badilisha",
        "etat": "Hali",
        "taille": "Ukubwa",
        "vendeur": "Muuzaji",
        "profil": "Tazama wasifu wa muuzaji",
        "connexion": "Ingia ili kuwasiliana na muuzaji",
        "indisponible": "Mawasiliano ya muuzaji hayapatikani.",
        "vous_vendeur": "Wewe ni muuzaji wa tangazo hili.",
        "contacter": "Wasiliana na muuzaji",
        "ville": "Jiji",
        "pays": "Nchi",
        "retour": "Rudi MY MARKET",
        "aucune_photo": "Hakuna picha zinazopatikana",
        "verifie": "Muuzaji aliyethibitishwa",
        "calcul": "Inakokotoa ubadilishaji...",
        "conversion_indisponible": "Ubadilishaji haupatikani kwa sasa.",
        "prix_devise": "Bei katika sarafu yako: ",
        "taux_indisponibles": "Viwango vya ubadilishaji havipatikani.",
        "montant_invalide": "Weka kiasi halali."
    }

    textes_ha = {
        "titre": "Bayanan samfur",
        "description": "Bayanin samfur",
        "prix_original": "Asalin farashin mai sayarwa",
        "categorie": "Rukuni",
        "convertisseur": "Mai canza kuɗi",
        "montant": "Adadin kuɗin da za a canza",
        "convertir": "Canza",
        "etat": "Yanayi",
        "taille": "Girma",
        "vendeur": "Mai sayarwa",
        "profil": "Duba bayanin mai sayarwa",
        "connexion": "Shiga don tuntuɓar mai sayarwa",
        "indisponible": "Ba a samun hanyar tuntuɓar mai sayarwa.",
        "vous_vendeur": "Kai ne mai sayar da wannan talla.",
        "contacter": "Tuntuɓi mai sayarwa",
        "ville": "Birni",
        "pays": "Ƙasa",
        "retour": "Koma MY MARKET",
        "aucune_photo": "Babu hotuna",
        "verifie": "Tabbataccen mai sayarwa",
        "calcul": "Ana lissafin canji...",
        "conversion_indisponible": "Canjin kuɗi baya samuwa na ɗan lokaci.",
        "prix_devise": "Farashi a kuɗinka: ",
        "taux_indisponibles": "Ba a samun farashin canji.",
        "montant_invalide": "Shigar da adadi mai inganci."
    }

    textes_yo = {
        "titre": "Àlàyé ọjà",
        "description": "Àpèjúwe ọjà",
        "prix_original": "Iye atilẹba olùtajà",
        "categorie": "Ẹ̀ka",
        "convertisseur": "Olùyípadà owó",
        "montant": "Iye owó láti yípadà",
        "convertir": "Yípadà",
        "etat": "Ipò",
        "taille": "Ìwọ̀n",
        "vendeur": "Olùtajà",
        "profil": "Wo profaili olùtajà",
        "connexion": "Wọlé láti bá olùtajà sọ̀rọ̀",
        "indisponible": "Kò sí ọ̀nà ìbánisọ̀rọ̀ pẹ̀lú olùtajà.",
        "vous_vendeur": "Ìwọ ni olùtajà ìpolówó yìí.",
        "contacter": "Kàn sí olùtajà",
        "ville": "Ìlú",
        "pays": "Orílẹ̀-èdè",
        "retour": "Padà sí MY MARKET",
        "aucune_photo": "Kò sí àwòrán",
        "verifie": "Olùtajà tí a fìdí rẹ̀ múlẹ̀",
        "calcul": "Ń ṣe ìṣírò ìyípadà...",
        "conversion_indisponible": "Ìyípadà kò sí fún ìgbà díẹ̀.",
        "prix_devise": "Iye owó nínú owó rẹ: ",
        "taux_indisponibles": "Àwọn oṣùwọ̀n owó kò sí.",
        "montant_invalide": "Tẹ iye owó tó tọ́ sílẹ̀."
    }

    textes_ff = {
        "titre": "Hol no feere",
        "description": "Cifagol feere",
        "prix_original": "Jeyaa adii jaayɗo",
        "categorie": "Fedde",
        "convertisseur": "Baylotoowo ceede",
        "montant": "Ɓetol ceede bayleteeɗe",
        "convertir": "Baylu",
        "etat": "Ngel",
        "taille": "Ɓeto",
        "vendeur": "Jaayɗo",
        "profil": "Yiylo profil jaayɗo",
        "connexion": "Naat ngam jokkondiral e jaayɗo",
        "indisponible": "Jokkondiral jaayɗo heɓotaako.",
        "vous_vendeur": "Ko aan jaayɗo ndee ɓatakuru.",
        "contacter": "Jokkondir e jaayɗo",
        "ville": "Wuro",
        "pays": "Leydi",
        "retour": "Rutto MY MARKET",
        "aucune_photo": "Alaa natal",
        "verifie": "Jaayɗo ƴeewtaango",
        "calcul": "Nana hisa baylugol...",
        "conversion_indisponible": "Baylugol heɓotaako jooni.",
        "prix_devise": "Jeyaa e ceede maa: ",
        "taux_indisponibles": "Baylital ceede heɓotaako.",
        "montant_invalide": "Naatnu ɓetol moƴƴol."
    }

    textes_wo = {
        "titre": "Leeral jumtukaay",
        "description": "Nettali jumtukaay",
        "prix_original": "Njëgëlu njëkk jaaykat bi",
        "categorie": "Xeetu jumtukaay",
        "convertisseur": "Jumtukaay soppi xaalis",
        "montant": "Li ngay soppi",
        "convertir": "Soppi",
        "etat": "Nekkin",
        "taille": "Dayo",
        "vendeur": "Jaaykat",
        "profil": "Xool profil jaaykat bi",
        "connexion": "Duggal ngir jokkoo ak jaaykat bi",
        "indisponible": "Jokkoo ak jaaykat bi amul.",
        "vous_vendeur": "Yaa di jaaykat bu ndaje bii.",
        "contacter": "Jokkoo ak jaaykat bi",
        "ville": "Dëkk",
        "pays": "Réew",
        "retour": "Dellusi ci MY MARKET",
        "aucune_photo": "Amul nataal",
        "verifie": "Jaaykat bu ñu seet",
        "calcul": "Nuy waññi soppi...",
        "conversion_indisponible": "Soppi xaalis amul léegi.",
        "prix_devise": "Njëg ci sa xaalis: ",
        "taux_indisponibles": "Taux xaalis yi amul.",
        "montant_invalide": "Dugal xaalis bu baax."
    }

    textes_bm = {
        "titre": "Jumɛn dɔnni",
        "description": "Jumɛn fɔlɔ",
        "prix_original": "Feerebaa ka fɔlɔ sara",
        "categorie": "Kɛlɛ",
        "convertisseur": "Wari yɛlɛma",
        "montant": "Wari hakɛ min bɛ yɛlɛma",
        "convertir": "Yɛlɛma",
        "etat": "Yɔrɔ",
        "taille": "Jɔnya",
        "vendeur": "Feerebaa",
        "profil": "Feerebaa ka kunnafoni lajɛ",
        "connexion": "Don ka feerebaa fɔ",
        "indisponible": "Feerebaa ka kunnafoni tɛ yen.",
        "vous_vendeur": "I ye nin feere la feerebaa ye.",
        "contacter": "Feerebaa fɔ",
        "ville": "Dugu",
        "pays": "Jamana",
        "retour": "Segi MY MARKET la",
        "aucune_photo": "Ja dɔ tɛ yen",
        "verifie": "Feerebaa min sɛgɛsɛgɛra",
        "calcul": "Wari yɛlɛmani bɛ kɛ...",
        "conversion_indisponible": "Wari yɛlɛmani tɛ se ka kɛ sisan.",
        "prix_devise": "Feere sara i ka wari la: ",
        "taux_indisponibles": "Wari yɛlɛmani hakɛ tɛ yen.",
        "montant_invalide": "Don wari hakɛ tiɲɛ."
    }

    textes_kri = {
        "titre": "Product detail dem",
        "description": "Product description",
        "prix_original": "Seller original price",
        "categorie": "Category",
        "convertisseur": "Money converter",
        "montant": "Amount for change",
        "convertir": "Change",
        "etat": "Condition",
        "taille": "Size",
        "vendeur": "Seller",
        "profil": "Look seller profile",
        "connexion": "Log in for contact seller",
        "indisponible": "Seller contact no available.",
        "vous_vendeur": "Na you be seller for dis listing.",
        "contacter": "Contact seller",
        "ville": "City",
        "pays": "Country",
        "retour": "Go back to MY MARKET",
        "aucune_photo": "No photo available",
        "verifie": "Verified seller",
        "calcul": "Di calculate conversion...",
        "conversion_indisponible": "Conversion no available for now.",
        "prix_devise": "Price in your money: ",
        "taux_indisponibles": "Exchange rate no available.",
        "montant_invalide": "Put correct amount."
    }

    dictionnaires_page = {
        "fr": textes_page,
        "en": textes_page,
        "es": textes_es,
        "pt": textes_pt,
        "de": textes_de,
        "it": textes_it,
        "zh": textes_zh,
        "ar": textes_ar,
        "sw": textes_sw,
        "ha": textes_ha,
        "yo": textes_yo,
        "ff": textes_ff,
        "wo": textes_wo,
        "bm": textes_bm,
        "kri": textes_kri
    }

    textes_page = dictionnaires_page.get(langue_cible, textes_page)


    # Description originale du vendeur
    description_originale = str(
        details.get("description") or ""
    ).strip()

    # Langue du vendeur et langue de l'acheteur
    langue_source = details.get(
        "description_language"
    ) or "fr"

    if langue_source not in LANGUES_TRADUCTION:
        langue_source = "fr"

    # Traduction automatique de la description
    description_affichee = obtenir_traduction_produit(
        identifiant,
        description_originale,
        langue_source,
        langue_cible
    )
    
    traductions_description = {
        "en": {
            "très bon état": "Very good condition",
            "bon état": "Good condition",
            "mauvais état": "Poor condition",
            "excellent état": "Excellent condition",
            "neuf": "New",
            "occasion": "Used"
        },
        "es": {
            "très bon état": "Muy buen estado",
            "bon état": "Buen estado",
            "mauvais état": "Mal estado",
            "excellent état": "Excelente estado",
            "neuf": "Nuevo",
            "occasion": "Usado"
        },
        "de": {
            "très bon état": "Sehr guter Zustand",
            "bon état": "Guter Zustand",
            "mauvais état": "Schlechter Zustand",
            "excellent état": "Ausgezeichneter Zustand",
            "neuf": "Neu",
            "occasion": "Gebraucht"
        },
        "it": {
            "très bon état": "Ottime condizioni",
            "bon état": "Buone condizioni",
            "mauvais état": "Cattive condizioni",
            "excellent état": "Condizioni eccellenti",
            "neuf": "Nuovo",
            "occasion": "Usato"
        },
        "pt": {
            "très bon état": "Muito bom estado",
            "bon état": "Bom estado",
            "mauvais état": "Mau estado",
            "excellent état": "Excelente estado",
            "neuf": "Novo",
            "occasion": "Usado"
        },
        "zh": {
            "très bon état": "状况非常好",
            "bon état": "状况良好",
            "mauvais état": "状况较差",
            "excellent état": "状况极佳",
            "neuf": "全新",
            "occasion": "二手"
        },
        "ar": {
            "très bon état": "حالة جيدة جدا",
            "bon état": "حالة جيدة",
            "mauvais état": "حالة سيئة",
            "excellent état": "حالة ممتازة",
            "neuf": "جديد",
            "occasion": "مستعمل"
        },
        "fr": {
            "très bon état": "Très bon état",
            "bon état": "Bon état",
            "mauvais état": "Mauvais état",
            "excellent état": "Excellent état",
            "neuf": "Neuf",
            "occasion": "Occasion"
        },
        "sw": {
            "très bon état": "Hali nzuri sana",
            "bon état": "Hali nzuri",
            "mauvais état": "Hali mbaya",
            "excellent état": "Hali bora",
            "neuf": "Mpya",
            "occasion": "Imetumika"
        },
        "ha": {
            "très bon état": "Yanayi mai kyau sosai",
            "bon état": "Yanayi mai kyau",
            "mauvais état": "Yanayi mara kyau",
            "excellent état": "Yanayi mai kyau kwarai",
            "neuf": "Sabo",
            "occasion": "An yi amfani da shi"
        },
        "yo": {
            "très bon état": "Ipo ti o dara pupọ",
            "bon état": "Ipo ti o dara",
            "mauvais état": "Ipo ti ko dara",
            "excellent état": "Ipo ti o tayọ",
            "neuf": "Tuntun",
            "occasion": "Ti a ti lo"
        },
        "ff": {
            "très bon état": "Haal gollu moƴƴi no feewi",
            "bon état": "Haal gollu moƴƴi",
            "mauvais état": "Haal gollu boni",
            "excellent état": "Haal gollu moƴƴi no feewi",
            "neuf": "Kesum",
            "occasion": "Huutaama"
        },
        "wo": {
            "très bon état": "Jàmm ju baax lool",
            "bon état": "Jàmm ju baax",
            "mauvais état": "Jàmm ju bon",
            "excellent état": "Jàmm ju rafet lool",
            "neuf": "Bees",
            "occasion": "Jëfandikoo nañu ko"
        },
        "bm": {
            "très bon état": "Yɔrɔ ka ɲi kosɛbɛ",
            "bon état": "Yɔrɔ ka ɲi",
            "mauvais état": "Yɔrɔ ka jugu",
            "excellent état": "Yɔrɔ ka ɲi kosɛbɛ",
            "neuf": "Kura",
            "occasion": "Baara kɛra a la"
        },
        "kri": {
            "très bon état": "E dae in very good condition",
            "bon état": "E dae in good condition",
            "mauvais état": "E dae in bad condition",
            "excellent état": "E dae in excellent condition",
            "neuf": "Nyu",
            "occasion": "Yus"
        }
    }

    traduction_langue = traductions_description.get(
        langue_cible, {}
    )

    description_affichee = traduction_langue.get(
        description_originale.lower(),
        description_affichee
    )


    # Protection du texte affiché
    description_html = ""

    if description_affichee:
        description_html = (
            '<div style="background:white;padding:15px;'
            'border-radius:10px;margin:15px 0;">'
            f'<h3>{textes_page["description"]}</h3>'
            f'<p>{html_lib.escape(description_affichee)}</p>'
            '</div>'
        )

    vendeur_id = produit.get("user_id")

    vendeur_verifie = False
    nom_vendeur = ""

    if vendeur_id:
        try:
            profil_vendeur = supabase.table(
                "profiles"
            ).select(
                "seller_verified, full_name"
            ).eq(
                "id", vendeur_id
            ).execute()

            if profil_vendeur.data:
                donnees_vendeur = profil_vendeur.data[0]

                vendeur_verifie = bool(
                    donnees_vendeur.get("seller_verified")
                )

                nom_vendeur = donnees_vendeur.get(
                    "full_name"
                ) or ""

        except Exception as erreur:
            print("Erreur récupération profil vendeur :", repr(erreur))


    badge_vendeur_html = (
        '<span style="background:#e5f0ff;color:#1456a0;'
        'padding:6px 10px;border-radius:20px;font-weight:bold;">'
        f'✓ {textes_page["verifie"]}</span>'
        if vendeur_verifie else ""
    )

    utilisateur_id = request.session.get("user_id")
    devise_acheteur = "SLE"

    if utilisateur_id:
        try:
            profil = supabase.table("profiles").select(
                "country"
            ).eq("id", utilisateur_id).execute()

            if profil.data:
                pays_acheteur = profil.data[0].get("country", "")

                devises_pays = {
                    "Guinée": "GNF",
                    "Sierra Leone": "SLE",
                    "États-Unis": "USD",
                    "France": "EUR"
                }

                devise_acheteur = devises_pays.get(
                    pays_acheteur, "SLE"
                )

        except Exception as erreur:
            print("Erreur devise acheteur :", repr(erreur))

    nom = produit.get("name")
    categorie = produit.get("category")
    etat = produit.get("state")
    prix = produit.get("price")

    try:
        prix = float(prix or 0)
    except (TypeError, ValueError):
        prix = 0.0
    devise = produit.get("currency")
    pays = produit.get("country")
    ville = produit.get("city")
    taille = produit.get("size")
    boutique = produit.get("shop")
    photo = produit.get("photo")
    photos_supplementaires = produit.get("photo_urls") or []

    nom = html_lib.escape(str(nom or ""))
    categorie = html_lib.escape(str(categorie or ""))
    etat = html_lib.escape(str(etat or ""))
    devise = html_lib.escape(str(devise or ""))
    pays = html_lib.escape(str(pays or ""))
    ville = html_lib.escape(str(ville or ""))
    taille = html_lib.escape(str(taille or ""))
    boutique = html_lib.escape(
        str(boutique or nom_vendeur or "Vendeur")
    )

    
    dictionnaires_traductions_page = {
        "fr": {
            "parcelle": "Parcelle",
            "véhicules": "Véhicules", "vêtement": "Vêtement",
            "maison": "Maison", "cosmétique": "Cosmétique",
            "alimentation": "Alimentation", "électronique": "Électronique",
            "accessoires": "Accessoires", "neuf": "Neuf",
            "occasion": "Occasion", "guinée": "Guinée",
            "sierra leone": "Sierra Leone"
        },
        "en": {
            "parcelle": "Land",
            "véhicules": "Vehicles", "vêtement": "Clothing",
            "maison": "Home", "cosmétique": "Cosmetics",
            "alimentation": "Food", "électronique": "Electronics",
            "accessoires": "Accessories", "neuf": "New",
            "occasion": "Used", "guinée": "Guinea",
            "sierra leone": "Sierra Leone"
        },
        "es": {
            "parcelle": "Terreno",
            "véhicules": "Vehículos", "vêtement": "Ropa",
            "maison": "Hogar", "cosmétique": "Cosméticos",
            "alimentation": "Alimentos", "électronique": "Electrónica",
            "accessoires": "Accesorios", "neuf": "Nuevo",
            "occasion": "Usado", "guinée": "Guinea",
            "sierra leone": "Sierra Leona"
        },
        "pt": {
            "parcelle": "Terreno",
            "véhicules": "Veículos", "vêtement": "Roupas",
            "maison": "Casa", "cosmétique": "Cosméticos",
            "alimentation": "Alimentos", "électronique": "Eletrônicos",
            "accessoires": "Acessórios", "neuf": "Novo",
            "occasion": "Usado", "guinée": "Guiné",
            "sierra leone": "Serra Leoa"
        },
        "de": {
            "parcelle": "Grundstück",
            "véhicules": "Fahrzeuge", "vêtement": "Kleidung",
            "maison": "Haus", "cosmétique": "Kosmetik",
            "alimentation": "Lebensmittel", "électronique": "Elektronik",
            "accessoires": "Accessoires", "neuf": "Neu",
            "occasion": "Gebraucht", "guinée": "Guinea",
            "sierra leone": "Sierra Leone"
        },
        "it": {
            "parcelle": "Terreno",
            "véhicules": "Veicoli", "vêtement": "Abbigliamento",
            "maison": "Casa", "cosmétique": "Cosmetici",
            "alimentation": "Alimentari", "électronique": "Elettronica",
            "accessoires": "Accessori", "neuf": "Nuovo",
            "occasion": "Usato", "guinée": "Guinea",
            "sierra leone": "Sierra Leone"
        },
        "zh": {
            "parcelle": "土地",
            "véhicules": "车辆", "vêtement": "服装",
            "maison": "家居", "cosmétique": "化妆品",
            "alimentation": "食品", "électronique": "电子产品",
            "accessoires": "配件", "neuf": "全新",
            "occasion": "二手", "guinée": "几内亚",
            "sierra leone": "塞拉利昂"
        },
        "ar": {
            "parcelle": "قطعة أرض",
            "véhicules": "مركبات", "vêtement": "ملابس",
            "maison": "المنزل", "cosmétique": "مستحضرات التجميل",
            "alimentation": "مواد غذائية", "électronique": "إلكترونيات",
            "accessoires": "إكسسوارات", "neuf": "جديد",
            "occasion": "مستعمل", "guinée": "غينيا",
            "sierra leone": "سيراليون"
        },
        "sw": {
            "parcelle": "Kiwanja",
            "véhicules": "Magari", "vêtement": "Nguo",
            "maison": "Nyumba", "cosmétique": "Vipodozi",
            "alimentation": "Vyakula", "électronique": "Elektroniki",
            "accessoires": "Vifaa", "neuf": "Mpya",
            "occasion": "Iliyotumika", "guinée": "Guinea",
            "sierra leone": "Sierra Leone"
        },
        "ha": {
            "parcelle": "Fili",
            "véhicules": "Motoci", "vêtement": "Tufafi",
            "maison": "Gida", "cosmétique": "Kayan kwalliya",
            "alimentation": "Abinci", "électronique": "Kayan lantarki",
            "accessoires": "Na'urorin haɗi", "neuf": "Sabo",
            "occasion": "An yi amfani da shi", "guinée": "Guinea",
            "sierra leone": "Sierra Leone"
        },
        "yo": {
            "parcelle": "Ilẹ̀",
            "véhicules": "Awọn ọkọ", "vêtement": "Aṣọ",
            "maison": "Ilé", "cosmétique": "Ọjà ìtọ́jú ẹwà",
            "alimentation": "Oúnjẹ", "électronique": "Ẹ̀rọ itanna",
            "accessoires": "Àwọn ẹya ẹrọ", "neuf": "Tuntun",
            "occasion": "Ti a ti lo", "guinée": "Guinea",
            "sierra leone": "Sierra Leone"
        },
        "ff": {
            "parcelle": "Leeso",
            "véhicules": "Loriiji",
            "vêtement": "Kolte",
            "maison": "Galle",
            "cosmétique": "Kayan moƴƴi",
            "alimentation": "Ñaamdu",
            "électronique": "Kayan elektrik",
            "accessoires": "Kayan ɓeydude",
            "neuf": "Kesum",
            "occasion": "Huutaama",
            "guinée": "Gine",
            "sierra leone": "Siera Leon"
        },
        "wo": {
            "parcelle": "Suuf",
            "véhicules": "Woto yi",
            "vêtement": "Yére",
            "maison": "Kër",
            "cosmétique": "Lépp lu rafetlu",
            "alimentation": "Lekkal",
            "électronique": "Aparey elektronic",
            "accessoires": "Yëf yu mottali",
            "neuf": "Bees",
            "occasion": "Jëfandikoo nañu ko",
            "guinée": "Gine",
            "sierra leone": "Siera Leon"
        },
        "bm": {
            "parcelle": "Foroba",
            "véhicules": "Wotɔriw",
            "vêtement": "Finiw",
            "maison": "So",
            "cosmétique": "Joli kɛlan",
            "alimentation": "Dumuni",
            "électronique": "Elektronikiw",
            "accessoires": "Fɛn wɛrɛw",
            "neuf": "Kura",
            "occasion": "Baara kɛra a la",
            "guinée": "Gine",
            "sierra leone": "Siera Leon"
        },
        "kri": {
            "parcelle": "Land",
            "véhicules": "Motokas",
            "vêtement": "Klos",
            "maison": "Os",
            "cosmétique": "Beauty products",
            "alimentation": "Food",
            "électronique": "Electronic products",
            "accessoires": "Accessories",
            "neuf": "Nyu",
            "occasion": "Yus",
            "guinée": "Guinea",
            "sierra leone": "Sierra Leone"
        }
    }

    traductions_page = dictionnaires_traductions_page.get(
        langue_cible, dictionnaires_traductions_page["fr"]
    )

    categorie = traductions_page.get(
        categorie.lower(), categorie
    )

    etat = traductions_page.get(
        etat.lower(), etat
    )

    pays = traductions_page.get(
        pays.lower(), pays
    )

    taille_html = ""

    if produit.get("category") in ["Vêtement", "Accessoires"] and taille:
        taille_html = (
            f'<p><strong>{textes_page["taille"]} :</strong> '
            f'{taille}</p>'
        )

    profil_vendeur_html = (
        f'<p><a href="/vendeur/{vendeur_id}" '
        'style="color:#1456a0;font-weight:bold;">'
        f'{textes_page["profil"]}</a></p>'
        if vendeur_id else ""
    )

    photo = html_lib.escape(str(photo or ""))

    prix_affiche = f"{prix:,.0f}".replace(",", " ")
    prix_js = json.dumps(float(prix or 0))
    devise_js = json.dumps(str(devise or ""))
    devise_acheteur_js = json.dumps(devise_acheteur)

    image = (
        f'<img src="{photo}" style="width:100%;max-width:500px;border-radius:12px;">'
        if photo else f'<p>📦 {textes_page["aucune_photo"]}</p>'
    )

    noms_champs = {
        "superficie": "Superficie",
        "type_terrain": "Type de terrain",
        "document_foncier": "Document foncier",
        "genre_vetement": "Genre",
        "taille_vetement": "Taille du vêtement",
        "couleur": "Couleur",
        "matiere": "Matière",
        "transaction_maison": "Type de transaction",
        "chambres": "Chambres",
        "salles_bain": "Salles de bain",
        "salons": "Salons",
        "maison_superficie": "Superficie de la maison",
        "etages": "Étages",
        "garage": "Garage",
        "marque": "Marque",
        "type_cosmetique": "Type de cosmétique",
        "contenance": "Contenance",
        "type_peau": "Type de peau",
        "expiration": "Date d'expiration",
        "type_aliment": "Type d'aliment",
        "quantite": "Quantité",
        "etat_aliment": "État de l'aliment",
        "peremption": "Date de péremption",
        "conservation": "Conservation",
        "type_vehicule": "Type de véhicule",
        "marque_vehicule": "Marque",
        "modele_vehicule": "Modèle",
        "annee_vehicule": "Année",
        "kilometrage": "Kilométrage",
        "carburant": "Carburant",
        "boite_vitesse": "Boîte de vitesse",
        "portes": "Nombre de portes"
    }

    noms_champs_en = {
        "superficie": "Area",
        "type_terrain": "Land type",
        "document_foncier": "Land document",
        "genre_vetement": "Gender",
        "taille_vetement": "Clothing size",
        "couleur": "Color",
        "matiere": "Material",
        "transaction_maison": "Transaction type",
        "chambres": "Bedrooms",
        "salles_bain": "Bathrooms",
        "salons": "Living rooms",
        "maison_superficie": "House area",
        "etages": "Floors",
        "garage": "Garage",
        "marque": "Brand",
        "type_cosmetique": "Cosmetic type",
        "contenance": "Capacity",
        "type_peau": "Skin type",
        "expiration": "Expiration date",
        "type_aliment": "Food type",
        "quantite": "Quantity",
        "etat_aliment": "Food condition",
        "peremption": "Best-before date",
        "conservation": "Storage",
        "type_vehicule": "Vehicle type",
        "marque_vehicule": "Brand",
        "modele_vehicule": "Model",
        "annee_vehicule": "Year",
        "kilometrage": "Mileage",
        "carburant": "Fuel",
        "boite_vitesse": "Transmission",
        "portes": "Number of doors"
    }
    noms_champs_es = {
        "superficie": "Superficie",
        "type_terrain": "Tipo de terreno",
        "document_foncier": "Documento de propiedad",
        "genre_vetement": "Género",
        "taille_vetement": "Talla de ropa",
        "couleur": "Color",
        "matiere": "Material",
        "transaction_maison": "Tipo de transacción",
        "chambres": "Habitaciones",
        "salles_bain": "Baños",
        "salons": "Salones",
        "maison_superficie": "Superficie de la casa",
        "etages": "Plantas",
        "garage": "Garaje",
        "marque": "Marca",
        "type_cosmetique": "Tipo de cosmético",
        "contenance": "Capacidad",
        "type_peau": "Tipo de piel",
        "expiration": "Fecha de caducidad",
        "type_aliment": "Tipo de alimento",
        "quantite": "Cantidad",
        "etat_aliment": "Estado del alimento",
        "peremption": "Fecha de vencimiento",
        "conservation": "Conservación",
        "type_vehicule": "Tipo de vehículo",
        "marque_vehicule": "Marca",
        "modele_vehicule": "Modelo",
        "annee_vehicule": "Año",
        "kilometrage": "Kilometraje",
        "carburant": "Combustible",
        "boite_vitesse": "Transmisión",
        "portes": "Número de puertas"
    }
    noms_champs_de = {
        "superficie": "Fläche",
        "type_terrain": "Grundstücksart",
        "document_foncier": "Grundstücksdokument",
        "genre_vetement": "Geschlecht",
        "taille_vetement": "Kleidergröße",
        "couleur": "Farbe",
        "matiere": "Material",
        "transaction_maison": "Art der Transaktion",
        "chambres": "Schlafzimmer",
        "salles_bain": "Badezimmer",
        "salons": "Wohnzimmer",
        "maison_superficie": "Wohnfläche",
        "etages": "Stockwerke",
        "garage": "Garage",
        "marque": "Marke",
        "type_cosmetique": "Kosmetikart",
        "contenance": "Füllmenge",
        "type_peau": "Hauttyp",
        "expiration": "Ablaufdatum",
        "type_aliment": "Lebensmittelart",
        "quantite": "Menge",
        "etat_aliment": "Zustand der Lebensmittel",
        "peremption": "Mindesthaltbarkeitsdatum",
        "conservation": "Lagerung",
        "type_vehicule": "Fahrzeugtyp",
        "marque_vehicule": "Marke",
        "modele_vehicule": "Modell",
        "annee_vehicule": "Baujahr",
        "kilometrage": "Kilometerstand",
        "carburant": "Kraftstoff",
        "boite_vitesse": "Getriebe",
        "portes": "Anzahl der Türen"
    }
    noms_champs_it = {
        "superficie": "Superficie",
        "type_terrain": "Tipo di terreno",
        "document_foncier": "Documento fondiario",
        "genre_vetement": "Genere",
        "taille_vetement": "Taglia",
        "couleur": "Colore",
        "matiere": "Materiale",
        "transaction_maison": "Tipo di transazione",
        "chambres": "Camere da letto",
        "salles_bain": "Bagni",
        "salons": "Soggiorni",
        "maison_superficie": "Superficie della casa",
        "etages": "Piani",
        "garage": "Garage",
        "marque": "Marca",
        "type_cosmetique": "Tipo di cosmetico",
        "contenance": "Capacità",
        "type_peau": "Tipo di pelle",
        "expiration": "Data di scadenza",
        "type_aliment": "Tipo di alimento",
        "quantite": "Quantità",
        "etat_aliment": "Stato dell'alimento",
        "peremption": "Data di scadenza",
        "conservation": "Conservazione",
        "type_vehicule": "Tipo di veicolo",
        "marque_vehicule": "Marca",
        "modele_vehicule": "Modello",
        "annee_vehicule": "Anno",
        "kilometrage": "Chilometraggio",
        "carburant": "Carburante",
        "boite_vitesse": "Cambio",
        "portes": "Numero di porte"
    }

    noms_champs_pt = {
        "superficie": "Área",
        "type_terrain": "Tipo de terreno",
        "document_foncier": "Documento de propriedade",
        "genre_vetement": "Gênero",
        "taille_vetement": "Tamanho da roupa",
        "couleur": "Cor",
        "matiere": "Material",
        "transaction_maison": "Tipo de transação",
        "chambres": "Quartos",
        "salles_bain": "Casas de banho",
        "salons": "Salas de estar",
        "maison_superficie": "Área da casa",
        "etages": "Andares",
        "garage": "Garagem",
        "marque": "Marca",
        "type_cosmetique": "Tipo de cosmético",
        "contenance": "Capacidade",
        "type_peau": "Tipo de pele",
        "expiration": "Data de validade",
        "type_aliment": "Tipo de alimento",
        "quantite": "Quantidade",
        "etat_aliment": "Estado do alimento",
        "peremption": "Data de validade",
        "conservation": "Conservação",
        "type_vehicule": "Tipo de veículo",
        "marque_vehicule": "Marca",
        "modele_vehicule": "Modelo",
        "annee_vehicule": "Ano",
        "kilometrage": "Quilometragem",
        "carburant": "Combustível",
        "boite_vitesse": "Caixa de velocidades",
        "portes": "Número de portas"
    }

    noms_champs_zh = {
        "superficie": "面积",
        "type_terrain": "土地类型",
        "document_foncier": "土地文件",
        "genre_vetement": "性别",
        "taille_vetement": "服装尺码",
        "couleur": "颜色",
        "matiere": "材料",
        "transaction_maison": "交易类型",
        "chambres": "卧室",
        "salles_bain": "浴室",
        "salons": "客厅",
        "maison_superficie": "房屋面积",
        "etages": "楼层",
        "garage": "车库",
        "marque": "品牌",
        "type_cosmetique": "化妆品类型",
        "contenance": "容量",
        "type_peau": "肤质",
        "expiration": "到期日期",
        "type_aliment": "食品类型",
        "quantite": "数量",
        "etat_aliment": "食品状态",
        "peremption": "保质期",
        "conservation": "保存方式",
        "type_vehicule": "车辆类型",
        "marque_vehicule": "品牌",
        "modele_vehicule": "型号",
        "annee_vehicule": "年份",
        "kilometrage": "里程",
        "carburant": "燃料",
        "boite_vitesse": "变速箱",
        "portes": "车门数量"
    }

    noms_champs_ar = {
        "superficie": "المساحة",
        "type_terrain": "نوع الأرض",
        "document_foncier": "وثيقة الملكية",
        "genre_vetement": "الجنس",
        "taille_vetement": "مقاس الملابس",
        "couleur": "اللون",
        "matiere": "المادة",
        "transaction_maison": "نوع المعاملة",
        "chambres": "غرف النوم",
        "salles_bain": "الحمامات",
        "salons": "غرف المعيشة",
        "maison_superficie": "مساحة المنزل",
        "etages": "الطوابق",
        "garage": "مرآب",
        "marque": "العلامة التجارية",
        "type_cosmetique": "نوع مستحضرات التجميل",
        "contenance": "السعة",
        "type_peau": "نوع البشرة",
        "expiration": "تاريخ الانتهاء",
        "type_aliment": "نوع الطعام",
        "quantite": "الكمية",
        "etat_aliment": "حالة الطعام",
        "peremption": "تاريخ الصلاحية",
        "conservation": "الحفظ",
        "type_vehicule": "نوع المركبة",
        "marque_vehicule": "العلامة التجارية",
        "modele_vehicule": "الطراز",
        "annee_vehicule": "السنة",
        "kilometrage": "المسافة المقطوعة",
        "carburant": "الوقود",
        "boite_vitesse": "ناقل الحركة",
        "portes": "عدد الأبواب"
    }
    noms_champs_sw = {
        "superficie": "Eneo",
        "type_terrain": "Aina ya ardhi",
        "document_foncier": "Hati ya ardhi",
        "genre_vetement": "Jinsia",
        "taille_vetement": "Ukubwa wa nguo",
        "couleur": "Rangi",
        "matiere": "Nyenzo",
        "transaction_maison": "Aina ya muamala",
        "chambres": "Vyumba vya kulala",
        "salles_bain": "Bafu",
        "salons": "Sebule",
        "maison_superficie": "Eneo la nyumba",
        "etages": "Sakafu",
        "garage": "Gereji",
        "marque": "Chapa",
        "type_cosmetique": "Aina ya vipodozi",
        "contenance": "Ujazo",
        "type_peau": "Aina ya ngozi",
        "expiration": "Tarehe ya mwisho",
        "type_aliment": "Aina ya chakula",
        "quantite": "Kiasi",
        "etat_aliment": "Hali ya chakula",
        "peremption": "Tarehe ya mwisho wa matumizi",
        "conservation": "Uhifadhi",
        "type_vehicule": "Aina ya gari",
        "marque_vehicule": "Chapa",
        "modele_vehicule": "Muundo",
        "annee_vehicule": "Mwaka",
        "kilometrage": "Umbali uliosafiri",
        "carburant": "Mafuta",
        "boite_vitesse": "Gia",
        "portes": "Idadi ya milango"
    }

    noms_champs_ha = {
        "superficie": "Faɗin fili",
        "type_terrain": "Nau'in fili",
        "document_foncier": "Takardar fili",
        "genre_vetement": "Jinsi",
        "taille_vetement": "Girman kaya",
        "couleur": "Launi",
        "matiere": "Kayan da aka yi da shi",
        "transaction_maison": "Nau'in ciniki",
        "chambres": "Dakunan kwana",
        "salles_bain": "Dakunan wanka",
        "salons": "Dakunan zama",
        "maison_superficie": "Faɗin gida",
        "etages": "Benaye",
        "garage": "Gidan mota",
        "marque": "Alama",
        "type_cosmetique": "Nau'in kayan kwalliya",
        "contenance": "Adadi",
        "type_peau": "Nau'in fata",
        "expiration": "Ranar ƙarewa",
        "type_aliment": "Nau'in abinci",
        "quantite": "Yawa",
        "etat_aliment": "Yanayin abinci",
        "peremption": "Ranar karewa",
        "conservation": "Adanawa",
        "type_vehicule": "Nau'in abin hawa",
        "marque_vehicule": "Alama",
        "modele_vehicule": "Samfuri",
        "annee_vehicule": "Shekara",
        "kilometrage": "Nisan tafiya",
        "carburant": "Man fetur",
        "boite_vitesse": "Kayan sauya kaya",
        "portes": "Yawan ƙofofi"
    }

    noms_champs_yo = {
        "superficie": "Agbegbe",
        "type_terrain": "Iru ilẹ",
        "document_foncier": "Iwe ilẹ",
        "genre_vetement": "Akọ tabi abo",
        "taille_vetement": "Iwọn aṣọ",
        "couleur": "Àwọ̀",
        "matiere": "Ohun elo",
        "transaction_maison": "Iru iṣowo",
        "chambres": "Yàrá ìsùn",
        "salles_bain": "Yàrá ìwẹ̀",
        "salons": "Yàrá ìgbàlejò",
        "maison_superficie": "Agbegbe ilé",
        "etages": "Àwọn ilẹ̀",
        "garage": "Garáàsì",
        "marque": "Àmì",
        "type_cosmetique": "Iru ohun ikunra",
        "contenance": "Agbára",
        "type_peau": "Iru awọ ara",
        "expiration": "Ọjọ́ ìparí",
        "type_aliment": "Iru oúnjẹ",
        "quantite": "Iye",
        "etat_aliment": "Ipò oúnjẹ",
        "peremption": "Ọjọ́ ìparí lílò",
        "conservation": "Ìpamọ́",
        "type_vehicule": "Iru ọkọ",
        "marque_vehicule": "Àmì",
        "modele_vehicule": "Àwòṣe",
        "annee_vehicule": "Ọdún",
        "kilometrage": "Ìjìnnà tí ọkọ ti rìn",
        "carburant": "Epo",
        "boite_vitesse": "Jíjírí ọkọ",
        "portes": "Iye ilẹ̀kùn"
    }

    noms_champs_ff = {
        "superficie": "Ɓetol",
        "type_terrain": "Fannu leydi",
        "document_foncier": "Takarda leydi",
        "genre_vetement": "Jinsi",
        "taille_vetement": "Ɓetol kolte",
        "couleur": "Noone",
        "matiere": "Ngalu",
        "transaction_maison": "Fannu julaagu",
        "chambres": "Cuɓe ɗaanirde",
        "salles_bain": "Cuɓe lootirde",
        "salons": "Cuɓe jooɗorgal",
        "maison_superficie": "Ɓetol suudu",
        "etages": "Leƴƴi",
        "garage": "Garas",
        "marque": "Innde",
        "type_cosmetique": "Fannu kosmetik",
        "contenance": "Ɓetol",
        "type_peau": "Fannu ɓanndu",
        "expiration": "Ñalnde timmugol",
        "type_aliment": "Fannu ñaamdu",
        "quantite": "Ɓetol",
        "etat_aliment": "Noone ñaamdu",
        "peremption": "Ñalnde timmugol",
        "conservation": "Reende",
        "type_vehicule": "Fannu moto",
        "marque_vehicule": "Innde",
        "modele_vehicule": "Model",
        "annee_vehicule": "Hitaande",
        "kilometrage": "Yahdu",
        "carburant": "Mootor",
        "boite_vitesse": "Boîte vitesse",
        "portes": "Limɗe dammbu"
    }

    noms_champs_wo = {
        "superficie": "Wàll",
        "type_terrain": "Xeetu suuf",
        "document_foncier": "Kayitu suuf",
        "genre_vetement": "Xeetu góor ak jigéen",
        "taille_vetement": "Dayo yére",
        "couleur": "Melo",
        "matiere": "Mboolem",
        "transaction_maison": "Xeetu jaayante",
        "chambres": "Néegu nelaw",
        "salles_bain": "Banqaasi sang",
        "salons": "Néegu dal",
        "maison_superficie": "Wàll kër",
        "etages": "Etas",
        "garage": "Garas",
        "marque": "Màrk",
        "type_cosmetique": "Xeetu kosmetik",
        "contenance": "Dayo",
        "type_peau": "Xeetu der",
        "expiration": "Bés bu mu jeex",
        "type_aliment": "Xeetu lekk",
        "quantite": "Lim",
        "etat_aliment": "Nekkinu lekk",
        "peremption": "Bés bu mu jeex",
        "conservation": "Denc",
        "type_vehicule": "Xeetu woto",
        "marque_vehicule": "Màrk",
        "modele_vehicule": "Model",
        "annee_vehicule": "At",
        "kilometrage": "Dëgg-dëggu woto",
        "carburant": "Kaarburã",
        "boite_vitesse": "Boîte vitesse",
        "portes": "Limub bunt"
    }

    noms_champs_bm = {
        "superficie": "Yɔrɔ",
        "type_terrain": "Dugukolo sugu",
        "document_foncier": "Dugukolo sɛbɛn",
        "genre_vetement": "Cɛya ni musoya",
        "taille_vetement": "Fini bonya",
        "couleur": "Joli",
        "matiere": "Fɛn min na",
        "transaction_maison": "Jaabi sugu",
        "chambres": "Sunɔgɔso",
        "salles_bain": "Ko so",
        "salons": "Dònso",
        "maison_superficie": "So yɔrɔ",
        "etages": "San",
        "garage": "Garasi",
        "marque": "Tɔgɔ",
        "type_cosmetique": "Kɔsmetiki sugu",
        "contenance": "Dan",
        "type_peau": "Nɔgɔ sugu",
        "expiration": "Ban don",
        "type_aliment": "Dumuni sugu",
        "quantite": "Hakɛ",
        "etat_aliment": "Dumuni cogoya",
        "peremption": "Ban don",
        "conservation": "Lakɔli",
        "type_vehicule": "Mobili sugu",
        "marque_vehicule": "Tɔgɔ",
        "modele_vehicule": "Mɔdɛli",
        "annee_vehicule": "San",
        "kilometrage": "Yɔrɔ min mobili taama",
        "carburant": "Gaz",
        "boite_vitesse": "Vitɛsi boati",
        "portes": "Dakun hakɛ"
    }

    noms_champs_kri = {
        "superficie": "Big area",
        "type_terrain": "Lan type",
        "document_foncier": "Lan paper",
        "genre_vetement": "Man or woman",
        "taille_vetement": "Clothes size",
        "couleur": "Kɔlɔ",
        "matiere": "Matiɛri",
        "transaction_maison": "Transaction type",
        "chambres": "Bedrum dɛm",
        "salles_bain": "Bafrum dɛm",
        "salons": "Sitrum dɛm",
        "maison_superficie": "Os area",
        "etages": "Fulo dɛm",
        "garage": "Garaj",
        "marque": "Bran",
        "type_cosmetique": "Kɔsmetik type",
        "contenance": "Kɔntɛna",
        "type_peau": "Skin type",
        "expiration": "Expair date",
        "type_aliment": "Fud type",
        "quantite": "Kwanti",
        "etat_aliment": "Fud kondishɔn",
        "peremption": "Us date",
        "conservation": "Kipin",
        "type_vehicule": "Kain motor",
        "marque_vehicule": "Bran",
        "modele_vehicule": "Model",
        "annee_vehicule": "Yia",
        "kilometrage": "Kilomita",
        "carburant": "Fyuɛl",
        "boite_vitesse": "Giya bɔks",
        "portes": "Dɔ dɛm"
    }

    valeurs_en = {
        "voiture": "Car",
        "moto": "Motorcycle",
        "camion": "Truck",
        "essence": "Petrol",
        "diesel": "Diesel",
        "électrique": "Electric",
        "manuelle": "Manual",
        "automatique": "Automatic",
        "neuf": "New",
        "occasion": "Used",
        "très bon état": "Very good condition",
        "bon état": "Good condition",
        "mauvais état": "Poor condition",
        "guinée": "Guinea",
        "sierra leone": "Sierra Leone",
        "homme": "Men",
        "femme": "Women",
        "mixte": "Unisex",
        "oui": "Yes",
        "non": "No"
    }
    valeurs_es = {
        "voiture": "Coche",
        "moto": "Motocicleta",
        "camion": "Camión",
        "essence": "Gasolina",
        "diesel": "Diésel",
        "électrique": "Eléctrico",
        "manuelle": "Manual",
        "automatique": "Automática",
        "neuf": "Nuevo",
        "occasion": "Usado",
        "très bon état": "Muy buen estado",
        "bon état": "Buen estado",
        "mauvais état": "Mal estado",
        "guinée": "Guinea",
        "sierra leone": "Sierra Leona",
        "homme": "Hombre",
        "femme": "Mujer",
        "mixte": "Unisex",
        "oui": "Sí",
        "non": "No"
    }
    valeurs_de = {
        "voiture": "Auto",
        "moto": "Motorrad",
        "camion": "Lkw",
        "essence": "Benzin",
        "diesel": "Diesel",
        "électrique": "Elektrisch",
        "manuelle": "Schaltgetriebe",
        "automatique": "Automatik",
        "neuf": "Neu",
        "occasion": "Gebraucht",
        "très bon état": "Sehr guter Zustand",
        "bon état": "Guter Zustand",
        "mauvais état": "Schlechter Zustand",
        "guinée": "Guinea",
        "sierra leone": "Sierra Leone",
        "homme": "Herren",
        "femme": "Damen",
        "mixte": "Unisex",
        "oui": "Ja",
        "non": "Nein"
    }
    valeurs_it = {
        "voiture": "Auto",
        "moto": "Motocicletta",
        "camion": "Camion",
        "essence": "Benzina",
        "diesel": "Diesel",
        "électrique": "Elettrico",
        "manuelle": "Manuale",
        "automatique": "Automatica",
        "neuf": "Nuovo",
        "occasion": "Usato",
        "très bon état": "Ottime condizioni",
        "bon état": "Buone condizioni",
        "mauvais état": "Cattive condizioni",
        "guinée": "Guinea",
        "sierra leone": "Sierra Leone",
        "homme": "Uomo",
        "femme": "Donna",
        "mixte": "Unisex",
        "oui": "Sì",
        "non": "No"
    }

    valeurs_pt = {
        "voiture": "Carro",
        "moto": "Motocicleta",
        "camion": "Caminhão",
        "essence": "Gasolina",
        "diesel": "Diesel",
        "électrique": "Elétrico",
        "manuelle": "Manual",
        "automatique": "Automática",
        "neuf": "Novo",
        "occasion": "Usado",
        "très bon état": "Muito bom estado",
        "bon état": "Bom estado",
        "mauvais état": "Mau estado",
        "guinée": "Guiné",
        "sierra leone": "Serra Leoa",
        "homme": "Homem",
        "femme": "Mulher",
        "mixte": "Unissex",
        "oui": "Sim",
        "non": "Não"
    }

    valeurs_zh = {
        "voiture": "汽车",
        "moto": "摩托车",
        "camion": "卡车",
        "essence": "汽油",
        "diesel": "柴油",
        "électrique": "电动",
        "manuelle": "手动",
        "automatique": "自动",
        "neuf": "全新",
        "occasion": "二手",
        "très bon état": "状况非常好",
        "bon état": "状况良好",
        "mauvais état": "状况较差",
        "guinée": "几内亚",
        "sierra leone": "塞拉利昂",
        "homme": "男士",
        "femme": "女士",
        "mixte": "男女通用",
        "oui": "是",
        "non": "否"
    }

    valeurs_ar = {
        "voiture": "سيارة",
        "moto": "دراجة نارية",
        "camion": "شاحنة",
        "essence": "بنزين",
        "diesel": "ديزل",
        "électrique": "كهربائي",
        "manuelle": "يدوي",
        "automatique": "أوتوماتيكي",
        "neuf": "جديد",
        "occasion": "مستعمل",
        "très bon état": "حالة جيدة جدا",
        "bon état": "حالة جيدة",
        "mauvais état": "حالة سيئة",
        "guinée": "غينيا",
        "sierra leone": "سيراليون",
        "homme": "رجال",
        "femme": "نساء",
        "mixte": "للجنسين",
        "oui": "نعم",
        "non": "لا"
    }

    valeurs_sw = {
        "voiture": "Gari",
        "moto": "Pikipiki",
        "camion": "Lori",
        "essence": "Petroli",
        "diesel": "Dizeli",
        "électrique": "Umeme",
        "manuelle": "Mwongozo wa mkono",
        "automatique": "Otomatiki",
        "neuf": "Mpya",
        "occasion": "Imetumika",
        "très bon état": "Hali nzuri sana",
        "bon état": "Hali nzuri",
        "mauvais état": "Hali mbaya",
        "guinée": "Guinea",
        "sierra leone": "Sierra Leone",
        "homme": "Wanaume",
        "femme": "Wanawake",
        "mixte": "Mchanganyiko",
        "oui": "Ndiyo",
        "non": "Hapana"
    }

    valeurs_ha = {
        "voiture": "Mota",
        "moto": "Babur",
        "camion": "Motar kaya",
        "essence": "Man fetur",
        "diesel": "Diesel",
        "électrique": "Na lantarki",
        "manuelle": "Da hannu",
        "automatique": "Na atomatik",
        "neuf": "Sabo",
        "occasion": "An yi amfani da shi",
        "très bon état": "Yana cikin kyakkyawan yanayi",
        "bon état": "Yana cikin yanayi mai kyau",
        "mauvais état": "Yana cikin mummunan yanayi",
        "guinée": "Gini",
        "sierra leone": "Saliyo",
        "homme": "Maza",
        "femme": "Mata",
        "mixte": "Na kowa",
        "oui": "Eh",
        "non": "A'a"
    }

    valeurs_yo = {
        "voiture": "Ọkọ ayọkẹlẹ",
        "moto": "Alupupu",
        "camion": "Ọkọ nla",
        "essence": "Epo petirolu",
        "diesel": "Diesel",
        "électrique": "Ina",
        "manuelle": "Afọwọṣe",
        "automatique": "Aifọwọyi",
        "neuf": "Tuntun",
        "occasion": "Ti a ti lo",
        "très bon état": "Ipo ti o dara pupọ",
        "bon état": "Ipo ti o dara",
        "mauvais état": "Ipo ti ko dara",
        "guinée": "Guinea",
        "sierra leone": "Sierra Leone",
        "homme": "Ọkunrin",
        "femme": "Obinrin",
        "mixte": "Fun gbogbo akọ ati abo",
        "oui": "Bẹẹni",
        "non": "Rara"
    }

    valeurs_ff = {
        "moto": "Moto",
        "camion": "Kamiyoŋ",
        "essence": "Esans",
        "diesel": "Diesel",
        "électrique": "Elektrik",
        "manuelle": "Eɗan",
        "automatique": "Otomatik",
        "neuf": "Kesum",
        "occasion": "Huutaama",
        "très bon état": "Haal moƴƴi no feewi",
        "bon état": "Haal moƴƴi",
        "mauvais état": "Haal boni",
        "guinée": "Gine",
        "sierra leone": "Siera Leon",
        "homme": "Gorko",
        "femme": "Debbo",
        "mixte": "Fuu",
        "oui": "Eey",
        "non": "Alaa"
    }

    valeurs_wo = {
        "voiture": "Woto",
        "moto": "Motosikal",
        "camion": "Kamiyoŋ",
        "essence": "Benzin",
        "diesel": "Diesel",
        "électrique": "Elektrik",
        "manuelle": "Manuel",
        "automatique": "Otomatik",
        "neuf": "Bees",
        "occasion": "Jëfandikoo nañu ko",
        "très bon état": "Ci xaalis bu baax lool",
        "bon état": "Ci xaalis bu baax",
        "mauvais état": "Ci xaalis bu bon",
        "guinée": "Gine",
        "sierra leone": "Siera Leon",
        "homme": "Góor",
        "femme": "Jigéen",
        "mixte": "Ñépp",
        "oui": "Waaw",
        "non": "Déedéet"
    }

    valeurs_bm = {
        "voiture": "Wotɔri",
        "moto": "Motosikili",
        "camion": "Kamin",
        "essence": "Benzini",
        "diesel": "Diesel",
        "électrique": "Elektriki",
        "manuelle": "Maniyɛli",
        "automatique": "Otɔmatik",
        "neuf": "Kura",
        "occasion": "Baara kɛra a la",
        "très bon état": "A ka ɲi kosɛbɛ",
        "bon état": "A ka ɲi",
        "mauvais état": "A ka jugu",
        "guinée": "Gine",
        "sierra leone": "Siera Leon",
        "homme": "Cɛ",
        "femme": "Muso",
        "mixte": "Cɛ ni muso",
        "oui": "Ɔwɔ",
        "non": "Ayi"
    }

    valeurs_kri = {
        "voiture": "Motoka",
        "moto": "Motobike",
        "camion": "Lori",
        "essence": "Petrol",
        "diesel": "Diesel",
        "électrique": "Electric",
        "manuelle": "Manual",
        "automatique": "Automatic",
        "neuf": "Nyu",
        "occasion": "Yus",
        "très bon état": "In very good condition",
        "bon état": "In good condition",
        "mauvais état": "In bad condition",
        "guinée": "Guinea",
        "sierra leone": "Sierra Leone",
        "homme": "Man",
        "femme": "Woman",
        "mixte": "For all",
        "oui": "Yes",
        "non": "No"
    }
    dictionnaires_noms_champs = {
        "fr": noms_champs,
        "en": noms_champs_en,
        "es": noms_champs_es,
        "de": noms_champs_de,
        "it": noms_champs_it,
        "pt": noms_champs_pt,
        "zh": noms_champs_zh,
        "ar": noms_champs_ar,
        "sw": noms_champs_sw,
        "ha": noms_champs_ha,
        "yo": noms_champs_yo,
        "ff": noms_champs_ff,
        "wo": noms_champs_wo,
        "bm": noms_champs_bm,
        "kri": noms_champs_kri
    }

    noms_champs_langue = dictionnaires_noms_champs.get(
        langue_cible
    )
    dictionnaires_valeurs = {
        "fr": {},
        "en": valeurs_en,
        "es": valeurs_es,
        "de": valeurs_de,
        "it": valeurs_it,
        "pt": valeurs_pt,
        "zh": valeurs_zh,
        "ar": valeurs_ar,
        "sw": valeurs_sw,
        "ha": valeurs_ha,
        "yo": valeurs_yo,
        "ff": valeurs_ff,
        "wo": valeurs_wo,
        "bm": valeurs_bm,
        "kri": valeurs_kri
    }

    valeurs_langue = dictionnaires_valeurs.get(
        langue_cible, {}
    )

    caracteristiques_html = ""

    for cle, libelle in noms_champs.items():

        valeur = details.get(cle)

        if valeur is not None and str(valeur).strip():

            valeur_affichee = str(valeur).strip()
            libelle_affiche = libelle

            # Traduction des noms des caractéristiques
            if noms_champs_langue:
                libelle_affiche = noms_champs_langue.get(
                    cle, libelle
                )
            else:
                libelle_affiche = traduire_texte(
                    libelle, "fr", langue_cible
                )

            # Traduction des valeurs
            valeur_cle = valeur_affichee.lower()

            valeur_traduite = valeurs_langue.get(
                valeur_cle
            )

            if valeur_traduite:
                valeur_affichee = valeur_traduite

            elif langue_cible != "fr":
                valeur_affichee = traduire_texte(
                    valeur_affichee, "fr", langue_cible
                )

            # Préserver les marques, modèles et nombres
            if cle in (
                "marque",
                "marque_vehicule",
                "modele_vehicule",
                "annee_vehicule",
                "kilometrage",
                "superficie",
                "maison_superficie",
                "chambres",
                "salles_bain",
                "salons",
                "etages",
                "portes",
                "quantite",
                "contenance",
                "expiration",
                "peremption"
            ):
                valeur_affichee = valeur

            libelle_securise = html_lib.escape(
                str(libelle_affiche)
            )

            valeur_securisee = html_lib.escape(
                str(valeur_affichee)
            )

            caracteristiques_html += (
                f"<p><strong>{libelle_securise} :</strong> "
                f"{valeur_securisee}</p>"
            )
    # Galerie : conserver les URL originales pour JavaScript
    urls_galerie = []

    photo_galerie = str(produit.get("photo") or "").strip()

    if photo_galerie:
        urls_galerie.append(photo_galerie)

    for url_photo in photos_supplementaires[:8]:
        url_originale = str(url_photo or "").strip()

        if url_originale:
            urls_galerie.append(url_originale)

    galerie_html = ""

    if urls_galerie:
        galerie_html = '<div style="display:flex;flex-wrap:wrap;gap:10px;">'

        for index, url in enumerate(urls_galerie):
            url_securisee = html_lib.escape(url, quote=True)

            galerie_html += f"""
                <img src="{url_securisee}"
                     onclick="ouvrirGalerie({index})"
                     style="width:150px;height:120px;object-fit:cover;
                            border-radius:10px;cursor:pointer;">
            """

        galerie_html += "</div>"
    else:
        galerie_html = f"<p>📦 {textes_page['aucune_photo']}</p>"

    urls_galerie_js = json.dumps(
        urls_galerie
    ).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")

    if not utilisateur_id:
        contact_html = (
            f'<a href="/connexion">{textes_page["connexion"]}</a>'
        )

    elif not vendeur_id:
        contact_html = (
            f'<p>{textes_page["indisponible"]}</p>'
        )

    elif str(utilisateur_id) == str(vendeur_id):
        contact_html = (
            f'<p>{textes_page["vous_vendeur"]}</p>'
        )

    else:
        contact_html = f"""
            <form action="/conversation/creer/{identifiant}" method="post">
                <button type="submit">{textes_page["contacter"]}</button>
            </form>
        """

    textes_js = json.dumps({
        "calcul": textes_page["calcul"],
        "conversion_indisponible": textes_page["conversion_indisponible"],
        "prix_devise": textes_page["prix_devise"],
        "taux_indisponibles": textes_page["taux_indisponibles"],
        "montant_invalide": textes_page["montant_invalide"]
    })

    return HTMLResponse(f"""
        <!DOCTYPE html>
        <html lang="{langue_cible}" dir="{'rtl' if langue_cible == 'ar' else 'ltr'}">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{nom} - MY BUSINESS</title>
        </head>

        <body style="font-family:Arial;background:#f4f6f9;padding:20px;">

            <h1>MY MARKET - {textes_page["titre"]}</h1>

            {image}

            {galerie_html}

            <h2>{nom}</h2>

            {badge_vendeur_html}

            {description_html}

            {caracteristiques_html}

            <p>
                <strong>{textes_page["prix_original"]} :</strong>
                {prix_affiche} {devise}
            </p>

            <p id="prixConverti" style="color:green;font-weight:bold;">
                {textes_page["calcul"]}
            </p>

            <p>
                <strong>{textes_page["categorie"]} :</strong>
                {categorie}
            </p>

            <div style="border:1px solid #ddd;padding:15px;border-radius:10px;margin:15px 0;">

                <h3>{textes_page["convertisseur"]}</h3>

                <input type="number" id="montantConversion"
                       placeholder="{textes_page["montant"]}"
                       min="0" step="any">

                <select id="deviseSource">
                    <option value="GNF">GNF</option>
                    <option value="SLE" selected>SLE</option>
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                </select>

                <select id="deviseCible">
                    <option value="GNF">GNF</option>
                    <option value="SLE">SLE</option>
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                </select>

                <button type="button" onclick="convertirManuellement()">
                    {textes_page["convertir"]}
                </button>

                <p id="resultatConversion"></p>
            </div>

            <p>
                <strong>{textes_page["etat"]} :</strong>
                {etat}
            </p>

            {taille_html}

            <p>
                <strong>{textes_page["vendeur"]} :</strong>
                {boutique}
            </p>

            {profil_vendeur_html}

            {contact_html}

            <div id="galerieModal"
                 style="display:none;position:fixed;inset:0;
                        background:rgba(0,0,0,0.95);z-index:9999;
                        align-items:center;justify-content:center;">

                <button onclick="changerPhoto(-1)"
                        style="position:absolute;left:15px;top:50%;font-size:35px;">
                    ❮
                </button>

                <img id="photoGrande"
                     style="max-width:85%;max-height:80%;object-fit:contain;">

                <button onclick="changerPhoto(1)"
                        style="position:absolute;right:15px;top:50%;font-size:35px;">
                    ❯
                </button>

                <button onclick="fermerGalerie()"
                        style="position:absolute;top:15px;right:15px;font-size:25px;">
                    ✕
                </button>
            </div>

            <script>
            const photosGalerie = {urls_galerie_js};
            let indexPhoto = 0;

            const prixOriginal = {prix_js};
            const deviseVendeur = {devise_js};
            const deviseAcheteur = {devise_acheteur_js};
            const textes = {textes_js};

            let tauxDevises = null;

            if (photosGalerie.length === 0) {{
                console.log("Aucune photo dans la galerie");
            }}

            function ouvrirGalerie(index) {{
                indexPhoto = index;
                document.getElementById("photoGrande").src = photosGalerie[indexPhoto];
                document.getElementById("galerieModal").style.display = "flex";
            }}

            function changerPhoto(direction) {{
                if (photosGalerie.length === 0) return;
                indexPhoto = (indexPhoto + direction + photosGalerie.length) % photosGalerie.length;
                document.getElementById("photoGrande").src = photosGalerie[indexPhoto];
            }}

            function fermerGalerie() {{
                document.getElementById("galerieModal").style.display = "none";
            }}

            async function chargerTaux() {{
                try {{
                    const reponse = await fetch("https://open.er-api.com/v6/latest/USD");
                    const donnees = await reponse.json();

                    if (donnees.result !== "success") {{
                        throw new Error("Taux indisponibles");
                    }}

                    tauxDevises = donnees.rates;
                    afficherPrixConverti();

                }} catch (erreur) {{
                    document.getElementById("prixConverti").textContent =
                        textes.conversion_indisponible;
                }}
            }}

            function convertirMontant(montant, source, cible) {{
                if (!tauxDevises || !tauxDevises[source] || !tauxDevises[cible]) {{
                    return null;
                }}

                return montant / tauxDevises[source] * tauxDevises[cible];
            }}

            function afficherPrixConverti() {{
                const resultat = convertirMontant(
                    prixOriginal, deviseVendeur, deviseAcheteur
                );

                const affichage = document.getElementById("prixConverti");

                if (resultat === null) {{
                    affichage.textContent = textes.taux_indisponibles;
                    return;
                }}

                affichage.textContent =
                    textes.prix_devise +
                    resultat.toLocaleString("fr-FR", {{maximumFractionDigits: 2}}) +
                    " " + deviseAcheteur;
            }}

            function convertirManuellement() {{
                const montant = parseFloat(
                    document.getElementById("montantConversion").value
                );

                const source = document.getElementById("deviseSource").value;
                const cible = document.getElementById("deviseCible").value;
                const affichage = document.getElementById("resultatConversion");

                if (!Number.isFinite(montant) || montant < 0) {{
                    affichage.textContent = textes.montant_invalide;
                    return;
                }}

                const resultat = convertirMontant(montant, source, cible);

                if (resultat === null) {{
                    affichage.textContent = textes.taux_indisponibles;
                    return;
                }}

                affichage.textContent =
                    resultat.toLocaleString("fr-FR", {{maximumFractionDigits: 2}}) +
                    " " + cible;
            }}

            chargerTaux();
            </script>

            <p>
                <strong>{textes_page["ville"]} :</strong>
                {ville}
            </p>

            <p>
                <strong>{textes_page["pays"]} :</strong>
                {pays}
            </p>

            <a href="/market">{textes_page["retour"]}</a>

        </body>
        </html>
    """)
