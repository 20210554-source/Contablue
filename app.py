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
# Caché ligera y compartida para evitar lentitud en celular y multiusuario
# =====================================================================
@st.cache_data(show_spinner=False, max_entries=16)
def obtener_imagen_guia_cache(clave: str):
    """Decodifica una sola vez las ilustraciones de la guía para evitar trabas al cambiar de pestaña."""
    if imagenes_guia is None:
        return None
    return imagenes_guia.imagen_guia(clave)


def comprimir_vista_previa(img: Image.Image, max_lado: int = 900) -> bytes:
    """Convierte la imagen dibujada a JPEG ligero para que el celular no se ponga lento."""
    copia = img.copy()
    copia.thumbnail((max_lado, max_lado), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    copia.convert("RGB").save(buf, format="JPEG", quality=85, optimize=True)
    return buf.getvalue()


@st.cache_data(show_spinner=False, max_entries=40)
def detectar_en_cache(huella: str, datos_img: bytes, api_key: str, model_id: str,
                      confianza: float, solape: float, usar_mos: bool):
    """Cachea la detección por huella de foto para no bloquear el servidor con varios dispositivos."""
    img = nucleo.preparar_imagen(io.BytesIO(datos_img), 1280 if usar_mos else 960)
    problemas = nucleo.calidad_foto(img)
    gps = nucleo.gps_exif(datos_img)

    def una(tile):
        return nucleo.detectar(tile, api_key, model_id, confianza, solape)

    pred = nucleo.detectar_mosaicos(img, una) if usar_mos else una(img)
    return img, pred, problemas, gps


# =====================================================================
# Estilo (paleta arándano + Modo Sol + diseño limpio y centrado en móvil)
# =====================================================================
st.session_state.setdefault("modo_sol", False)

if st.session_state.modo_sol:
    st.markdown(
        """
<style>
.block-container { padding-top: 0.8rem; padding-bottom: 3rem; max-width: 860px; }
footer { visibility: hidden; }
.stApp { background-color: #ffffff; color: #000000; }

/* ---------- Cabecera Modo Sol ---------- */
.hero { position: relative; overflow: hidden; color: #ffffff;
  background: #0f172a; border: 3px solid #000000;
  padding: 1.3rem; border-radius: 20px; margin-bottom: 0.8rem; }
.hero .titulo { font-size: 2.3rem; font-weight: 900; letter-spacing: -0.5px; line-height: 1.05; }
.hero .sub { opacity: 1; margin-top: 0.4rem; font-size: 1.08rem; font-weight: 600; }
.hero .chips { margin-top: 0.8rem; }
.hero .chip { display: inline-block; background: #1e293b; border: 1.5px solid #ffffff; border-radius: 999px;
  padding: 0.22rem 0.75rem; font-size: 0.9rem; font-weight: 700; margin: 0 0.3rem 0.3rem 0; }
.bola { display: none; }

/* ---------- Pestañas grandes ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 0.45rem; overflow-x: auto; padding-bottom: 0.3rem; }
.stTabs [data-baseweb="tab"] { background: #ffffff; border: 2.5px solid #0f172a; border-radius: 16px;
  padding: 0.7rem 1.15rem; height: auto; white-space: nowrap; color: #0f172a; font-weight: 800; font-size: 1.05rem; }
.stTabs [aria-selected="true"] { background: #0f172a; color: #ffffff !important; border-color: #0f172a; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- Secciones ---------- */
.paso { display: flex; align-items: center; gap: 0.6rem; margin: 1.2rem 0 0.4rem 0;
  font-size: 1.3rem; font-weight: 900; color: #000000; }
.paso .num { background: #0f172a; color: #fff; width: 2rem; height: 2rem; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center; font-size: 1.05rem; }
.subt { color: #1e293b; font-size: 1rem; font-weight: 600; margin-bottom: 0.5rem; }

/* ---------- Tarjetas y botones ---------- */
[data-testid="stMetric"] { background: #ffffff; border: 2.5px solid #0f172a; border-radius: 18px; padding: 0.9rem 1rem; }
[data-testid="stMetricLabel"] { color: #0f172a; font-weight: 800; font-size: 1rem; }
[data-testid="stMetricValue"] { color: #000000; font-weight: 900; font-size: 1.9rem; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; border: 2.5px solid #0f172a !important; }
.stButton > button, .stDownloadButton > button { border-radius: 16px; font-weight: 900; min-height: 3.8rem;
  font-size: 1.1rem !important; border: 2.5px solid #0f172a !important; }

/* ---------- Caja de carga limpia, ordenada y sin desbordes ---------- */
[data-testid="stFileUploader"] section {
  border: 3px dashed #0f172a !important; border-radius: 20px !important;
  padding: 1.4rem 1rem !important; background: #f8fafc !important;
  display: flex !important; flex-direction: column !important; align-items: center !important;
  text-align: center !important; box-sizing: border-box !important; width: 100% !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] {
  width: 100% !important; text-align: center !important; margin-bottom: 0.6rem !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div {
  display: flex !important; flex-direction: column !important; align-items: center !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div > span,
[data-testid="stFileUploaderDropzoneInstructions"] > div > small {
  font-size: 0 !important; color: transparent !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div > span::before {
  content: "Selecciona tu foto";
  font-size: 1.05rem !important; font-weight: 900 !important; color: #000000 !important;
  display: block; white-space: normal !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div > small::before {
  content: "JPG, PNG, WEBP o HEIC";
  font-size: 0.88rem !important; font-weight: 700 !important; color: #1e293b !important;
  display: block; margin-top: 0.2rem;
}
[data-testid="stFileUploader"] section button {
  font-size: 0 !important; color: transparent !important; min-height: 3.4rem !important;
  width: auto !important; max-width: 100% !important; padding: 0.5rem 1.4rem !important;
  border-radius: 14px !important; border: 2.5px solid #0f172a !important; margin: 0 auto !important;
}
[data-testid="stFileUploader"] section button::after {
  content: "Seleccionar archivo"; font-size: 1.05rem !important; font-weight: 900 !important; color: #000000 !important;
}

img { border-radius: 16px; border: 2px solid #0f172a; }

@media (max-width: 640px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.5rem !important; }
  [data-testid="stColumn"], [data-testid="column"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
  [data-testid="stMetric"] { padding: 0.65rem; }
  [data-testid="stMetricValue"] { font-size: 1.55rem; }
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
.vacio { text-align: center; padding: 1.6rem 1rem; color: #0f172a; font-weight: 700; background: #f8fafc;
  border: 2.5px dashed #0f172a; border-radius: 20px; }
.vacio .ico { font-size: 2.4rem; }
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
.block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 860px; }
footer { visibility: hidden; }

/* ---------- Cabecera ---------- */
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

/* ---------- Pestañas tipo píldora ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 0.45rem; overflow-x: auto; padding-bottom: 0.25rem; }
.stTabs [data-baseweb="tab"] { background: #ffffff; border: 1.5px solid #dfe3f5; border-radius: 999px;
  padding: 0.55rem 1.05rem; height: auto; white-space: nowrap; color: #3f4a9e; font-weight: 600; }
.stTabs [aria-selected="true"] { background: #4b5cc4; color: #ffffff !important; border-color: #4b5cc4; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- Secciones ---------- */
.paso { display: flex; align-items: center; gap: 0.6rem; margin: 1.3rem 0 0.4rem 0;
  font-size: 1.25rem; font-weight: 800; color: #1b1f4b; }
.paso .num { background: #4b5cc4; color: #fff; width: 1.9rem; height: 1.9rem; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center; font-size: 1rem; }
.subt { color: #5b6190; font-size: 0.95rem; margin-bottom: 0.4rem; }

/* ---------- Tarjetas y botones ---------- */
[data-testid="stMetric"] { background: #ffffff; border: 1px solid #dfe3f5; border-radius: 18px;
  padding: 0.85rem 1rem; box-shadow: 0 3px 12px rgba(27, 31, 75, 0.08); }
[data-testid="stMetricLabel"] { color: #5b6190; }
[data-testid="stMetricValue"] { color: #1b1f4b; font-weight: 800; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 18px; box-shadow: 0 2px 10px rgba(27, 31, 75, 0.05); }
.stButton > button, .stDownloadButton > button { border-radius: 14px; font-weight: 700; min-height: 3.4rem;
  font-size: 1.02rem !important; box-shadow: 0 3px 8px rgba(27, 31, 75, 0.12); }

/* ---------- Caja de carga limpia, ordenada y sin desbordes ---------- */
[data-testid="stFileUploader"] section {
  border: 2px dashed #4b5cc4 !important; border-radius: 20px !important;
  padding: 1.4rem 1rem !important; background: #f8f9ff !important;
  display: flex !important; flex-direction: column !important; align-items: center !important;
  text-align: center !important; box-sizing: border-box !important; width: 100% !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] {
  width: 100% !important; text-align: center !important; margin-bottom: 0.6rem !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div {
  display: flex !important; flex-direction: column !important; align-items: center !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div > span,
[data-testid="stFileUploaderDropzoneInstructions"] > div > small {
  font-size: 0 !important; color: transparent !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div > span::before {
  content: "Selecciona tu foto";
  font-size: 1.02rem !important; font-weight: 800 !important; color: #1b1f4b !important;
  display: block; white-space: normal !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div > small::before {
  content: "JPG, PNG, WEBP o HEIC";
  font-size: 0.85rem !important; color: #5b6190 !important;
  display: block; margin-top: 0.2rem;
}
[data-testid="stFileUploader"] section button {
  font-size: 0 !important; color: transparent !important; min-height: 3.2rem !important;
  width: auto !important; max-width: 100% !important; padding: 0.5rem 1.4rem !important;
  border-radius: 12px !important; margin: 0 auto !important;
}
[data-testid="stFileUploader"] section button::after {
  content: "Seleccionar archivo"; font-size: 1rem !important; font-weight: 700 !important; color: #1b1f4b !important;
}

img { border-radius: 16px; }

/* En celular las columnas de métricas se quedan lado a lado (no se apilan) */
@media (max-width: 640px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.5rem !important; }
  [data-testid="stColumn"], [data-testid="column"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
  [data-testid="stMetric"] { padding: 0.65rem; }
  [data-testid="stMetricValue"] { font-size: 1.45rem; }
  .hero .titulo { font-size: 1.9rem; } .hero .sub { max-width: 100%; }
}

/* ---------- Estado de madurez y resultado ---------- */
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
.vacio { text-align: center; padding: 1.6rem 1rem; color: #5b6190; background: #fff;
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
# Estado, valores por defecto y recuperación desde el enlace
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
    "clases_flor": "Flores, flor, flores, flower",
    "clases_verde": "fruto, baya_verde, verde, green, unripe",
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
for k in list(DEFECTOS) + ["mosaicos", "lote_txt"]:
    st.session_state[k] = st.session_state[k]

if "restaurado" not in st.session_state:
    st.session_state.restaurado = True
    cod = st.query_params.get("d")
    if cod:
        try:
            est = nucleo.decodificar_estado(cod)
            rec = [nucleo.sanear_muestra(m) for m in est.get("m", []) if isinstance(m, dict)][:500]
            st.session_state.muestras = rec
            for k, v in est.get("a", {}).items():
                if k in PERSISTENTES:
                    if isinstance(DEFECTOS[k], float) and isinstance(v, (int, float)):
                        st.session_state[k] = float(v)
                    elif isinstance(DEFECTOS[k], str) and isinstance(v, str):
                        st.session_state[k] = v
            if rec:
                st.session_state.flash = f"💾 Se recuperaron {len(rec)} muestras que tenías guardadas."
        except Exception:
            pass

VARIEDADES = ["Ventura", "Biloxi", "Emerald", "Snowchaser", "Sekoya Pop", "Legacy", "Duke", "Misty", "Otra"]
ETAPAS = ["Floración", "Cuajado", "Fruto verde", "Maduración", "Cosecha"]
UNIDADES = ["Planta", "Metro de hilera", "Rama"]
MUESTRAS_META = 20
NUEVO_LOTE = "➕ Nuevo lote…"


def csv_lista(texto):
    return [c.strip().lower() for c in texto.split(",") if c.strip()]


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
# Cabecera + Modo Sol (Campo) + Modo Avanzado
# =====================================================================
n_total = len(st.session_state.muestras)
chip_guardado = '<span class="chip">💾 Autoguardado</span>' if n_total else ""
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
    if st.button(lbl_sol, width="stretch", help="Aumenta el contraste y tamaño para leer bajo el sol."):
        st.session_state.modo_sol = not st.session_state.modo_sol
        st.rerun()
with c_av:
    lbl_av = "⚙️ Modo: Avanzado" if st.session_state.avanzado else "🌱 Modo: Simple (Campo)"
    if st.button(lbl_av, width="stretch", help="Cambia entre vista simple y vista avanzada con calibración."):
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
            st.success("🔒 Conexión configurada de forma segura en el servidor. "
                       "La API key y el Model ID no se muestran aquí.")
        else:
            st.warning("Falta conectar Roboflow. Quien administra la app debe guardar ROBOFLOW_API_KEY y "
                       "ROBOFLOW_MODEL_ID en Streamlit → Settings → Secrets.")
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
            st.success("🔒 Hoja conectada de forma segura. Los datos de conexión no se muestran aquí.")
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
        st.number_input("Unidades de muestreo por hectárea", min_value=1.0, step=500.0, key="unidades_ha",
                        help="Si cada foto es una planta: plantas por hectárea. Si es 1 m de hilera: metros de hilera por hectárea.")
        st.number_input("Factor de corrección por oclusión", min_value=0.5, max_value=3.0, step=0.05, key="factor_oclusion",
                        help="Frutos reales ÷ frutos detectados. Calcúlalo abajo con la calibración.")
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
        st.caption("Cuenta a mano una planta o tramo y compara con lo que detecta la app. "
                   "Añade entre 10 y 30 pares y calcula el factor.")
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

api_key = st.session_state.api_key
model_id = st.session_state.model_id
clases_flor = csv_lista(st.session_state.clases_flor)
clases_verde = csv_lista(st.session_state.clases_verde)
clases_madura = csv_lista(st.session_state.clases_madura)
params = (st.session_state.unidades_ha, st.session_state.factor_oclusion,
          st.session_state.tasa_cuajado, st.session_state.peso_baya)


# =====================================================================
# CAPTURAR (BOTONES SEPARADOS: TOMAR FOTO vs SUBIR IMAGEN + CARGA DIRECTA)
# =====================================================================
with tab_cap:
    if st.session_state.get("flash"):
        _f = st.session_state.pop("flash")
        (st.warning if "⚠️" in _f else st.success)(_f)

    if not st.session_state.muestras:
        st.markdown(
            '<div class="inicio"><b>Cómo empezar</b><br>'
            '1️⃣ Escribe el nombre del lote y elige la variedad.<br>2️⃣ Elige <b>📸 Tomar foto</b> o <b>🖼️ Subir imagen</b>.<br>'
            '3️⃣ Revisa el conteo y pulsa <b>Confirmar conteo y guardar muestra</b>.<br>'
            '4️⃣ Repite en 20 puntos del lote y mira el resultado en <b>📊 Resumen</b>.</div>',
            unsafe_allow_html=True,
        )

    lotes_exist = sorted({m["lote"] for m in st.session_state.muestras})
    with st.container(border=True):
        st.markdown("**📍 Datos de la muestra**")
        c1, c2 = st.columns(2)
        if lotes_exist:
            ultimo = st.session_state.get("ultimo_lote", lotes_exist[-1])
            opciones = lotes_exist + [NUEVO_LOTE]
            idx = opciones.index(ultimo) if ultimo in opciones else 0
            elegido = c1.selectbox("Lote", opciones, index=idx)
            lote = c1.text_input("Nombre del nuevo lote", placeholder="Lote norte") if elegido == NUEVO_LOTE else elegido
        else:
            c1.text_input("Nombre del lote", key="lote_txt", help="Escribe el nombre de la zona del campo. "
                          "Se recuerda para las siguientes fotos.")
            lote = st.session_state.lote_txt
        variedad = c2.selectbox("Variedad", VARIEDADES)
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
                  help="Analiza la foto en 4 partes. Detecta mejor las bayas muy pequeñas o lejanas, "
                       "pero tarda más y usa 4 consultas por foto.")
    if not (api_key and model_id):
        st.error("⚠️ Falta configurar ROBOFLOW_API_KEY y ROBOFLOW_MODEL_ID en Streamlit → Secrets.")

    paso(1, "Foto del arándano")
    st.markdown(f'<div class="subt">Misma distancia (40–50 cm) y encuadre en todas las fotos: cada foto es una '
                f'unidad de muestreo ({unidad.lower()}).</div>', unsafe_allow_html=True)

    # Dos botones separados y claros para elegir entre Cámara o Galería
    st.session_state.setdefault("modo_entrada", "camara")
    b_cam, b_gal = st.columns(2)
    with b_cam:
        tipo_cam = "primary" if st.session_state.modo_entrada == "camara" else "secondary"
        if st.button("📸 Tomar foto", type=tipo_cam, width="stretch"):
            st.session_state.modo_entrada = "camara"
            st.rerun()
    with b_gal:
        tipo_gal = "primary" if st.session_state.modo_entrada == "galeria" else "secondary"
        if st.button("🖼️ Subir imagen", type=tipo_gal, width="stretch"):
            st.session_state.modo_entrada = "galeria"
            st.rerun()

    if st.session_state.modo_entrada == "camara":
        st.caption("Pulsa **Seleccionar archivo** y elige **Cámara** para tomar la foto vertical con enfoque nítido.")
        archivo = st.file_uploader(
            "Tomar foto con cámara",
            key=f"cam_up_{st.session_state.ver}",
            type=["jpg", "jpeg", "png", "webp", "heic"],
            label_visibility="collapsed",
        )
    else:
        st.caption("Pulsa **Seleccionar archivo** para elegir una foto de tu galería.")
        archivo = st.file_uploader(
            "Subir imagen de galería",
            key=f"gal_up_{st.session_state.ver}",
            type=["jpg", "jpeg", "png", "webp", "heic"],
            label_visibility="collapsed",
        )

    flores = verdes = maduras = 0
    if archivo is not None:
        datos = archivo.getvalue()
        huella = hashlib.md5(datos).hexdigest()
        usar_mos = bool(st.session_state.mosaicos and avanzado)
        clave_analisis = (huella, usar_mos, st.session_state.confianza, st.session_state.solape)

        if st.session_state.get("firma_img") != clave_analisis:
            st.session_state.firma_img = clave_analisis
            st.session_state.pred = None
            st.session_state.error = None
            st.session_state.vista_jpeg = None

            if api_key and model_id:
                with st.spinner("Analizando foto y contando flores y bayas…"):
                    try:
                        img_c, pred_c, probs_c, gps_c = detectar_en_cache(
                            huella, datos, api_key, model_id,
                            st.session_state.confianza, st.session_state.solape, usar_mos
                        )
                        st.session_state.problemas_foto = probs_c
                        st.session_state.gps = gps_c
                        st.session_state.pred = pred_c
                        st.session_state.consultas += (4 if usar_mos else 1)

                        conteo_raw = nucleo.contar(pred_c)
                        nombres_dyn = {}
                        colores_dyn = {}
                        for k_orig in conteo_raw:
                            kl = k_orig.strip().lower()
                            if kl in clases_flor:
                                nombres_dyn[k_orig] = "Flor"
                                colores_dyn[k_orig] = "#e879a6"
                            elif kl in clases_madura:
                                nombres_dyn[k_orig] = "Madura"
                                colores_dyn[k_orig] = "#4b5cc4"
                            else:
                                nombres_dyn[k_orig] = "Verde"
                                colores_dyn[k_orig] = "#2f9e6e"

                        dibujo, _ = nucleo.dibujar(img_c, pred_c, colores_dyn, nombres_dyn, True)
                        st.session_state.vista_jpeg = comprimir_vista_previa(dibujo)
                        st.session_state.vista_sin_cajas = comprimir_vista_previa(img_c)
                    except Exception as e:
                        st.session_state.error = mensaje_error(e)
            else:
                try:
                    img_tmp = nucleo.preparar_imagen(io.BytesIO(datos), 960)
                    st.session_state.vista_jpeg = comprimir_vista_previa(img_tmp)
                except Exception:
                    st.session_state.error = ("No se pudo leer ese archivo. Prueba tomando otra foto o eligiendo una imagen válida.")

        paso(2, "Resultado")
        problemas = st.session_state.get("problemas_foto") or []
        if problemas:
            st.warning("📷 La foto " + " y ".join(problemas) + ". Con una foto así el conteo sale mal. "
                       "Conviene repetirla.")

        if st.session_state.get("error"):
            st.error(st.session_state.error)

        pred = st.session_state.get("pred")
        vista_jpeg = st.session_state.get("vista_jpeg")

        if api_key and model_id and (pred is not None or st.session_state.get("error")):
            if st.button("🔄 Volver a analizar esta foto", width="stretch"):
                st.session_state.firma_img = None
                st.session_state.pred = None
                st.session_state.error = None
                st.rerun()

        if vista_jpeg is not None:
            if pred is not None and avanzado:
                mostrar_cajas = st.toggle("Mostrar cajas", value=True)
                st.image(vista_jpeg if mostrar_cajas else st.session_state.get("vista_sin_cajas", vista_jpeg), width="stretch")
            else:
                st.image(vista_jpeg, width="stretch")

        if pred is not None:
            conteo = nucleo.contar(pred)
            sin_asignar = {}
            for k, v in conteo.items():
                kl = k.strip().lower()
                if kl in clases_flor:
                    flores += v
                elif kl in clases_verde:
                    verdes += v
                elif kl in clases_madura:
                    maduras += v
                else:
                    sin_asignar[k] = v

            if not conteo:
                st.warning("No se detectó nada. Prueba bajando la confianza mínima en ⚙️ Ajustes, "
                           "o activa «Alta precisión».")
            if sin_asignar:
                st.info(f"Clases detectadas que no se suman: {sin_asignar}. "
                        "Escribe esos nombres en ⚙️ Ajustes → Clases del modelo.")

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

            if st.session_state.get("gps"):
                st.caption("📍 Esta foto trae su ubicación y se guardará con la muestra.")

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
                aviso = f"✅ Muestra {n} guardada ({int(flores)} flores, {int(verdes)} verdes, {int(maduras)} maduras) en «{nueva['lote']}». Toma la siguiente foto."
                if hoja_configurada() and st.session_state.hoja_auto:
                    with st.spinner("Enviando a tu hoja…"):
                        texto_hoja, _ok = enviar_pendientes([nueva])
                    aviso += " " + texto_hoja
                st.session_state.flash = aviso
                st.session_state.ver += 1
                st.session_state.firma_img = None
                st.session_state.vista_jpeg = None
                st.session_state.pred = None
                st.rerun()

    if st.session_state.consultas:
        st.caption(f"🧾 Consultas a Roboflow en esta sesión: {st.session_state.consultas}")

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
                    'Ve a <b>📷 Capturar</b>, toma una foto y pulsa <b>Confirmar conteo y guardar muestra</b>.</div>',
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
            st.warning("Confianza baja: toma más muestras (idealmente 20 o más) y repártelas por todo el lote. "
                       "Si las muestras son muy distintas entre sí, la estimación también pierde fiabilidad.")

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
            st.caption("% de bayas maduras por día. Cuando la línea sube, la cosecha se acerca.")
        else:
            st.caption("Cuando tengas muestras de **dos o más días** verás aquí cómo avanza la madurez de cada lote.")

        con_gps = [m for m in muestras if m.get("lat") is not None and m.get("lon") is not None]
        if con_gps:
            st.markdown("**📍 Dónde se tomaron las fotos**")
            st.map(pd.DataFrame([{"lat": m["lat"], "lon": m["lon"]} for m in con_gps]))
            st.caption(f"{len(con_gps)} de {len(muestras)} muestras tienen ubicación. "
                       "Las fotos de la galería la traen si la cámara tenía el GPS activado.")

        st.markdown("**📤 Compartir**")
        try:
            st.download_button("📄 Descargar informe PDF",
                               nucleo.informe_pdf(muestras, params, area, "Todos los lotes" if sel.startswith("Todos") else sel),
                               "informe_contablue.pdf", "application/pdf", width="stretch")
        except Exception:
            st.caption("No se pudo preparar el informe PDF en este momento.")
        texto = (
            f"ContaBlue · {sel} · {datetime.now():%d/%m/%Y}\n"
            f"Muestras: {n}\n"
            f"Flores por unidad: {r['flores_por_unidad']:.1f}\n"
            f"Bayas por unidad: {r['bayas_por_unidad']:.1f}"
            + (f" (madurez {r['pct_madurez']:.0%})" if r["pct_madurez"] is not None else "") + "\n"
            f"Producción estimada: {r['kg_ha_total']:,.0f} kg/ha"
            + (f" ± {r['margen']:,.0f}" if r["margen"] is not None else "") + "\n"
            f"≈ {ton:,.2f} t en {area:g} ha · Confianza {r['calidad'].lower()}"
        )
        st.code(texto, language=None)
        st.caption("Toca el icono de copiar y pégalo en WhatsApp o correo.")

        if st.button("↩️ Borrar la última muestra guardada", width="stretch"):
            st.session_state.muestras = st.session_state.muestras[:-1]
            st.session_state.ed_ver += 1
            st.session_state.flash_res = "↩️ Se borró la última muestra (si ya estaba en tu hoja de Google, sigue allí)."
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
            st.caption("Edita los valores, o elimina filas con el icono de papelera, y pulsa guardar. "
                       "Las filas borradas aquí no se borran de tu hoja de Google.")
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

        st.markdown("**Guardar o restaurar tus datos**")
        guardado_ok = nucleo.codificar_estado({"m": todas, "a": {k: st.session_state[k] for k in PERSISTENTES}}) is not None
        if guardado_ok:
            st.caption("💾 Tus muestras se **autoguardan en el enlace** de esta página: si el navegador se recarga, "
                       "vuelven solas. Aun así, descarga el CSV como copia de seguridad.")
        else:
            st.warning("Tienes demasiadas muestras para el autoguardado del enlace. Descarga el CSV para no perderlas.")
        csv_bytes = pd.DataFrame(todas).to_csv(index=False).encode("utf-8-sig")
        d1, d2 = st.columns(2)
        d1.download_button("⬇️ Descargar CSV", csv_bytes, "contablue_muestras.csv", "text/csv", width="stretch")
        confirmar = d2.checkbox("Confirmo borrar todo")
        if st.button("🗑️ Borrar todas las muestras", disabled=not confirmar, width="stretch"):
            st.session_state.muestras = []
            st.session_state.ed_ver += 1
            st.rerun()

    if avanzado:
        with st.expander("⬆️ Cargar muestras guardadas (CSV)"):
            st.caption("Carga un CSV descargado antes de ContaBlue para continuar donde lo dejaste.")
            sub = st.file_uploader("Archivo CSV de ContaBlue", type=["csv"], key="csv_in")
            if sub is not None and st.button("Cargar muestras", width="stretch"):
                try:
                    dfi = pd.read_csv(sub)
                    if not {"lote", "flores"}.issubset(dfi.columns):
                        st.error("El archivo no tiene las columnas necesarias (lote, flores).")
                    else:
                        nuevas = [nucleo.sanear_muestra(f) for f in dfi.to_dict("records")]
                        st.session_state.muestras.extend(nuevas)
                        st.session_state.flash_res = f"⬆️ Se cargaron {len(nuevas)} muestras."
                        st.rerun()
                except Exception as e:
                    st.error(f"No se pudo leer el archivo: {e}")

# =====================================================================
# GUÍA (INSTRUCCIÓN DE ICONO AL INICIO + ACORDEONES VERTICALES)
# =====================================================================
def ilustrar(clave, pie, foto_real=False):
    res = obtener_imagen_guia_cache(clave)
    if res is None:
        return
    img, propia = res
    st.image(img, width="stretch")
    st.caption(pie + ("" if (propia or foto_real) else " · Ilustración de referencia"))


with tab_guia:
    st.markdown(
        '<div class="inicio"><b>📱 Pon ContaBlue como icono en tu celular</b><br>'
        '• <b>Android (Chrome):</b> toca el menú <b>⋮</b> → <b>Instalar app</b> (o <i>Añadir a pantalla de inicio</i>).<br>'
        '• <b>iPhone (Safari):</b> toca <b>Compartir ⬆️</b> → <b>Añadir a pantalla de inicio</b>.<br>'
        '<span style="font-size:0.88rem;opacity:0.85;">Si tarda en abrir la primera vez, la app estaba dormida: espera ~30 s y entrará rápido.</span></div>',
        unsafe_allow_html=True,
    )
    with st.expander("📸 Cómo tomar buenas fotos", expanded=True):
        st.markdown("1. Colócate a **40–50 cm** de la rama (un brazo).\n"
                    "2. Evita que tu sombra tape la planta y usa el mismo ángulo en todo el lote.\n"
                    "3. Una foto = una planta (o 1 m de hilera), siempre igual.")
        ilustrar("distancia", "Distancia ideal de captura (40–50 cm).")
        ilustrar("angulos", "Picado, frontal o cenital: elige un ángulo al empezar y úsalo igual en todo el lote.",
                 foto_real=True)
        ilustrar("encuadre", "Una foto = una planta o 1 m de hilera, sin mezclar el surco de al lado.")
    with st.expander("🟢 🫐 Verde o madura"):
        st.markdown("- **Verde:** baya verde o pintona (aún inmadura).\n"
                    "- **Madura:** azul oscuro parejo, lista para cosechar.\n"
                    "- Si tu modelo de Roboflow detecta solo «baya» sin distinguir color, la app cuenta el total.")
        ilustrar("madurez", "Clasificación por color en campo.")
    with st.expander("📍 Cuántas fotos hacer"):
        st.markdown(f"Al menos **{MUESTRAS_META} por lote** (con menos de 10 el resultado no es fiable), "
                    "repartidas por todo el lote: bordes, centro, zonas altas y bajas.")
    with st.expander("💾 Guardar en Excel o en Google Sheets"):
        st.markdown("📊 **Excel:** en **Resumen** pulsa **Descargar Excel** (3 hojas: Resumen, Muestras y Parámetros).  \n"
                    "☁️ **Google Sheets:** si está conectado, cada muestra se envía sola a una hoja compartida "
                    "aunque haya varios celulares en el campo.")
        st.caption("Si en el campo no hay internet, la muestra queda pendiente y la envías luego con un botón en Resumen.")
    with st.expander("🎯 Calibrar y cómo se calcula (avanzado)"):
        st.markdown(
            "**Calibrar:** cuenta a mano 10–30 plantas, compáralas con lo que detecta la app y usa "
            "**⚙️ Ajustes → Calibrar**.\n\n"
            "**Fórmula:** `kg/ha = (bayas + flores × cuajado) × oclusión × unidades por ha × peso por baya`. "
            "Se promedian las muestras y se da un margen de error del 95 %."
        )
    with st.expander("🔒 Privacidad"):
        st.markdown("Las **fotos no se guardan**. Tus conteos quedan en el enlace de la página y en tu CSV, Excel "
                    "u hoja. La API key va solo en los *Secrets* de Streamlit.")
    st.caption("ContaBlue · los resultados son estimaciones, contrástalos con tu cosecha real.")

# =====================================================================
# Autoguardado en el enlace
# =====================================================================
try:
    hay_cambios = any(st.session_state[k] != DEFECTOS[k] for k in PERSISTENTES)
    if st.session_state.muestras or hay_cambios:
        cod = nucleo.codificar_estado({"m": st.session_state.muestras,
                                       "a": {k: st.session_state[k] for k in PERSISTENTES}})
        if cod is not None and st.query_params.get("d") != cod:
            st.query_params["d"] = cod
    elif "d" in st.query_params:
        del st.query_params["d"]
except Exception:
    pass