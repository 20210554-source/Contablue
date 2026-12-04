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
except Exception:
    imagenes_guia, _ICONO = None, "🫐"

st.set_page_config(
    page_title="ContaBlue · Conteo de arándanos",
    page_icon=_ICONO,
    layout="centered",
    initial_sidebar_state="collapsed",
)


# =====================================================================
# Caché ligera para evitar lentitud y congelamientos en celular
# =====================================================================
@st.cache_data(show_spinner=False, max_entries=16)
def obtener_imagen_guia_cache(clave: str):
    if imagenes_guia is None:
        return None
    return imagenes_guia.imagen_guia(clave)


def comprimir_vista_previa(img: Image.Image, max_lado: int = 2048) -> bytes:
    """Convierte la imagen a JPEG de alta nitidez para el celular y revisión."""
    copia = img.copy()
    copia.thumbnail((max_lado, max_lado), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    copia.convert("RGB").save(buf, format="JPEG", quality=95, optimize=True)
    return buf.getvalue()


@st.cache_data(show_spinner=False, max_entries=30)
def detectar_en_cache(huella: str, datos_img: bytes, api_key: str, model_id: str,
                      confianza: float, solape: float, usar_mos: bool):
    img = nucleo.preparar_imagen(io.BytesIO(datos_img), 2048 if usar_mos else 2048)
    problemas = nucleo.calidad_foto(img)
    gps = nucleo.gps_exif(datos_img)

    def una(tile):
        return nucleo.detectar(tile, api_key, model_id, confianza, solape)

    pred = nucleo.detectar_mosaicos(img, una) if usar_mos else una(img)
    return img, pred, problemas, gps


# =====================================================================
# Estilo (paleta arándano + Modo Sol + visor vertical estilo celular)
# =====================================================================
st.session_state.setdefault("modo_sol", False)

if st.session_state.modo_sol:
    st.markdown(
        """
<style>
.block-container { padding-top: 0.8rem; padding-bottom: 3rem; max-width: 860px; }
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

.paso { display: flex; align-items: center; gap: 0.6rem; margin: 1.2rem 0 0.4rem 0;
  font-size: 1.3rem; font-weight: 900; color: #000000; }
.paso .num { background: #0f172a; color: #fff; width: 2rem; height: 2rem; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center; font-size: 1.05rem; }
.subt { color: #1e293b; font-size: 1rem; font-weight: 600; margin-bottom: 0.5rem; }