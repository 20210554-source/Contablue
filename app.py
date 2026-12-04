"""ContaBlue: cuenta flores y bayas de arándano con una foto (Roboflow) y estima la producción.

Ejecutar:  streamlit run app.py     (requiere Streamlit >= 1.52)
"""
import hashlib
import io
from datetime import datetime

import pandas as pd
import streamlit as st
from PIL import Image

import nucleo

try:
    import imagenes_guia
    _ICONO = imagenes_guia.imagen("icono")
except Exception:  # sin el módulo de imágenes la app funciona igual
    imagenes_guia, _ICONO = None, "🫐"

st.set_page_config(
    page_title="ContaBlue · Conteo de arándanos",
    page_icon=_ICONO,
    layout="centered",
    initial_sidebar_state="collapsed",
)

# =====================================================================
# Caché compartida entre dispositivos para evitar lentitud y trabas
# =====================================================================
@st.cache_data(show_spinner=False, max_entries=16)
def obtener_imagen_guia_cache(clave: str):
    """Decodifica una sola vez las ilustraciones de la guía para todos los celulares."""
    if imagenes_guia is None:
        return None
    return imagenes_guia.imagen_guia(clave)


@st.cache_data(show_spinner=False, max_entries=64)
def detectar_en_cache(huella: str, datos_img: bytes, api_key: str, model_id: str,
                      confianza: float, solape: float, usar_mos: bool):
    """Evita repetir llamadas o procesamiento pesado si la foto ya fue analizada."""
    img = nucleo.preparar_imagen(io.BytesIO(datos_img), 1600 if usar_mos else 1280)
    problemas = nucleo.calidad_foto(img)
    gps = nucleo.gps_exif(datos_img)

    def una(tile):
        return nucleo.detectar(tile, api_key, model_id, confianza, solape)

    pred = nucleo.detectar_mosaicos(img, una) if usar_mos else una(img)
    return img, pred, problemas, gps


# =====================================================================
# Estilo (paleta arándano + cámara grande + Modo Sol para campo)
# =====================================================================
st.session_state.setdefault("modo_sol", False)

if st.session_state.modo_sol:
    st.markdown(
        """
<style>
.block-container { padding-top: 0.8rem; padding-bottom: 3rem; max-width: 780px; }
footer { visibility: hidden; }
.stApp { background-color: #ffffff; color: #000000; }

.hero { position: relative; overflow: hidden; color: #ffffff;
  background: #0f172a; border: 3px solid #000000;
  padding: 1.3rem; border-radius: 20px; margin-bottom: 0.8rem; }
.hero .titulo { font-size: 2.3rem; font-weight: 900; letter-spacing: -0.5px; line-height: 1.05; }
.hero .sub { opacity: 1; margin-top: 0.4rem; font-size: 1.08rem; font-weight: 600; }
.hero .chips { margin-top: 0.8rem; }
.hero .chip { display: inline-block; background: #1e293b; border: 1.5px solid #ffffff; border-radius: 999px;
  padding: 0.22rem 0.75rem; font-size: 0.9rem; font-weight: 700; margin: 0 0.3rem 0.3rem 0; }
.bola { display: none; }

.stTabs [data-baseweb="tab-list"] { gap: 0.45rem; overflow-x: auto; padding-bottom: 0.3rem; }
.stTabs [data-baseweb="tab"] { background: #ffffff; border: 2.5px solid #0f172a; border-radius: 16px;
  padding: 0.7rem 1.15rem; height: auto; white-space: nowrap; color: #0f172a; font-weight: 800; font-size: 1.05rem; }
.stTabs [aria-selected="true"] { background: #0f172a; color: #ffffff !important; border-color: #0f172a; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

.paso { display: flex; align-items: center; gap: 0.6rem; margin: 1.2rem 0 0.4rem 0;
  font-size: 1.3rem; font-weight: 900; color: #000000; }
.paso .num { background: #0f172a; color: #fff; width: 2rem; height: 2rem; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center; font-size: 1.05rem; }
.subt { color: #1e293b; font-size: 1rem; font-weight: 600; margin-bottom: 0.5rem; }

[data-testid="stMetric"] { background: #ffffff; border: 2.5px solid #0f172a; border-radius: 18px; padding: 0.9rem 1rem; }
[data-testid="stMetricLabel"] { color: #0f172a; font-weight: 800; font-size: 1rem; }
[data-testid="stMetricValue"] { color: #000000; font-weight: 900; font-size: 1.8rem; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; border: 2.5px solid #0f172a !important; }
.stButton > button, .stDownloadButton > button { border-radius: 16px; font-weight: 900; min-height: 4rem;
  font-size: 1.18rem !important; border: 2.5px solid #0f172a !important; }

/* Cámara y cargador extra grandes */
[data-testid="stCameraInput"] { border: 3px solid #0f172a; border-radius: 20px; padding: 0.5rem; background: #f8fafc; }
[data-testid="stCameraInput"] video, [data-testid="stCameraInput"] img {
  width: 100% !important; min-height: 360px !important; max-height: 540px !important; object-fit: cover; border-radius: 16px; }
[data-testid="stCameraInput"] button { min-height: 4.2rem !important; font-size: 1.2rem !important; font-weight: 900 !important; }
[data-testid="stFileUploader"] section { border: 3px dashed #0f172a !important; border-radius: 18px !important;
  padding: 1.6rem 1.2rem !important; min-height: 140px !important; background: #f8fafc !important; }
[data-testid="stFileUploader"] button { min-height: 3.6rem !important; font-size: 1.1rem !important; font-weight: 900 !important; }

img { border-radius: 16px; border: 2px solid #0f172a; }
.tarjeta-campo { background: #ffffff; border: 2.5px solid #0f172a; border-radius: 18px;
  padding: 0.9rem 1rem; margin-bottom: 0.7rem; }
.tarjeta-campo .tc-tit { font-size: 1.12rem; font-weight: 900; color: #000000; margin-bottom: 0.25rem; }
.tarjeta-campo .tc-txt { font-size: 0.98rem; font-weight: 600; color: #1e293b; }

@media (max-width: 640px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.5rem !important; }
  [data-testid="stColumn"], [data-testid="column"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
  [data-testid="stMetric"] { padding: 0.65rem; }
  [data-testid="stMetricValue"] { font-size: 1.45rem; }
}

.estado { border-radius: 14px; padding: 0.75rem 1rem; font-weight: 900; font-size: 1.05rem;
  margin: 0.5rem 0 0.7rem 0; color: #fff; border: 2px solid #000; }
.estado.madura { background: #1d4ed8; } .estado.verde { background: #15803d; } .estado.mezcla { background: #6d28d9; }
.resultado { color: #fff; border-radius: 22px; padding: 1.4rem 1.5rem; margin: 0.8rem 0;
  background: #0f172a; border: 3px solid #000000; }
.resultado .etq { font-size: 1.05rem; font-weight: 700; }
.resultado .valor { font-size: 2.8rem; font-weight: 900; line-height: 1.1; }
.resultado .margen { font-size: 1.05rem; font-weight: 700; margin-top: 0.15rem; }
.resultado .det { font-size: 0.98rem; font-weight: 600; margin-top: 0.5rem; }
.resultado .ton { margin-top: 0.7rem; padding-top: 0.6rem; border-top: 2px solid rgba(255,255,255,0.4);
  font-size: 1.15rem; font-weight: 900; }
.badge { display: inline-block; border-radius: 999px; padding: 0.18rem 0.85rem; font-size: 0.88rem;
  font-weight: 800; color: #fff; margin-left: 0.5rem; vertical-align: middle; }
.badge.alta { background: #15803d; } .badge.media { background: #b45309; } .badge.baja { background: #b91c1c; }
.vacio { text-align: center; padding: 2rem 1rem; color: #0f172a; font-weight: 700; background: #f8fafc;
  border: 2.5px dashed #0f172a; border-radius: 20px; }
.vacio .ico { font-size: 2.6rem; }
.inicio { background: #f8fafc; border: 2px solid #0f172a; border-left: 8px solid #0f172a; border-radius: 16px;
  padding: 1rem 1.1rem; margin-bottom: 0.8rem; color: #000000; font-size: 1rem; }
</style>
""",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
<style>
.block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 780px; }
footer { visibility: hidden; }

.hero { position: relative; overflow: hidden; color: #fff;
  background: linear-gradient(135deg, #1b1f4b 0%, #3f4a9e 60%, #5d6cd6 100%);
  padding: 1.5rem 1.5rem 1.3rem 1.5rem; border-radius: 24px; margin-bottom: 0.8rem;
  box-shadow: 0 10px 26px rgba(27, 31, 75, 0.30); }
.hero .titulo { font-size: 2.2rem; font-weight: 800; letter-spacing: -0.5px; line-height: 1.05; }
.hero .sub { opacity: 0.92; margin-top: 0.4rem; font-size: 1rem; max-width: 80%; }
.hero .chips { margin-top: 0.8rem; }
.hero .chip { display: inline-block; background: rgba(255,255,255,0.16); border-radius: 999px;
  padding: 0.18rem 0.7rem; font-size: 0.82rem; margin: 0 0.3rem 0.3rem 0; }
.bola { position: absolute; border-radius: 50%;
  background: radial-gradient(circle at 30% 28%, #9aa6ff 0%, #4b5cc4 42%, #1b1f4b 100%);
  box-shadow: inset -4px -6px 10px rgba(0,0,0,0.25); }
.bola::after { content: ""; position: absolute; top: 12%; left: 40%; width: 20%; height: 20%;
  border-radius: 50%; background: rgba(15,18,50,0.55); }
.b1 { width: 92px; height: 92px; right: -14px; top: -18px; opacity: 0.95; }
.b2 { width: 58px; height: 58px; right: 78px; bottom: -14px; opacity: 0.85; }
.b3 { width: 38px; height: 38px; right: 22px; bottom: 34px; opacity: 0.8; }

.stTabs [data-baseweb="tab-list"] { gap: 0.45rem; overflow-x: auto; padding-bottom: 0.25rem; }
.stTabs [data-baseweb="tab"] { background: #ffffff; border: 1.5px solid #dfe3f5; border-radius: 999px;
  padding: 0.65rem 1.15rem; height: auto; white-space: nowrap; color: #3f4a9e; font-weight: 700; font-size: 1rem; }
.stTabs [aria-selected="true"] { background: #4b5cc4; color: #ffffff !important; border-color: #4b5cc4; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

.paso { display: flex; align-items: center; gap: 0.6rem; margin: 1.3rem 0 0.4rem 0;
  font-size: 1.25rem; font-weight: 800; color: #1b1f4b; }
.paso .num { background: #4b5cc4; color: #fff; width: 1.9rem; height: 1.9rem; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center; font-size: 1rem; }
.subt { color: #5b6190; font-size: 0.95rem; margin-bottom: 0.4rem; }

[data-testid="stMetric"] { background: #ffffff; border: 1.5px solid #dfe3f5; border-radius: 18px;
  padding: 0.85rem 1rem; box-shadow: 0 3px 12px rgba(27, 31, 75, 0.08); }
[data-testid="stMetricLabel"] { color: #5b6190; font-weight: 700; }
[data-testid="stMetricValue"] { color: #1b1f4b; font-weight: 800; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; box-shadow: 0 2px 10px rgba(27, 31, 75, 0.05); }
.stButton > button, .stDownloadButton > button { border-radius: 16px; font-weight: 800; min-height: 3.8rem;
  font-size: 1.15rem !important; box-shadow: 0 3px 8px rgba(27, 31, 75, 0.12); }

/* Cámara y cargador extra grandes */
[data-testid="stCameraInput"] { border: 2.5px solid #4b5cc4; border-radius: 20px; padding: 0.5rem; background: #f8f9ff; }
[data-testid="stCameraInput"] video, [data-testid="stCameraInput"] img {
  width: 100% !important; min-height: 360px !important; max-height: 540px !important; object-fit: cover; border-radius: 16px; }
[data-testid="stCameraInput"] button { min-height: 4.2rem !important; font-size: 1.18rem !important; font-weight: 800 !important; }
[data-testid="stFileUploader"] section { border: 2.5px dashed #4b5cc4 !important; border-radius: 18px !important;
  padding: 1.6rem 1.2rem !important; min-height: 140px !important; background: #f8f9ff !important; }
[data-testid="stFileUploader"] button { min-height: 3.6rem !important; font-size: 1.1rem !important; font-weight: 800 !important; }

img { border-radius: 16px; }
.tarjeta-campo { background: #ffffff; border: 1.5px solid #dfe3f5; border-radius: 18px;
  padding: 0.9rem 1rem; margin-bottom: 0.7rem; box-shadow: 0 3px 12px rgba(27, 31, 75, 0.07); }
.tarjeta-campo .tc-tit { font-size: 1.08rem; font-weight: 800; color: #1b1f4b; margin-bottom: 0.25rem; }
.tarjeta-campo .tc-txt { font-size: 0.94rem; color: #4a507a; }

@media (max-width: 640px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.5rem !important; }
  [data-testid="stColumn"], [data-testid="column"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
  [data-testid="stMetric"] { padding: 0.65rem; }
  [data-testid="stMetricValue"] { font-size: 1.4rem; }
  .hero .titulo { font-size: 1.9rem; } .hero .sub { max-width: 100%; }
}

.estado { border-radius: 14px; padding: 0.65rem 1rem; font-weight: 700; margin: 0.5rem 0 0.7rem 0; color: #fff; }
.estado.madura { background: #4b5cc4; } .estado.verde { background: #2f9e6e; } .estado.mezcla { background: #7a6ad8; }
.resultado { color: #fff; border-radius: 24px; padding: 1.4rem 1.5rem; margin: 0.8rem 0;
  background: linear-gradient(135deg, #1b1f4b 0%, #3f4a9e 100%); box-shadow: 0 10px 26px rgba(27, 31, 75, 0.28); }
.resultado .etq { font-size: 0.95rem; opacity: 0.9; }
.resultado .valor { font-size: 2.6rem; font-weight: 800; line-height: 1.1; }
.resultado .margen { font-size: 1rem; opacity: 0.95; margin-top: 0.1rem; }
.resultado .det { font-size: 0.92rem; opacity: 0.9; margin-top: 0.5rem; }
.resultado .ton { margin-top: 0.7rem; padding-top: 0.6rem; border-top: 1px solid rgba(255,255,255,0.25);
  font-size: 1.05rem; font-weight: 700; }
.badge { display: inline-block; border-radius: 999px; padding: 0.15rem 0.8rem; font-size: 0.82rem;
  font-weight: 700; color: #fff; margin-left: 0.5rem; vertical-align: middle; }
.badge.alta { background: #2f9e6e; } .badge.media { background: #e0a100; } .badge.baja { background: #d9534f; }
.vacio { text-align: center; padding: 2rem 1rem; color: #5b6190; background: #fff;
  border: 1.5px dashed #b9c0ee; border-radius: 20px; }
.vacio .ico { font-size: 2.4rem; }
.inicio { background: #fff; border: 1.5px solid #dfe3f5; border-left: 6px solid #4b5cc4; border-radius: 16px;
  padding: 0.9rem 1.1rem; margin-bottom: 0.8rem; color: #1b1f4b; }
</style>
""",
        unsafe_allow_html=True,
    )


def paso(numero, texto):
    st.markdown(f'<div class="paso"><span class="num">{numero}</span>{texto}</div>', unsafe_allow_html=True)


# =====================================================================
# Estado y valores por defecto (aislados por sesión para multiusuario)
# =====================================================================
def secreto(nombre, defecto=""):
    try:
        return st.secrets.get(nombre, defecto)
    except Exception:
        return defecto


DEFECTOS = {
    "api_key": secreto("ROBOFLOW_API_KEY"),
    "model_id": secreto("ROBOFLOW_MODEL_ID"),
    "confianza": 0.40,
    "solape": 0.50,
    "clases_flor": "flor, flores, flower",
    "clases_verde": "baya_verde, verde, green, unripe",
    "clases_madura": "baya_madura, madura, maduro, ripe, azul",
    "unidades_ha": 10000.0,
    "factor_oclusion": 1.30,
    "tasa_cuajado": 0.60,
    "peso_baya": 2.0,
    "area_ha": 1.0,
    "responsable": "",
    "hoja_url": secreto("SHEETS_URL"),
    "hoja_token": secreto("SHEETS_TOKEN"),
    "hoja_enlace": secreto("SHEETS_LINK"),
    "hoja_auto": True,
    "avanzado": False,
    "consultas": 0,
}
PERSISTENTES = ["confianza", "solape", "clases_flor", "clases_verde", "clases_madura",
                "unidades_ha", "factor_oclusion", "tasa_cuajado", "peso_baya", "area_ha", "responsable"]

for k, v in DEFECTOS.items():
    st.session_state.setdefault(k, v)
for k, v in {"muestras": [], "calib": [], "ver": 0, "ed_ver": 0, "mosaicos": False, "lote_txt": "Lote 1"}.items():
    st.session_state.setdefault(k, v)

VARIEDADES = ["Ventura", "Biloxi", "Emerald", "Snowchaser", "Sekoya Pop", "Legacy", "Duke", "Misty", "Otra"]
ETAPAS = ["Floración", "Cuajado", "Fruto verde", "Maduración", "Cosecha"]
UNIDADES = ["Planta", "Metro de hilera", "Rama"]
MUESTRAS_META = 20


def csv_lista(texto):
    return [c.strip() for c in texto.split(",") if c.strip()]


def mensaje_error(e):
    t = str(e)
    tl = t.lower()
    if any(s in tl for s in ("401", "403", "unauthorized", "forbidden", "invalid api key")):
        return ("La **API key** no es válida o no tiene permiso (o no hay créditos). Quien administra la app debe "
                f"revisarla en Streamlit → Secrets.\n\nDetalle técnico: `{t[:200]}`")
    if "404" in tl or "not found" in tl or "no such model" in tl:
        return ("No se encontró el modelo. Revisa que el **Model ID** esté bien copiado y que el modelo esté entrenado."
                f"\n\nDetalle técnico: `{t[:200]}`")
    if any(s in tl for s in ("timeout", "timed out", "connection", "resolve", "unreachable")):
        return "No hay conexión con Roboflow. Revisa tu internet e inténtalo de nuevo."
    if "429" in tl or "rate" in tl or "quota" in tl or "limit" in tl:
        return "Se alcanzó el límite de uso de tu cuenta de Roboflow. Espera un momento o revisa tu plan."
    return f"No se pudo analizar la foto: {t[:200]}"


def mensaje_hoja_error(e):
    t = str(e)
    tl = t.lower()
    if any(s in tl for s in ("timeout", "timed out", "connection", "resolve", "unreachable", "max retries")):
        return ("Sin conexión con tu hoja. La muestra quedó guardada en el celular; "
                "podrás enviarla después desde 📊 Resumen.")
    if "404" in tl:
        return "No se encontró el script. Revisa la dirección (debe terminar en /exec)."
    return t[:220]


def hoja_configurada():
    return bool(st.session_state.hoja_url and st.session_state.hoja_token)


def enviar_pendientes(lista=None):
    """Envía a la hoja las muestras pendientes (o la lista dada). Devuelve (mensaje, ok)."""
    pend = lista if lista is not None else [m for m in st.session_state.muestras if m.get("sync") != "ok"]
    if not pend:
        return "No hay muestras pendientes de enviar.", True
    try:
        res = nucleo.enviar_a_hoja(st.session_state.hoja_url, st.session_state.hoja_token, pend)
    except Exception as e:
        return "⚠️ " + mensaje_hoja_error(e), False
    for m in pend:
        m["sync"] = "ok"
    return f"☁️ Enviadas a tu hoja: {res.get('agregadas', 0)} nuevas, {res.get('actualizadas', 0)} actualizadas.", True


# ---------- Callbacks ----------
def agregar_par_calibracion():
    real, det = st.session_state.get("cal_real", 0), st.session_state.get("cal_det", 0)
    if det > 0:
        st.session_state.calib.append((int(real), int(det)))


def aplicar_factor():
    f = nucleo.factor_calibracion(st.session_state.calib)
    if f:
        st.session_state["factor_oclusion"] = round(min(max(f, 0.5), 3.0), 2)


def limpiar_calibracion():
    st.session_state.calib = []


def usar_valor(clave, valor):
    st.session_state[clave] = valor


def restablecer_ajustes():
    for k in PERSISTENTES:
        st.session_state[k] = DEFECTOS[k]


# =====================================================================
# Cabecera + Barra rápida de Modo Campo
# =====================================================================
n_total = len(st.session_state.muestras)
chip_guardado = '<span class="chip">🤖 Conteo automático</span>'
if hoja_configurada():
    chip_guardado += '<span class="chip">☁️ Hoja conectada</span>'
st.markdown(
    f"""
<div class="hero">
<div class="bola b1"></div><div class="bola b2"></div><div class="bola b3"></div>
<div class="titulo">ContaBlue</div>
<div class="sub">Cuenta flores y bayas de arándano con una foto y estima tu cosecha.</div>
<div class="chips"><span class="chip">📷 {n_total} muestras</span><span class="chip">🫐 Roboflow</span><span class="chip">📈 kg/ha</span>{chip_guardado}</div>
</div>
""",
    unsafe_allow_html=True,
)

c_sol, c_av = st.columns(2)
with c_sol:
    lbl_sol = "☀️ Modo Sol: ACTIVADO" if st.session_state.modo_sol else "☀️ Activar Modo Sol (Campo)"
    if st.button(lbl_sol, width="stretch", help="Aumenta el contraste y el tamaño de botones para leer bajo el sol."):
        st.session_state.modo_sol = not st.session_state.modo_sol
        st.rerun()
with c_av:
    lbl_av = "⚙️ Modo: Avanzado" if st.session_state.avanzado else "🌱 Modo: Simple (Campo)"
    if st.button(lbl_av, width="stretch", help="Cambia entre vista simple para campo y vista avanzada con calibración."):
        st.session_state.avanzado = not st.session_state.avanzado
        st.rerun()

avanzado = st.session_state.avanzado

if avanzado:
    tab_cap, tab_res, tab_aj, tab_guia = st.tabs(["📷 Capturar", "📊 Resumen", "⚙️ Ajustes", "📖 Guía"])
else:
    tab_cap, tab_res, tab_guia = st.tabs(["📷 Capturar", "📊 Resumen", "📖 Guía"])
    tab_aj = None

# =====================================================================
# AJUSTES
# =====================================================================
BLOQ_RF = bool(secreto("ROBOFLOW_API_KEY") and secreto("ROBOFLOW_MODEL_ID"))
BLOQ_HOJA = bool(secreto("SHEETS_URL") and secreto("SHEETS_TOKEN"))


def ajustes():
    with st.expander("🔌 Conexión con Roboflow", expanded=not st.session_state.api_key):
        if BLOQ_RF:
            st.success("🔒 Conexión configurada de forma segura en el servidor.")
        else:
            st.warning("Falta conectar Roboflow. Guarda ROBOFLOW_API_KEY y ROBOFLOW_MODEL_ID en Streamlit → Secrets.")
        st.slider("Confianza mínima", 0.05, 0.95, step=0.05, key="confianza",
                  help="Súbela si detecta cosas que no son frutos; bájala si se le pasan frutos.")
        st.slider("Solape máximo (NMS)", 0.1, 0.9, step=0.05, key="solape",
                  help="Evita contar dos veces el mismo fruto.")
        if st.button("🔎 Probar conexión con Roboflow", width="stretch"):
            if not (st.session_state.api_key and st.session_state.model_id):
                st.warning("Roboflow aún no está conectado (faltan los Secrets).")
            else:
                try:
                    with st.spinner("Probando…"):
                        nucleo.detectar(Image.new("RGB", (96, 96), "white"), st.session_state.api_key,
                                        st.session_state.model_id, 0.5, 0.5)
                    st.success("✅ Conexión correcta: tu API key y tu modelo funcionan.")
                except Exception as e:
                    st.error(mensaje_error(e))

    if BLOQ_HOJA:
        with st.expander("☁️ Google Sheets"):
            st.success("🔒 Hoja conectada de forma segura.")
            st.toggle("Enviar automáticamente al guardar cada muestra", key="hoja_auto")
            if st.button("🔎 Probar conexión con la hoja", width="stretch"):
                try:
                    with st.spinner("Probando…"):
                        nucleo.enviar_a_hoja(st.session_state.hoja_url, st.session_state.hoja_token, [], accion="probar")
                    st.success("✅ Conexión correcta: la app puede escribir en tu hoja.")
                except Exception as e:
                    st.error(mensaje_hoja_error(e))

    with st.expander("🏷️ Clases del modelo"):
        st.caption("Escribe los nombres tal como están en tu proyecto de Roboflow, separados por coma.")
        st.text_input("Clases de flores", key="clases_flor")
        st.text_input("Clases de bayas VERDES", key="clases_verde")
        st.text_input("Clases de bayas MADURAS", key="clases_madura")

    with st.expander("🌱 Parámetros de producción", expanded=True):
        st.number_input("Unidades de muestreo por hectárea", min_value=1.0, step=500.0, key="unidades_ha")
        st.number_input("Factor de corrección por oclusión", min_value=0.5, max_value=3.0, step=0.05, key="factor_oclusion")
        st.slider("Cuajado: flores que llegan a fruto", 0.0, 1.0, step=0.05, key="tasa_cuajado")
        st.number_input("Peso medio por baya (g)", min_value=0.1, step=0.1, key="peso_baya")
        st.button("↩️ Restablecer valores de ejemplo", on_click=restablecer_ajustes, width="stretch")

    with st.expander("🧰 Calculadoras de ayuda"):
        st.markdown("**Plantas o metros de hilera por hectárea**")
        h1, h2 = st.columns(2)
        d_hil = h1.number_input("Distancia entre hileras (m)", min_value=0.1, value=3.0, step=0.1, key="d_hil")
        d_pla = h2.number_input("Distancia entre plantas (m)", min_value=0.1, value=1.0, step=0.1, key="d_pla")
        plantas_ha = 10000.0 / (d_hil * d_pla)
        metros_ha = 10000.0 / d_hil
        g1, g2 = st.columns(2)
        g1.button(f"Usar {plantas_ha:,.0f} plantas/ha", on_click=usar_valor, args=("unidades_ha", float(round(plantas_ha))),
                  width="stretch")
        g2.button(f"Usar {metros_ha:,.0f} m de hilera/ha", on_click=usar_valor, args=("unidades_ha", float(round(metros_ha))),
                  width="stretch")

        st.markdown("**Peso medio de la baya**")
        p1, p2 = st.columns(2)
        n_b = p1.number_input("Nº de bayas pesadas", min_value=1, value=100, step=10, key="n_bayas_peso")
        g_b = p2.number_input("Peso total (g)", min_value=0.1, value=200.0, step=10.0, key="g_bayas_peso")
        prom = g_b / n_b
        st.button(f"Usar {prom:.2f} g por baya", on_click=usar_valor, args=("peso_baya", float(round(prom, 2))),
                  width="stretch")

        st.markdown("**Tasa de cuajado**")
        q1, q2 = st.columns(2)
        fl_m = q1.number_input("Flores marcadas", min_value=1, value=100, step=10, key="fl_marcadas")
        fr_c = q2.number_input("Frutos que cuajaron", min_value=0, value=60, step=5, key="fr_cuajados")
        tasa = min(fr_c / fl_m, 1.0)
        st.button(f"Usar cuajado de {tasa:.0%}", on_click=usar_valor, args=("tasa_cuajado", round(round(tasa / 0.05) * 0.05, 2)),
                  width="stretch")

    with st.expander("🎯 Calibrar el factor de oclusión"):
        st.caption("Cuenta a mano una planta o tramo y compara con lo que detecta la app.")
        cc1, cc2 = st.columns(2)
        cc1.number_input("Conteo real (a mano)", min_value=0, step=1, key="cal_real")
        cc2.number_input("Conteo de la app", min_value=0, step=1, key="cal_det")
        st.button("➕ Añadir par", on_click=agregar_par_calibracion, width="stretch")
        if st.session_state.calib:
            st.dataframe(pd.DataFrame(st.session_state.calib, columns=["Real", "App"]), hide_index=True)
            f = nucleo.factor_calibracion(st.session_state.calib)
            if f:
                st.metric("Factor calculado", f"{f:.2f}")
                b1, b2 = st.columns(2)
                b1.button("✅ Usar este factor", on_click=aplicar_factor, width="stretch")
                b2.button("🗑️ Borrar pares", on_click=limpiar_calibracion, width="stretch")


if avanzado:
    with tab_aj:
        ajustes()

# Lectura de ajustes
api_key = st.session_state.api_key
model_id = st.session_state.model_id
clases_flor = csv_lista(st.session_state.clases_flor)
clases_verde = csv_lista(st.session_state.clases_verde)
clases_madura = csv_lista(st.session_state.clases_madura)
clases_baya = clases_verde + clases_madura
NOMBRES = {c: "Flor" for c in clases_flor}
NOMBRES.update({c: "Verde" for c in clases_verde})
NOMBRES.update({c: "Madura" for c in clases_madura})
COLORES_CLASE = {c: "#e879a6" for c in clases_flor}
COLORES_CLASE.update({c: "#2f9e6e" for c in clases_verde})
COLORES_CLASE.update({c: "#4b5cc4" for c in clases_madura})
params = (st.session_state.unidades_ha, st.session_state.factor_oclusion,
          st.session_state.tasa_cuajado, st.session_state.peso_baya)


# =====================================================================
# CAPTURAR (100 % AUTOMÁTICO + UN SOLO BOTÓN DE CONFIRMACIÓN)
# =====================================================================
with tab_cap:
    if st.session_state.get("flash"):
        _f = st.session_state.pop("flash")
        (st.warning if "⚠️" in _f else st.success)(_f)

    if not st.session_state.muestras:
        st.markdown(
            '<div class="inicio"><b>Cómo empezar</b><br>'
            '1️⃣ Escribe el nombre del lote y elige la variedad.<br>'
            '2️⃣ Toma una foto de la planta o del tramo.<br>'
            '3️⃣ La app cuenta automáticamente y pulsas <b>Confirmar y guardar muestra</b>.</div>',
            unsafe_allow_html=True,
        )

    lotes_exist = sorted({m["lote"] for m in st.session_state.muestras})
    with st.container(border=True):
        st.markdown("**📍 Datos de la muestra**")
        c1, c2 = st.columns(2)
        c1.text_input("Nombre del lote", key="lote_txt", help="Escribe el nombre de la zona del campo.")
        variedad = c2.selectbox("Variedad", VARIEDADES)
        lote = st.session_state.lote_txt
        if lotes_exist:
            st.caption("Toca un lote ya creado para seleccionarlo rápido:")
            cols_lote = st.columns(min(len(lotes_exist), 4))
            for idx_lt, lt_item in enumerate(lotes_exist[:4]):
                cols_lote[idx_lt].button(f"📌 {lt_item}", key=f"q_lote_{idx_lt}",
                                         on_click=usar_valor, args=("lote_txt", lt_item), width="stretch")
        n_lote = sum(1 for m in st.session_state.muestras if m["lote"] == (lote or "").strip())
        st.progress(min(n_lote / MUESTRAS_META, 1.0), text=f"{n_lote} de {MUESTRAS_META} fotos en este lote")
        if avanzado:
            with st.expander("Más datos (opcional)"):
                c3, c4 = st.columns(2)
                etapa = c3.selectbox("Etapa del cultivo", ETAPAS)
                unidad = c4.selectbox("Unidad de muestreo", UNIDADES)
                st.text_input("Tu nombre (responsable)", key="responsable", placeholder="Ana Pérez")
                etiqueta = st.text_input("Etiqueta", placeholder="Hilera 4 - planta 12")
                nota = st.text_input("Nota", placeholder="Sombra, poda reciente…")
        else:
            etapa, unidad, etiqueta, nota = ETAPAS[2], UNIDADES[0], "", ""
            st.text_input("Tu nombre (opcional)", key="responsable", placeholder="Ana Pérez")

    if avanzado:
        st.toggle("🔬 Alta precisión (mosaicos)", key="mosaicos",
                  help="Analiza la foto en 4 partes para detectar bayas muy pequeñas.")

    if not (api_key and model_id):
        st.error("⚠️ Falta configurar ROBOFLOW_API_KEY y ROBOFLOW_MODEL_ID en Streamlit → Secrets para el conteo automático.")

    paso(1, "Toma la foto")
    st.markdown(f'<div class="subt">Misma distancia (40–50 cm) y encuadre en todas las fotos: cada foto es una '
                f'unidad de muestreo ({unidad.lower()}).</div>', unsafe_allow_html=True)

    origen = st.radio(
        "Modo de cámara",
        ["📸 Cámara grande en vivo", "📱 Subir foto / Cámara nativa"],
        horizontal=True,
    )

    if origen.startswith("📸"):
        archivo = st.camera_input("Encuadra la planta y toca el botón grande para capturar", key=f"cam_{st.session_state.ver}")
    else:
        archivo = st.file_uploader("Toca aquí para abrir cámara o galería", key=f"up_{st.session_state.ver}",
                                   type=["jpg", "jpeg", "png", "webp", "heic"])

    flores = verdes = maduras = 0
    if archivo is not None:
        datos = archivo.getvalue()
        huella = hashlib.md5(datos).hexdigest()
        usar_mos = bool(st.session_state.mosaicos and avanzado)
        clave_analisis = (huella, usar_mos, st.session_state.confianza, st.session_state.solape)

        # Solo ejecuta detección si cambió la foto o los parámetros (evita bloqueos al cambiar de pestaña)
        if st.session_state.get("firma_img") != clave_analisis:
            st.session_state.firma_img = clave_analisis
            st.session_state.pred = None
            st.session_state.error = None
            st.session_state.forzar = False

            if api_key and model_id:
                with st.spinner("Contando flores y bayas automáticamente…"):
                    try:
                        img_c, pred_c, probs_c, gps_c = detectar_en_cache(
                            huella, datos, api_key, model_id,
                            st.session_state.confianza, st.session_state.solape, usar_mos
                        )
                        st.session_state.img = img_c
                        st.session_state.problemas_foto = probs_c
                        st.session_state.gps = gps_c
                        st.session_state.pred = pred_c
                        st.session_state.consultas += (4 if usar_mos else 1)
                    except Exception as e:
                        st.session_state.error = mensaje_error(e)
            else:
                try:
                    st.session_state.img = nucleo.preparar_imagen(io.BytesIO(datos), 1280)
                except Exception:
                    st.session_state.img = None
                    st.session_state.error = "No se pudo leer el archivo de imagen."

        paso(2, "Resultado automático")
        problemas = st.session_state.get("problemas_foto") or []
        if problemas:
            st.warning("📷 Aviso de calidad: la foto " + " y ".join(problemas) + ". Si el conteo se ve bajo, toma otra foto.")

        if st.session_state.get("error"):
            st.error(st.session_state.error)

        pred = st.session_state.get("pred")
        img = st.session_state.get("img")

        if img is not None:
            if pred is not None:
                if avanzado:
                    t1, t2 = st.columns(2)
                    mostrar_cajas = t1.toggle("Mostrar cajas", value=True)
                    mostrar_nombres = t2.toggle("Verde o madura", value=True)
                else:
                    mostrar_cajas = mostrar_nombres = True

                if mostrar_cajas:
                    dibujo, _ = nucleo.dibujar(img, pred, COLORES_CLASE, NOMBRES, mostrar_nombres)
                else:
                    dibujo = img
                st.image(dibujo, width="stretch")

                conteo = nucleo.contar(pred)
                flores = sum(v for k, v in conteo.items() if k in clases_flor)
                verdes = sum(v for k, v in conteo.items() if k in clases_verde)
                maduras = sum(v for k, v in conteo.items() if k in clases_madura)
                sin_asignar = {k: v for k, v in conteo.items() if k not in clases_flor + clases_baya}
                if not conteo:
                    st.warning("No se detectaron frutos. Acércate a 40–50 cm o baja la confianza en ⚙️ Ajustes.")
                if sin_asignar:
                    st.info(f"Clases detectadas sin asignar: {sin_asignar}.")
            else:
                st.image(img, width="stretch")

        if pred is not None:
            total_f = verdes + maduras
            if total_f > 0:
                pct = maduras / total_f
                if pct >= 0.7:
                    est, cls = "Predominan las bayas MADURAS", "madura"
                elif pct <= 0.3:
                    est, cls = "Predominan las bayas VERDES", "verde"
                else:
                    est, cls = "Mezcla de bayas verdes y maduras", "mezcla"
                st.markdown(f'<div class="estado {cls}">{est} · {pct:.0%} maduras</div>', unsafe_allow_html=True)

            m1, m2, m3 = st.columns(3)
            m1.metric("🌸 Flores", int(flores))
            m2.metric("🟢 Verdes", int(verdes))
            m3.metric("🫐 Maduras", int(maduras))

            # UN SOLO BOTÓN PARA CONFIRMAR Y GUARDAR EL CONTEO AUTOMÁTICO
            if st.button("✅ Confirmar conteo y guardar muestra", type="primary", width="stretch"):
                n = len(st.session_state.muestras) + 1
                nueva = nucleo.sanear_muestra({
                    "hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "responsable": st.session_state.responsable,
                    "lote": (lote or "").strip() or "Lote 1",
                    "variedad": variedad,
                    "etapa": etapa,
                    "unidad": unidad,
                    "etiqueta": etiqueta or f"Muestra {n}",
                    "flores": int(flores),
                    "verdes": int(verdes),
                    "maduras": int(maduras),
                    "modo": "auto",
                    "nota": nota,
                    "lat": (st.session_state.get("gps") or (None, None))[0],
                    "lon": (st.session_state.get("gps") or (None, None))[1],
                })
                st.session_state.muestras.append(nueva)
                st.session_state.ultimo_lote = nueva["lote"]
                aviso = f"✅ Muestra {n} confirmada y guardada en «{nueva['lote']}»."
                if hoja_configurada() and st.session_state.hoja_auto:
                    with st.spinner("Enviando a Google Sheets…"):
                        texto_hoja, _ok = enviar_pendientes([nueva])
                    aviso += " " + texto_hoja
                st.session_state.flash = aviso
                st.session_state.ver += 1  # reinicia la cámara para la siguiente planta
                st.session_state.firma_img = None
                st.rerun()
    else:
        st.markdown('<div class="vacio"><div class="ico">📷</div>Usa la cámara grande de arriba para tomar la foto.</div>',
                    unsafe_allow_html=True)

# =====================================================================
# RESUMEN
# =====================================================================
with tab_res:
    if st.session_state.get("flash_res"):
        _f = st.session_state.pop("flash_res")
        (st.warning if "⚠️" in _f else st.success)(_f)
    todas = st.session_state.muestras
    st.markdown("**💾 Guardar tus datos**")
    cx, ch = st.columns(2)
    with cx:
        if todas:
            st.download_button(
                "📊 Descargar Excel", nucleo.generar_excel(todas, params, st.session_state.area_ha),
                "contablue.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch")
        else:
            st.button("📊 Descargar Excel", disabled=True, width="stretch", key="xl_off")
    with ch:
        if hoja_configurada() and todas:
            pend = [m for m in todas if m.get("sync") != "ok"]
            if st.button(f"☁️ Enviar a Google Sheets ({len(pend)})", disabled=not pend, width="stretch"):
                with st.spinner("Enviando…"):
                    st.session_state.flash_res, _ok = enviar_pendientes()
                st.rerun()
        else:
            st.button("☁️ Enviar a Google Sheets", disabled=True, width="stretch", key="gs_off")
    if not todas:
        st.caption("Se activan cuando guardes tu primera muestra.")
    elif not hoja_configurada():
        st.caption("Google Sheets no está conectado (opcional).")
    else:
        st.caption(f"{len(todas) - len([m for m in todas if m.get('sync') != 'ok'])} muestras ya están en tu hoja.")
        if st.session_state.hoja_enlace:
            st.link_button("📄 Abrir mi hoja de Google", st.session_state.hoja_enlace, width="stretch")
    st.divider()

    if not todas:
        st.markdown('<div class="vacio"><div class="ico">🫐</div>Aún no hay muestras guardadas.<br>'
                    'Ve a <b>📷 Capturar</b>, toma una foto y pulsa <b>Confirmar conteo</b>.</div>',
                    unsafe_allow_html=True)
    else:
        lotes = sorted({m["lote"] for m in todas})
        sel = st.selectbox("Lote a analizar", ["Todos los lotes"] + lotes)
        muestras = todas if sel.startswith("Todos") else [m for m in todas if m["lote"] == sel]
        r = nucleo.resumen(muestras, *params)

        n = r["n_muestras"]
        st.progress(min(n / MUESTRAS_META, 1.0), text=f"{n} de {MUESTRAS_META} muestras recomendadas")

        area = st.number_input("Área del lote (ha)", min_value=0.01, step=0.5, key="area_ha",
                               help="Sirve para convertir kg/ha en toneladas del lote.")
        margen_txt = (f'<div class="margen">± {r["margen"]:,.0f} kg/ha (95 % de confianza)</div>'
                      if r["margen"] is not None else
                      '<div class="margen">Añade más muestras para ver el margen de error</div>')
        ton = r["kg_ha_total"] * area / 1000.0
        cal = r["calidad"].lower()
        st.markdown(
            f"""
<div class="resultado">
<div class="etq">Producción total estimada<span class="badge {cal}">Confianza {cal}</span></div>
<div class="valor">{r['kg_ha_total']:,.0f} kg/ha</div>
{margen_txt}
<div class="det">🫐 Bayas ya formadas: {r['kg_ha_actual']:,.0f} kg/ha &nbsp;·&nbsp; 🌸 Desde flores: {r['kg_ha_desde_flores']:,.0f} kg/ha</div>
<div class="det">✅ Maduras ahora (listas para cosechar): {r['kg_ha_maduras']:,.0f} kg/ha</div>
<div class="ton">≈ {ton:,.2f} toneladas en {area:g} ha</div>
</div>
""",
            unsafe_allow_html=True,
        )
        if r["calidad"] == "Baja":
            st.warning("Confianza baja: toma más muestras (idealmente 20 o más) y repártelas por todo el lote.")

        k1, k2, k3 = st.columns(3)
        k1.metric("Muestras", n)
        k2.metric("🌸 Flores / u.", f"{r['flores_por_unidad']:.1f}")
        k3.metric("🫐 Bayas / u.", f"{r['bayas_por_unidad']:.1f}")
        if r["pct_madurez"] is not None:
            q1, q2, q3 = st.columns(3)
            q1.metric("🟢 Verdes / u.", f"{r['verdes_por_unidad']:.1f}")
            q2.metric("🫐 Maduras / u.", f"{r['maduras_por_unidad']:.1f}")
            q3.metric("Madurez", f"{r['pct_madurez']:.0%}")

        df = pd.DataFrame(muestras)
        df.insert(0, "N°", range(1, len(df) + 1))
        st.markdown("**Conteo por muestra**")
        if (df["verdes"] + df["maduras"]).sum() > 0:
            st.bar_chart(df.set_index("N°")[["flores", "verdes", "maduras"]], color=["#e879a6", "#2f9e6e", "#4b5cc4"])
        else:
            st.bar_chart(df.set_index("N°")[["flores", "bayas"]], color=["#e879a6", "#4b5cc4"])

        if len(lotes) > 1 and sel.startswith("Todos"):
            st.markdown("**Comparación entre lotes**")
            filas = []
            for lt in lotes:
                rr = nucleo.resumen([m for m in todas if m["lote"] == lt], *params)
                filas.append({"Lote": lt, "Muestras": rr["n_muestras"],
                              "Flores/u": round(rr["flores_por_unidad"], 1),
                              "Bayas/u": round(rr["bayas_por_unidad"], 1),
                              "Madurez": f"{rr['pct_madurez']:.0%}" if rr["pct_madurez"] is not None else "—",
                              "kg/ha": round(rr["kg_ha_total"]), "Confianza": rr["calidad"]})
            st.dataframe(pd.DataFrame(filas), hide_index=True)

        st.markdown("**📈 ¿Cómo avanza la madurez?**")
        ev = nucleo.evolucion_madurez(muestras)
        fechas = sorted({e["fecha"] for e in ev})
        if len(fechas) >= 2:
            tabla_ev = pd.DataFrame(ev).pivot_table(index="fecha", columns="lote", values="madurez") * 100
            st.line_chart(tabla_ev)
        else:
            st.caption("Cuando tengas muestras de **dos o más días** verás aquí cómo avanza la madurez de cada lote.")

        con_gps = [m for m in muestras if m.get("lat") is not None and m.get("lon") is not None]
        if con_gps:
            st.markdown("**📍 Dónde se tomaron las fotos**")
            st.map(pd.DataFrame([{"lat": m["lat"], "lon": m["lon"]} for m in con_gps]))

        st.markdown("**📤 Compartir**")
        try:
            st.download_button("📄 Descargar informe PDF",
                               nucleo.informe_pdf(muestras, params, area, "Todos los lotes" if sel.startswith("Todos") else sel),
                               "informe_contablue.pdf", "application/pdf", width="stretch")
        except Exception:
            st.caption("No se pudo preparar el informe PDF en este momento.")

        if st.button("↩️ Borrar la última muestra guardada", width="stretch"):
            st.session_state.muestras = st.session_state.muestras[:-1]
            st.session_state.ed_ver += 1
            st.session_state.flash_res = "↩️ Se borró la última muestra."
            st.rerun()

    if avanzado and todas:
        with st.expander("📋 Ver y editar todas las muestras"):
            columnas = ["etiqueta", "lote", "variedad", "etapa", "flores", "verdes", "maduras", "responsable",
                        "nota", "hora", "modo", "unidad", "sync", "id", "bayas"]
            base = pd.DataFrame(todas).reindex(columns=columnas)
            editado = st.data_editor(
                base, key=f"editor_{st.session_state.ed_ver}", num_rows="dynamic",
                disabled=["hora", "modo", "unidad", "sync"],
                column_config={
                    "flores": st.column_config.NumberColumn("🌸 Flores", min_value=0, step=1),
                    "verdes": st.column_config.NumberColumn("🟢 Verdes", min_value=0, step=1),
                    "maduras": st.column_config.NumberColumn("🫐 Maduras", min_value=0, step=1),
                    "sync": st.column_config.TextColumn("Enviada"),
                    "id": None, "bayas": None,
                },
            )
            if st.button("💾 Guardar cambios de la tabla", width="stretch"):
                originales = {m["id"]: m for m in todas}
                nuevas = []
                for fila in editado.to_dict("records"):
                    m = nucleo.sanear_muestra(fila)
                    vacia = not m["etiqueta"] and (m["flores"] + m["verdes"] + m["maduras"] + m["bayas"]) == 0
                    if vacia:
                        continue
                    o = originales.get(m["id"])
                    if o is not None:
                        m["lat"], m["lon"] = o.get("lat"), o.get("lon")
                    campos = ("lote", "variedad", "etapa", "etiqueta", "flores", "verdes", "maduras", "responsable", "nota")
                    if o is None or any(o.get(c) != m.get(c) for c in campos):
                        m["sync"] = ""
                    nuevas.append(m)
                st.session_state.muestras = nuevas
                st.session_state.ed_ver += 1
                st.session_state.flash_res = "💾 Cambios guardados."
                st.rerun()

        csv_bytes = pd.DataFrame(todas).to_csv(index=False).encode("utf-8-sig")
        d1, d2 = st.columns(2)
        d1.download_button("⬇️ Descargar CSV", csv_bytes, "contablue_muestras.csv", "text/csv", width="stretch")
        confirmar = d2.checkbox("Confirmo borrar todo")
        if st.button("🗑️ Borrar todas las muestras", disabled=not confirmar, width="stretch"):
            st.session_state.muestras = []
            st.session_state.ed_ver += 1
            st.rerun()

# =====================================================================
# GUÍA CON TARJETAS VISUALES Y CACHÉ (NO SE TRABA AL CAMBIAR DESDE FOTO)
# =====================================================================
def tarjeta_guia(clave, titulo, texto, pie, foto_real=False):
    st.markdown(
        f'<div class="tarjeta-campo"><div class="tc-tit">{titulo}</div><div class="tc-txt">{texto}</div></div>',
        unsafe_allow_html=True,
    )
    res = obtener_imagen_guia_cache(clave)
    if res is not None:
        img, propia = res
        st.image(img, width="stretch")
        st.caption(pie + ("" if (propia or foto_real) else " · Ilustración de referencia"))


with tab_guia:
    st.markdown("### Guía rápida para campo")
    g1, g2 = st.columns(2)
    with g1:
        tarjeta_guia(
            "distancia",
            "1. Distancia (40–50 cm)",
            "Coloca el celular a un brazo de distancia, de frente a la rama y sin sombra encima.",
            "Distancia ideal de captura (40–50 cm).",
        )
        tarjeta_guia(
            "encuadre",
            "3. Encuadre limpio",
            "Una foto = una planta (o 1 m de hilera). Evita que salgan plantas de otros surcos.",
            "Encuadre centrado en el tercio medio.",
        )
    with g2:
        tarjeta_guia(
            "angulos",
            "2. Ángulo constante",
            "Picado, frontal o cenital: elige un ángulo al empezar y úsalo igual en todo el lote.",
            "Picado, frontal y cenital.",
            foto_real=True,
        )
        tarjeta_guia(
            "madurez",
            "4. Verde o madura",
            "🟢 Verde: inmadura · 🟣 Pintona: cuenta como verde · 🫐 Madura: azul oscuro parejo.",
            "Clasificación por color en campo.",
        )

    with st.expander("📱 Poner ContaBlue como icono en el celular"):
        st.markdown("**Android (Chrome):** menú ⋮ → **Instalar app**  \n"
                    "**iPhone (Safari):** Compartir ⬆️ → **Añadir a pantalla de inicio**")
    with st.expander("📍 Cuántas fotos hacer"):
        st.markdown(f"Al menos **{MUESTRAS_META} por lote**, repartidas por bordes, centro y zonas altas y bajas.")
    with st.expander("💾 Guardar en Excel o Google Sheets"):
        st.markdown("📊 **Excel:** en **Resumen** pulsa **Descargar Excel**.  \n"
                    "☁️ **Google Sheets:** si está conectado, cada muestra se envía sola.")
    st.caption("ContaBlue · los resultados son estimaciones, contrástalos con tu cosecha real.")