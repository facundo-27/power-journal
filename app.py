import streamlit as st
import pandas as pd
import plotly.express as px
import datetime
import os

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Powerlifting Prep", layout="wide", page_icon="🏋️‍♂️")

# --- LÓGICA DE FUERZA ---
def calcular_e1rm(peso, reps, rpe):
    if rpe is None or rpe < 6: return None
    reps_virtuales = reps + (10 - rpe)
    if reps_virtuales <= 1: return peso
    return peso / (1.0278 - (0.0278 * reps_virtuales))

# --- DEFINICIÓN DE LA RUTINA ---
# Asegurate de que estos nombres coincidan EXACTAMENTE con los de la RUTINA abajo
BASICOS = [
    "Sq Competición", "Sentadilla Competición", "Sq pausa 2s",
    "Banco comp", "Banco pausa 3s", "Bco touch", "Bco ct 2",
    "Dl comp"
]

RUTINA = {
    "Día 1 - Lunes": ["Sq Competición", "Bco ct 2", "Bulgara manc", "Camilla femoral", "Plancha con peso"],
    "Día 2 - Martes": ["Banco comp", "Press militar", "Fondos", "Inclinado smith", "Jm press", "Laterales polea"],
    "Día 3 - Jueves": ["Dl comp", "Sq pausa 2s", "Buenos dias", "Remo 90", "Hiperextensiones"],
    "Día 4 - Viernes": ["Banco pausa 3s", "Dominadas", "Seal row", "Remo unilateral polea", "Posteriores"],
    "Día 5 - Sábado": ["Sentadilla Competición", "Bco touch", "Inclinado barra", "Biceps polea-Frances", "Martillo-Soga Triceps"]
}

# --- MANEJO DE DATOS ---
CSV_FILE = "diario_final_v5.csv"

def cargar_datos():
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        df['Fecha'] = pd.to_datetime(df['Fecha']).dt.date
        return df
    return pd.DataFrame(columns=["Semana", "Día", "Ejercicio", "Tipo", "Peso", "Series", "Reps", "RPE", "e1RM", "Volumen", "Fecha"])

if 'df_historial' not in st.session_state:
    st.session_state.df_historial = cargar_datos()

# --- BARRA LATERAL ---
with st.sidebar:
    st.header("📝 Registro")
    
    # Selectores fuera del Form para que la app reaccione al cambio
    f_semana = st.number_input("Semana #", min_value=1, step=1)
    f_dia_n = st.selectbox("Día", list(RUTINA.keys()))
    f_ejer = st.selectbox("Ejercicio", RUTINA[f_dia_n])
    
    st.divider()
    
    # Lógica Reactiva: Chequeamos si el ejercicio actual es básico
    es_basico = f_ejer in BASICOS
    
    with st.form("registro_f", clear_on_submit=True):
        if es_basico:
            f_tipo = st.radio("Tipo de Serie:", ["⭐ Top Set", "📉 Back-off"])
        else:
            st.warning("⚠️ Modo Accesorio Activo")
            f_tipo = "Accesorio"
            
        c1, c2 = st.columns(2)
        with c1:
            f_peso = st.number_input("Peso (kg)", min_value=0.0, step=0.5)
            # Si es accesorio, por defecto ponemos 3 series
            f_series = st.number_input("Series", min_value=1, value=1 if f_tipo == "⭐ Top Set" else 3)
        with c2:
            f_reps = st.number_input("Reps", min_value=1)
            f_rpe = st.select_slider("@ RPE", options=[i/2 for i in range(12, 21)], value=8.0)
            
        f_fecha = st.date_input("Fecha", datetime.date.today())
        
        if st.form_submit_button("Guardar Entrenamiento"):
            e1rm = calcular_e1rm(f_peso, f_reps, f_rpe) if f_tipo == "⭐ Top Set" else None
            
            nueva_fila = pd.DataFrame([{
                "Semana": f_semana, "Día": f_dia_n, "Ejercicio": f_ejer,
                "Tipo": f_tipo, "Peso": f_peso, "Series": f_series, 
                "Reps": f_reps, "RPE": f_rpe, "e1RM": e1rm, 
                "Volumen": f_peso * f_reps * f_series, "Fecha": f_fecha
            }])
            
            st.session_state.df_historial = pd.concat([st.session_state.df_historial, nueva_fila], ignore_index=True)
            st.session_state.df_historial.to_csv(CSV_FILE, index=False)
            st.success(f"Registrado: {f_ejer}")
            st.rerun()

# --- INTERFAZ PRINCIPAL ---
st.title("🏆 Powerlifting Training Log")

df = st.session_state.df_historial

if not df.empty:
    semanas = sorted(df["Semana"].unique())
    sem_actual = st.select_slider("Semana a visualizar:", options=semanas, value=semanas[-1])
    df_sem = df[df["Semana"] == sem_actual].copy()

    # Gráfico de Fuerza
    st.subheader("📈 Progresión de Fuerza (Básicos)")
    df_graf = df[df["Tipo"] == "⭐ Top Set"].sort_values("Semana")
    if not df_graf.empty:
        fig = px.line(df_graf, x="Semana", y="e1RM", color="Ejercicio", markers=True, template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)

    # Cuadernillo
    st.subheader(f"📋 Resumen Semana {sem_actual}")
    for dia in RUTINA.keys():
        df_dia = df_sem[df_sem["Día"] == dia].copy()
        if not df_dia.empty:
            with st.expander(f"{dia}", expanded=True):
                # Prioridad: Top Set (0) > Back-off (1) > Accesorio (2)
                def asignar_prioridad(tipo):
                    if tipo == "⭐ Top Set": return 0
                    if tipo == "📉 Back-off": return 1
                    return 2
                
                df_dia["order"] = df_dia["Tipo"].apply(asignar_prioridad)
                df_dia = df_dia.sort_values(by=["order", "Ejercicio"])
                
                st.dataframe(
                    df_dia[["Ejercicio", "Tipo", "Peso", "Series", "Reps", "RPE", "e1RM"]]
                    .style.format({
                        "Peso": "{:.1f} kg",
                        "RPE": "@{:.1f}",
                        "e1RM": lambda x: f"⭐ {x:.1f} kg" if pd.notnull(x) else "-"
                    }), use_container_width=True
                )
else:
    st.info("Cargá tu primer ejercicio para empezar el seguimiento.")

if st.sidebar.button("⚠️ Borrar Todo"):
    if os.path.exists(CSV_FILE): os.remove(CSV_FILE)
    st.session_state.df_historial = cargar_datos()
    st.rerun()