import streamlit as st
import pandas as pd
import numpy as np
from utils import apply_custom_shadowing, get_table_height, parse_value
from optimizer import ejecutar_optimizacion


pd.set_option('future.no_silent_downcasting', True)

st.set_page_config(page_title="Calculadora de coeficientes", layout="wide")

st.title("Cálculo de coeficientes para obtener RA a partir de UP")
st.write("Esta aplicación ajusta los coeficientes necesarios para calcular el valor de cada RA (Resultado de Aprendizaje) a partir de las UP (unidades de programación).")
st.write("Se introducen los pesos totales de cada unidad sobre la evaluación final y, de igual manera, los pesos totales de cada RA sobre la evaluación final. Por último se indica que UP influye sobre cada RA y el programa calcula los coeficientes necesarios por los cuales se debe multiplicar cada UP para obtener cada RA respetando las restrucciones de la importancia que tiene cada UP sobre el caĺculo total y la proporción que debe mantener los RA sobre el global.")

st.divider()

# ========================================
# 1. Definición de tamaños y nombres
# ========================================
st.subheader("Paso 1: Definición de UP y RA")
col_UP, col_RA = st.columns(2)

with col_UP:
    #st.write("**Número de Unidades de Programación (UP)**")
    u_size = st.number_input("Número de Unidades de programación (UP)", min_value=1, value=3)
    nombres_u = [f"UP{i+1}" for i in range(u_size)]
    
    st.write("**Pesos de cada Unidad en la evaluación (Filas)**")
    # Creamos un dataframe editable para U
    df_u_init = pd.DataFrame({
        "Incluido": [True] * u_size,
        "Peso": ["1/" + str(u_size)] * u_size
        },
        index=nombres_u
    )
    columnas_UP = {
        "Incluido": st.column_config.CheckboxColumn(
            "Incluido",
            width='content',
            help="Marca si esta UP se incluye en el cálculo. Si no se incluye, se renormalizarán los pesos de las demás UP como si esta no existiera."
        ),
        "Peso": st.column_config.TextColumn(
            "Peso",
            width='stretch',
            help="Introduce el peso (puedes usar fracciones como 1/3 o decimales como 0.333). La suma de pesos debe ser 1."
        )
    }
    df_u = st.data_editor(
        df_u_init,
        key="editor_u",
        column_config=columnas_UP,
        num_rows="fixed",
        width='content',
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


with col_RA:
    #st.write("**Número de Resultados de Aprendizaje (RA)**")
    r_size = st.number_input("Número de Resultados de aprendizaje (RA)", min_value=1, value=3)
    nombres_r = [f"RA{j+1}" for j in range(r_size)]

    st.write("**Pesos de cada RA en la evaluación (Columnas)**")
    # Creamos un dataframe editable para R
    df_r_init = pd.DataFrame({
        "Incluido": [True] * r_size,
        "Peso": ["1/" + str(r_size)] * r_size
        },
        index=nombres_r
    )
    columnas_RA = {
        "Incluido": st.column_config.CheckboxColumn(
            "Incluido",
            width="content",
            help="Marca si esta UP se incluye en el cálculo. Si no se incluye, se renormalizarán los pesos de las demás UP como si esta no existiera."
        ),
        "Peso": st.column_config.TextColumn(
            "Peso",
            width="stretch",
            help="Introduce el peso (puedes usar fracciones como 1/3 o decimales como 0.333). La suma de pesos debe ser 1."
        )
    }
    df_r = st.data_editor(
        df_r_init,
        key="editor_r",
        column_config=columnas_RA,
        num_rows="fixed",
        width="content",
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
# 2. Matriz de Relaciones (Checkboxes)
# ========================================

# 2.1. Inicialización de la matriz y control de dimensiones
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

# 2.2. Porción de la interfaz que se redibuja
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

# 2.3. Dibujar matriz
st.subheader("Paso 2: Relación entre Unidades y RA")
st.write("Selecciona que unidades contribuyen a cada RA:")
#apply_custom_shadowing(unidades_activas, ra_activos)
render_matrix_editor(unidades_activas, ra_activos)
matriz_relaciones =st.session_state.matrix_data

st.divider()

# ========================================
# 3. Botón de procesamiento
# ========================================

if st.button("Calcular coeficientes"):
    
    # 3.1. Preparar Wu_orig y act_up (desde el editor de Unidades)
    wu_values = np.array([parse_value(x) for x in df_u["Peso"]])
    wu_act = df_u["Incluido"].values.astype(int)
    
    # 3.2. Preparar Wr_orig y act_ra (desde el editor de RA)
    wr_values = np.array([parse_value(x) for x in df_r["Peso"]])
    wr_act = df_r["Incluido"].values.astype(int)
    
    # 3.3. Preparar Iur_orig (desde la matriz de relaciones)
    # Convertimos los booleanos de la matriz a 1s y 0s
    iur_values = matriz_relaciones.values.astype(int)
    
    # 3.4. Llamada al motor de optimización
    with st.spinner("Ajustando el sistema..."):
        res = ejecutar_optimizacion(wu_values, wr_values, wu_act, wr_act, iur_values)
    
    if res["status"] == "success":
        st.subheader("Resultados:") 
        st.success(f"Ajuste completado (Error residual: {res['error_final']:.6f})")

        ups = [nombres_u[i] for i in res["unidades_desactivadas"]]
        st.caption(f"**Pesos UP finales:** (Desactivadas: {', '.join(ups) if ups else 'ninguna'})")
        df_wu_res = pd.DataFrame({"Peso final": res["pesos_u_renorm"]}, index=nombres_u)
        st.dataframe(
            df_wu_res.T.style.format("{:.3f}").map(lambda x: 'color: #999;' if x == 0 else ''),
            height=80,
            hide_index=True,
            width="content",
        )

        man = [nombres_r[i] for i in res["ra_desactivados_manual"]]
        hue = [nombres_r[i] for i in res["ra_huerfanos"]]
        st.caption(f"**Pesos RA finales:** (Desactivados manual: {', '.join(man) if man else 'ninguno'}. Huérfanos: {', '.join(hue) if hue else 'ninguno'})")
        df_wr_res = pd.DataFrame({"Peso final": res["pesos_r_renorm"]}, index=nombres_r)
        st.dataframe(
            df_wr_res.T.style.format("{:.3f}").map(lambda x: 'color: #999;' if x == 0 else ''),
            height=80,
            hide_index=True,
            width="content",
        )


        # # --- FILA 2: DIAGNÓSTICO COMPACTO ---
        # # Usamos un expander para no saturar la vista si no hay errores
        # with st.expander("Analisis de exclusiones:", expanded=False):
        #     d1, d2, d3 = st.columns([1,1,2])
        #     with d1:
        #         ups = [nombres_u[i] for i in res["unidades_desactivadas"]]
        #         st.caption(f"**UPs desactivadas:** {', '.join(ups) if ups else 'Ninguna'}")
        #     with d2:
        #         man = [nombres_r[i] for i in res["ra_desactivados_manual"]]
        #         st.caption(f"**RA Desact. Manual:** {', '.join(man) if man else 'Ninguno'}")
        #     with d3:
        #         hue = [nombres_r[i] for i in res["ra_huerfanos"]]
        #         st.caption(f"**RA Huérfanos:** {', '.join(hue) if hue else 'Ninguno'}")

        # --- FILA 3: MATRIZ FINAL (Ancho completo) ---
        st.write("Matriz de coeficientes:")
        df_final = pd.DataFrame(res["matriz_m"], index=nombres_u, columns=nombres_r)
            
        st.dataframe(
            df_final.style.format("{:.4f}").map(lambda x: 'background-color: #f0f2f6;' if x == 0 else ''),
            width="content",
            height=get_table_height(nombres_u, 12)
        )

        # Opción para descargar
        csv = df_final.to_csv().encode('utf-8')
        st.download_button("Descargar Matriz CSV", csv, "matriz_optimizada.csv", "text/csv")

        
        # # --- DIAGNÓSTICO DE DESACTIVACIONES ---
        # col_diag1, col_diag2 = st.columns(2)
        # with col_diag1:
        #     if res["unidades_desactivadas"]:
        #         # Mapeamos índices a nombres reales
        #         nombres_up_desc = [nombres_u[i] for i in res["unidades_desactivadas"]]
        #         st.info(f"**UPs Descartadas ({len(nombres_up_desc)}):**\n" + ", ".join(nombres_up_desc))
        #     else:
        #         st.success("✅ Todas las UPs están activas")

        # with col_diag2:
        #     # 1. RAs Desactivados Manualmente
        #     if res["ra_desactivados_manual"]:
        #         nombres_ra_man = [nombres_r[i] for i in res["ra_desactivados_manual"]]
        #         st.info(f"**RAs Desact. Manual ({len(nombres_ra_man)}):**\n" + ", ".join(nombres_ra_man))

        #     # 2. RAs Huérfanos (Activados pero sin conexiones válidas)
        #     if res["ra_huerfanos"]:
        #         nombres_huerfanos = [nombres_r[i] for i in res["ra_huerfanos"]]
        #         st.warning(f"**RAs Huérfanos ({len(nombres_huerfanos)}):**\n" + ", ".join(nombres_huerfanos))
    
        #     if not res["ra_desactivados_manual"] and not res["ra_huerfanos"]:
        #         st.success("✅ Todos los RAs están operativos") 


        # # --- DIBUJAR MATRIZ DE RESULTADOS ---
        # st.subheader("Paso 3: Matriz de Coeficientes Finales")
        # col_w1, col_w2 = st.columns(2)
    
        # # Pesos renormalizados
        # with col_w1:
        #     st.write("**Pesos Finales Unidades ($W_u$):**")
        #     df_wu_res = pd.DataFrame({
        #         "Peso Renorm.": res["pesos_u_renorm"]
        #     }, index=nombres_u)
            
        #     # Mostramos con formato de porcentaje o decimal
        #     st.dataframe(
        #         df_wu_res.style.format("{:.4f}").map(
        #             lambda x: 'color: #999; font-style: italic;' if x == 0 else ''
        #         ), 
        #         width='stretch'
        #     )

        # with col_w2:
        #     st.write("**Pesos Finales RA ($W_r$):**")
        #     df_wr_res = pd.DataFrame({
        #         "Peso Renorm.": res["pesos_r_renorm"]
        #     }, index=nombres_r)
            
        #     st.dataframe(
        #         df_wr_res.style.format("{:.4f}").map(
        #             lambda x: 'color: #999; font-style: italic;' if x == 0 else ''
        #         ), 
        #         width='stretch'
        #     )
        
        # # Matriz de coeficientes
        # df_final = pd.DataFrame(
        #     res["matriz_m"], 
        #     index=nombres_u, 
        #     columns=nombres_r
        # )
        
        # # Aplicamos sombreado para que se vea qué celdas son 0 por desactivación
        # def resaltar_ceros(val):
        #     color = '#f0f2f6' if val == 0 else ''
        #     return f'background-color: {color}'

        # st.dataframe(
        #     df_final.style.format("{:.4f}").map(resaltar_ceros),
        #      width='stretch'
        # )
        
        






    # with st.spinner("Calculando solución óptima..."):
    #     res = ejecutar_optimizacion(wu_values, wr_values, wu_act, wr_act, iur_values)
    
    # if res["status"] == "success":
    #     st.success(f"{res['mensaje']} - Matriz procesada: {res['forma_matriz']}")
    # else:
    #     st.error("Error en el cálculo.")

    # # 4. LLAMADA AL MOTOR (optimizer.py)
    # with st.spinner("Calculando solución óptima..."):
    #     try:
    #         res = ejecutar_optimizacion(wu_values, wr_values, wu_act, wr_act, iur_values)
            
    #         if res["status"] == "success":
    #             st.success("Cálculo finalizado con éxito.")
    #             st.json(res) # Para ver qué devolvió el motor de momento
    #     except Exception as e:
    #         st.error(f"Error durante el cálculo: {e}")
    