import streamlit as st
from motor_inferencia import MotorInferencia

st.set_page_config(
    page_title="Sistema Experto - Diagnóstico Automotriz",
    page_icon="🚗",
    layout="wide"
)

# Inicializar motor en caché para no recargar el JSON en cada interacción
@st.cache_resource
def cargar_motor():
    return MotorInferencia("conocimiento.json")

motor = cargar_motor()

# --- ENCABEZADO ---
st.title("🚗 Sistema Experto de Diagnóstico de Averías")
st.markdown(
    "Selecciona los síntomas que presenta el vehículo. El motor de inferencia aplicará "
    "**encadenamiento hacia adelante** sobre la base de conocimientos para deducir posibles averías "
    "y justificar su razonamiento."
)
st.divider()

# Agrupación visual de síntomas por subsistema para mejorar la experiencia de usuario
GRUPOS_SINTOMAS = {
    "⚡ Sistema Eléctrico y Arranque": [
        "coche_no_arranca",
        "sonido_clic_arrancar",
        "motor_gira_lento",
        "luces_debiles",
        "testigo_bateria_encendido"
    ],
    "🛑 Frenos y Suspensión": [
        "chirrido_agudo_frenar",
        "roce_grave_frenar",
        "pedal_freno_esponjoso",
        "vibracion_volante_frenar",
        "coche_balancea_baches",
        "desgaste_irregular_neumaticos"
    ],
    "🌡️ Motor y Refrigeración": [
        "temperatura_motor_alta",
        "humo_blanco_capo",
        "fuga_liquido_coloreado",
        "ralenti_inestable",
        "perdida_potencia_acelerar"
    ]
}

# --- INTERFAZ DE ENTRADA (HECHOS INICIALES) ---
st.subheader("1. Selección de síntomas observados (Base de Hechos Inicial)")

sintomas_usuario = []
columnas = st.columns(3)

for idx, (nombre_grupo, lista_claves) in enumerate(GRUPOS_SINTOMAS.items()):
    with columnas[idx]:
        st.markdown(f"**{nombre_grupo}**")
        for clave in lista_claves:
            etiqueta = motor.hechos_iniciales_dict.get(clave, clave)
            if st.checkbox(etiqueta, key=clave):
                sintomas_usuario.append(clave)

st.markdown("")
col_btn1, col_btn2 = st.columns([1, 4])
with col_btn1:
    ejecutar = st.button("🔍 Ejecutar Diagnóstico", type="primary", use_container_width=True)

# --- RESULTADOS E INFERENCIA ---
if ejecutar:
    st.divider()
    if not sintomas_usuario:
        st.warning("⚠️ Por favor, selecciona al menos un síntoma antes de iniciar el diagnóstico.")
    else:
        diagnosticos, traza, memoria_trabajo = motor.inferir(sintomas_usuario)

        st.subheader("2. Resultados del Diagnóstico")

        if diagnosticos:
            for diag in diagnosticos:
                # Destacar en rojo si es peligroso o crítico, en verde/azul si es estándar
                es_critico = "critico" in diag["conclusion"] or "fuga_refrigerante" in diag["conclusion"]
                contenedor = st.error if es_critico else st.success

                contenedor(
                    f"### 🛠️ {diag['descripcion']}\n"
                    f"**Subsistema:** {diag['subsistema']} | **Regla final:** `{diag['id']}`\n\n"
                    f"**Recomendación técnica:** {diag['recomendacion']}"
                )
        else:
            st.info(
                "ℹ️ **No se ha alcanzado un diagnóstico definitivo** con la combinación actual de síntomas.\n\n"
                "Es posible que falte observar algún síntoma adicional para confirmar la avería."
            )

        # --- MÓDULO DE EXPLICACIÓN (Punto 4.a.iv de la práctica) ---
        st.subheader("3. Módulo de Explicación (Trazabilidad del Razonamiento)")

        if not traza:
            st.write("No se activó ninguna regla con los hechos proporcionados.")
        else:
            with st.expander("📋 Ver cadena de inferencia y reglas activadas paso a paso", expanded=True):
                for paso in traza:
                    tipo_paso = "🎯 DIAGNÓSTICO FINAL" if paso["es_final"] else "🔗 HECHO INTERMEDIO DEDUCIDO"
                    st.markdown(
                        f"**Iteración {paso['iteracion']} — Regla `{paso['regla_id']}`** ({tipo_paso})"
                    )
                    st.markdown(f"> *{paso['descripcion']}*")

                    # Mostrar condiciones que dispararon la regla
                    conds_texto = "\n".join(
                        [f"  - ✅ `{c['id']}`: {c['texto']}" for c in paso["condiciones_cumplidas"]]
                    )
                    st.markdown(f"**Hechos cumplidos (SI):**\n{conds_texto}")

                    # Mostrar condiciones negadas si las hubiera
                    if paso["condiciones_descartadas"]:
                        neg_texto = "\n".join(
                            [f"  - 🚫 NO `{c['id']}`: {c['texto']}" for c in paso["condiciones_descartadas"]]
                        )
                        st.markdown(f"**Condiciones descartadas (Y NO):**\n{neg_texto}")

                    st.markdown(
                        f"**Conclusión añadida a la memoria (ENTONCES):** "
                        f"`{paso['hecho_deducido_id']}` → *{paso['hecho_deducido_texto']}*"
                    )
                    st.markdown("---")

            with st.expander("🧠 Ver estado final de la Memoria de Trabajo y Base de Conocimientos"):
                col_m1, col_m2 = st.columns(2)
                with col_m1:
                    st.markdown("**Hechos activos tras la inferencia:**")
                    st.json(sorted(list(memoria_trabajo)))
                with col_m2:
                    st.markdown("**Estadísticas de ejecución:**")
                    st.metric("Síntomas iniciales", len(sintomas_usuario))
                    st.metric("Reglas disparadas", len(traza))
                    st.metric("Diagnósticos concluidos", len(diagnosticos))