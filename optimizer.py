
import numpy as np
from scipy.optimize import minimize

def ejecutar_optimizacion(Wu_orig, Wr_orig, act_up, act_ra_manual, Iur_orig):
    """
    Recibe los datos de la interfaz y ejecuta el algoritmo de optimización.
    
    Parámetros:
    - Wu_orig: np.array (m,) -> Pesos de las unidades
    - Wr_orig: np.array (n,) -> Pesos de los RA
    - act_up: np.array (m,) -> Booleanos/Binarios de activación de unidades
    - act_ra_manual: np.array (n,) -> Booleanos/Binarios de activación de RA
    - Iur_orig: np.array (m, n) -> Matriz de conectividad (1s y 0s)
    """
    
    # 1. Filtrar y renormalizar
    # 2. Definición de la función objetivo y optimización
    # 3. Reconstrucción de la matriz completa
    # 4. Salida de resultados

    # ========================================
    # 1. Filtrar y renormalizar
    # ========================================
    # Renormalizar pesos de UP no incluidas
    Wu_filt = Wu_orig * act_up
    Wu_norm = Wu_filt / np.sum(Wu_filt)

    # Identificar RAs huérfanos y aplicar filtro
    # Un RA es "efectivamente activo" si tiene UP activas conectadas y no está desactivado manualmente
    tiene_ups_activas = np.sum(Iur_orig[act_up == 1], axis=0) > 0
    act_ra_final = act_ra_manual * tiene_ups_activas

    # Renormalizar Pesos de RA
    Wr_filt = Wr_orig * act_ra_final
    Wr_norm = Wr_filt / np.sum(Wr_filt)

    # Reducir el sistema para el optimizador
    idx_up = np.where(act_up == 1)[0]
    idx_ra = np.where(act_ra_final == 1)[0]

    Iur_red = Iur_orig[np.ix_(idx_up, idx_ra)]
    Wu_red = Wu_norm[idx_up]
    Wr_red = Wr_norm[idx_ra]

    #print(f"Sistema reducido: {len(idx_up)} UPs y {len(idx_ra)} RAs activos.")

    # ========================================
    # 2. Definición de la función objetivo
    #    y optimización
    # ========================================
    def objetivo(x, I_r, W_u_r, W_r_r):
        M_temp = np.zeros(I_r.shape)
        M_temp[I_r == 1] = x
        # Condición 1: Suma de columnas = 1
        err_col = np.sum((np.sum(M_temp, axis=0) - 1)**2)
        # Condición 2: Suma ponderada de filas = peso UP
        err_fila = np.sum((np.dot(M_temp, W_r_r) - W_u_r)**2)
        return err_col + err_fila

    x0 = np.ones(np.sum(Iur_red)) * 0.1
    res = minimize(objetivo, x0, args=(Iur_red, Wu_red, Wr_red), bounds=[(0, 1)]*len(x0))



    # ========================================
    # 3. Reconstrucción de la matriz completa
    # ========================================
    M_final = np.zeros((Iur_orig.shape))
    M_reducida = np.zeros(Iur_red.shape)
    M_reducida[Iur_red == 1] = res.x

    # Inyectamos la submatriz optimizada en la matriz completa
    for i_local, i_global in enumerate(idx_up):
        for j_local, j_global in enumerate(idx_ra):
            M_final[i_global, j_global] = M_reducida[i_local, j_local]


    # ========================================
    # 4. Salida de resultados
    # ========================================
    
    # Ejemplo de estructura de retorno (esto lo definiremos más adelante)
    # resultado = minimize(...)
    
    # # De momento, devolvemos un mensaje de éxito y los datos recibidos
    # return {
    #     "status": "success",
    #     "mensaje": "Datos recibidos correctamente en el motor",
    #     "forma_matriz": Iur_orig.shape
    # }

    return {
        "status": "success",
        "matriz_m": M_final,
        "pesos_u_renorm": Wu_norm,
        "pesos_r_renorm": Wr_norm,
        "unidades_desactivadas": np.where(act_up == 0)[0].tolist(),
        "ra_desactivados_manual": np.where(act_ra_manual == 0)[0].tolist(),
        "ra_huerfanos": np.where((act_ra_manual == 1) & (tiene_ups_activas == 0))[0].tolist(),
        "error_final": res.fun,
        "exito_opt": res.success
    }