import streamlit as st

# Función para convertir fracciones o decimales a float
# def parse_value(value):
#     try:
#         return float(eval(str(value)))
#     except:
#         return 0.0
def parse_value(x):
    if isinstance(x, (int, float)):
        return float(x)
    try:
        if '/' in str(x):
            num, den = x.split('/')
            return float(num) / float(den)
        return float(x)
    except Exception:
        return 0.0 # Valor por defecto en caso de error de escritura
    
# Función para calcular la altura dinámica y evitar scroll
def get_table_height(df, extra=0):
    # Estimación: 35px por fila + 38px de cabecera + margen de seguridad
    return (len(df) + 1) * 35 + extra



# --- Función para generar el CSS de sombreado ---
def apply_custom_shadowing(u_bool, r_bool):
    css_rules = ""
    
    # Sombrear filas (Unidades)
    for i, activo in enumerate(u_bool):
        if not activo:
            # Selector de CSS para la fila i (sumamos 2 por cabeceras y desfase de Streamlit)
            css_rules += f'div[data-testid="stTable"] tr:nth-child({i+2}) {{ background-color: #f0f2f6 !important; opacity: 0.6; }}\n'
    
    # Sombrear columnas (RA)
    for j, activo in enumerate(r_bool):
        if not activo:
            # Selector para la columna j
            css_rules += f'div[data-testid="stTable"] td:nth-child({j+2}) {{ background-color: #f0f2f6 !important; opacity: 0.6; }}\n'
            
    st.markdown(f"<style>{css_rules}</style>", unsafe_allow_html=True)