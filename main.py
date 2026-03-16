import streamlit as st
import pandas as pd
import numpy as np
from utils import apply_custom_shadowing, get_table_height, parse_value


pd.set_option('future.no_silent_downcasting', True)

st.set_page_config(page_title="Calculadora de coeficientes", layout="wide")

st.title("Configuración de unidades y RA")

# ========================================
# 1. Definición de tamaños y nombres
# ========================================
col_size1, col_size2 = st.columns(2)
u_size = col_size1.number_input("Número de Unidades", min_value=1, value=3)
r_size = col_size2.number_input("Número de RA", min_value=1, value=2)

nombres_u = [f"UP{i+1}" for i in range(u_size)]
nombres_r = [f"RA{j+1}" for j in range(r_size)]

st.divider()

# ========================================
# 2. Vectores de pesos de cada Unidad y RA
# ========================================
st.subheader("Paso 1: Definir los pesos de cada Unidad y RA")
st.info("Puedes escribir fracciones (ej. 1/3) o decimales. La suma debe ser 1.")

col_u, col_r = st.columns(2)

with col_u:
    st.write("**Pesos de cada Unidad en la evaluación (Filas)**")
    # Creamos un dataframe editable para U
    df_u_init = pd.DataFrame({
        "Incluido": [True] * u_size,
        "Peso": ["1/" + str(u_size)] * u_size
        },
        index=nombres_u
    )

    df_u = st.data_editor(
        df_u_init,
        key="editor_u",
        num_rows="fixed",
        width='stretch',
        height=get_table_height(df_u_init, 5)  # Altura dinámica para evitar scroll
    )
    # Calculamos la suma procesando cada celda
    pesos_u = [parse_value(x) for x in df_u["Peso"]]
    suma_u = sum(pesos_u)
    
    # Validación visual
    color_u = "green" if abs(suma_u - 1.0) < 1e-9 else "red"
    st.markdown(f"Suma: :{color_u}[{suma_u:.4f}]")

    # Extraemos el array de booleanos
    unidades_activas = df_u["Incluido"].values

with col_r:
    st.write("**Pesos de cada RA en la evaluación (Columnas)**")
    # Creamos un dataframe editable para R
    df_r_init = pd.DataFrame({
        "Incluido": [True] * r_size,
        "Peso": ["1/" + str(r_size)] * r_size
        },
        index=nombres_r
    )

    df_r = st.data_editor(
        df_r_init,
        key="editor_r",
        num_rows="fixed",
        width="stretch",
        height=get_table_height(df_r_init, 5)  # Altura dinámica para evitar scroll
    )
    # Calculamos la suma procesando cada celda
    pesos_r = [parse_value(x) for x in df_r["Peso"]]
    suma_r = sum(pesos_r)
    
    # Validación visual
    color_r = "green" if abs(suma_r - 1.0) < 1e-9 else "red"
    st.markdown(f"Suma: :{color_r}[{suma_r:.4f}]")

    # Extraemos el array de booleanos
    ra_activos = df_r["Incluido"].values

st.divider()


# ========================================
# 3. Matriz de Relaciones (Checkboxes)
# ========================================

#3.1 Inicialización de la matriz y control de dimensiones
if 'matrix_data' not in st.session_state:
    # Primera ejecución: creamos matriz vacía
    st.session_state.matrix_data = pd.DataFrame(False, index=nombres_u, columns=nombres_r)
else:
    st.session_state.matrix_data = (
        st.session_state.matrix_data
        .reindex(index=nombres_u, columns=nombres_r)
        .fillna(False)
        .infer_objects(copy=False)
        .astype(bool)
    )

#3.2 Porción de la interfaz que se redibuja
@st.fragment
def render_matrix_editor(unidades_bool, ra_bool):
    def sync_matrix():
         # El editor devuelve un diccionario con 3 claves: 'edited_rows', 'added_rows', 'deleted_rows'
        edits = st.session_state["relaciones_editor"]["edited_rows"]
        # Aplicamos solo los cambios realizados por el usuario
        for row_idx, columns in edits.items():
            for col_name, new_val in columns.items():
                row_name = st.session_state.matrix_data.index[int(row_idx)]
                st.session_state.matrix_data.at[row_name, col_name] = new_val

    # Nota: El sombreado en tiempo real en st.data_editor es limitado.
    # Para que el usuario vea el sombreado claro, mostramos un aviso si hay desactivados.
    if not all(unidades_bool) or not all(ra_bool):
        st.caption("⚠️ Las filas o columnas NO Inlcuídas se ignorarán en el cálculo y se renormalizarán los pesos, como si no existieran.")
    
    st.data_editor(
        st.session_state.matrix_data,
        key="relaciones_editor", 
        on_change=sync_matrix,
        width="stretch",
        height=get_table_height(nombres_u, 12)
    )

#3.3 Dibujar matriz
st.subheader("Paso 2: Relación entre Unidades y RA")
st.write("Selecciona que unidades contribuyen a cada RA:")
#apply_custom_shadowing(unidades_activas, ra_activos)
render_matrix_editor(unidades_activas, ra_activos)
matriz_relaciones =st.session_state.matrix_data



# 4. Botón de Procesar
if st.button("Preparar Optimización"):
    if abs(suma_u - 1.0) > 1e-9 or abs(suma_u - 1.0) > 1e-9:
        st.error("Error: Las sumas de los vectores deben ser exactamente 1 antes de proceder.")
    else:
        st.success("¡Datos listos! La matriz de coeficientes se ha generado.")
        # Aquí es donde integrarías tu código de scipy.optimize
        st.write("Matriz de booleanos capturada:")
        st.write(matriz_relaciones)