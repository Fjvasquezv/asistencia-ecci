import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, time
import pytz
import pandas as pd

# Configuración
TIMEZONE = pytz.timezone('America/Bogota')
HORA_INICIO = time(18, 25)
HORA_FIN = time(18, 35)
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

@st.cache_resource
def conectar_sheets():
    """Conecta con Google Sheets usando Service Account"""
    credentials = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=SCOPES
    )
    client = gspread.authorize(credentials)
    sheet = client.open("Asistencias_2025").sheet1
    return sheet

def validar_horario():
    """Verifica si está en horario de registro"""
    ahora = datetime.now(TIMEZONE)
    return HORA_INICIO <= ahora.time() <= HORA_FIN

def ya_registro_hoy(sheet, curso, usuario):
    """Verifica si el estudiante ya registró hoy"""
    registros = sheet.get_all_records()
    if not registros:
        return False
    
    df = pd.DataFrame(registros)
    hoy = datetime.now(TIMEZONE).strftime("%Y-%m-%d")
    
    if df.empty:
        return False
    
    ya_existe = (
        (df['Usuario'] == usuario) & 
        (df['Curso'] == curso) &
        (df['Timestamp'].astype(str).str.startswith(hoy))
    )
    return ya_existe.any()

def registrar_asistencia(sheet, curso, usuario, email):
    """Registra la asistencia en Google Sheets"""
    timestamp = datetime.now(TIMEZONE).strftime("%Y-%m-%d %H:%M:%S")
    ip = st.context.headers.get("X-Forwarded-For", "N/A")
    
    sheet.append_row([timestamp, curso, usuario, email, ip])

# ============== UI ==============

st.set_page_config(
    page_title="Asistencia ECCI",
    page_icon="✅",
    layout="centered"
)

# Capturar parámetros de Moodle
curso = st.query_params.get("curso", "")
usuario = st.query_params.get("user", "")
email = st.query_params.get("email", "")

# Validar que venga desde Moodle
if not curso or not usuario:
    st.error("❌ Acceso inválido")
    st.info("Este formulario debe ser accedido desde Moodle.")
    st.stop()

# Header
st.title(f"📋 Registro de Asistencia")
st.markdown(f"**Curso:** {curso}")
st.markdown(f"**Estudiante:** {usuario}")
st.divider()

# Validar horario
if not validar_horario():
    st.warning("⏰ **Fuera del horario de registro**")
    st.info("El registro de asistencia está disponible entre las 18:25 y 18:35.")
    st.markdown("Si necesitas justificar tu asistencia, contacta al profesor.")
    st.stop()

# Conectar con Google Sheets
try:
    sheet = conectar_sheets()
except Exception as e:
    st.error("❌ Error de conexión con el sistema")
    st.error(f"Detalles: {e}")
    st.stop()

# Verificar si ya registró
if ya_registro_hoy(sheet, curso, usuario):
    st.success("✅ **Ya registraste tu asistencia hoy**")
    st.info("Tu asistencia ha sido confirmada exitosamente.")
    st.stop()

# Botón de registro
st.info("✨ Estás a tiempo para registrar tu asistencia")

if st.button("✅ Confirmar Asistencia", type="primary", use_container_width=True):
    try:
        registrar_asistencia(sheet, curso, usuario, email)
        st.success("🎉 **¡Asistencia registrada correctamente!**")
        st.balloons()
        st.info("Puedes cerrar esta ventana.")
    except Exception as e:
        st.error("❌ Error al registrar asistencia")
        st.error(f"Detalles: {e}")
        st.info("Por favor, reporta este error al profesor.")

# Footer
st.divider()
st.caption("Sistema de Asistencias ECCI - Universidad ECCI")