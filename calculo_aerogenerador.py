"""
Módulo de cálculo de potencia disponible (teórica) y potencia útil (real)
de un aerogenerador.

Curso: Energías Renovables
"""

import math
from dataclasses import dataclass

LIMITE_BETZ = 16.0 / 27.0  # ~0.59259 (59.26 %)


@dataclass
class ResultadoAerogenerador:
    """Almacena los resultados del análisis de potencia de un aerogenerador."""

    area_barrido_m2: float
    potencia_disponible_w: float
    potencia_betz_w: float
    potencia_aerodinamica_w: float
    potencia_util_w: float
    perdidas_totales_w: float
    eficiencia_global: float

    @property
    def potencia_disponible_kw(self) -> float:
        return self.potencia_disponible_w / 1000.0

    @property
    def potencia_betz_kw(self) -> float:
        return self.potencia_betz_w / 1000.0

    @property
    def potencia_util_kw(self) -> float:
        return self.potencia_util_w / 1000.0


def calcular_densidad_aire(altitud_m: float = 0.0, temperatura_c: float = 15.0) -> float:
    """
    Estima la densidad del aire (kg/m³) en función de la altitud (m s.n.m.)
    y la temperatura ambiente (°C) usando la atmósfera estándar ISA.
    """
    presion_pa = 101325.0 * (1.0 - 2.25577e-5 * altitud_m) ** 5.25588
    r_especifico = 287.058  # J/(kg·K) para aire seco
    temp_k = temperatura_c + 273.15
    return presion_pa / (r_especifico * temp_k)


def calcular_potencia_aerogenerador(
    diametro_m: float,
    velocidad_viento_ms: float,
    densidad_aire: float = 1.225,
    cp: float = 0.42,
    eta_mecanica: float = 0.94,
    eta_generador: float = 0.95,
) -> ResultadoAerogenerador:
    """
    Ejecuta el algoritmo de cálculo de potencia disponible (teórica)
    y potencia útil (real) de un aerogenerador de eje horizontal.

    Parámetros:
        diametro_m (float): Diámetro del rotor en metros (D > 0).
        velocidad_viento_ms (float): Velocidad del viento en m/s (v >= 0).
        densidad_aire (float): Densidad del aire en kg/m³ (rho > 0).
        cp (float): Coeficiente de potencia aerodinámico (0 < Cp <= 16/27).
        eta_mecanica (float): Eficiencia mecánica del tren de transmisión (0 < eta_m <= 1).
        eta_generador (float): Eficiencia eléctrica del generador (0 < eta_g <= 1).
    """
    # 1. Validación de parámetros físicos
    if diametro_m <= 0:
        raise ValueError("El diámetro del rotor debe ser mayor que cero.")
    if velocidad_viento_ms < 0:
        raise ValueError("La velocidad del viento no puede ser negativa.")
    if densidad_aire <= 0:
        raise ValueError("La densidad del aire debe ser mayor que cero.")
    if not (0 < cp <= LIMITE_BETZ):
        raise ValueError(
            f"El coeficiente de potencia Cp debe estar en (0, {LIMITE_BETZ:.4f}] (Límite de Betz)."
        )
    if not (0 < eta_mecanica <= 1.0) or not (0 < eta_generador <= 1.0):
        raise ValueError("Las eficiencias mecánica y eléctrica deben estar en (0, 1].")

    # 2. Área de barrido del rotor: A = pi * R^2
    radio_m = diametro_m / 2.0
    area_m2 = math.pi * (radio_m ** 2)

    # 3. Potencia disponible (teórica del viento): P_disp = 0.5 * rho * A * v^3
    p_disp_w = 0.5 * densidad_aire * area_m2 * (velocidad_viento_ms ** 3)

    # 4. Límite teórico de Betz: P_Betz = (16/27) * P_disp
    p_betz_w = LIMITE_BETZ * p_disp_w

    # 5. Potencia aerodinámica captada en el rotor: P_aero = Cp * P_disp
    p_aero_w = cp * p_disp_w

    # 6. Potencia útil (real eléctrica): P_util = P_disp * Cp * eta_m * eta_g
    eficiencia_global = cp * eta_mecanica * eta_generador
    p_util_w = p_disp_w * eficiencia_global

    # 7. Pérdidas totales (aerodinámicas + mecánicas + eléctricas)
    perdidas_w = p_disp_w - p_util_w

    return ResultadoAerogenerador(
        area_barrido_m2=area_m2,
        potencia_disponible_w=p_disp_w,
        potencia_betz_w=p_betz_w,
        potencia_aerodinamica_w=p_aero_w,
        potencia_util_w=p_util_w,
        perdidas_totales_w=perdidas_w,
        eficiencia_global=eficiencia_global,
    )


def generar_curva_potencia(
    diametro_m: float,
    densidad_aire: float = 1.225,
    cp: float = 0.42,
    eta_mecanica: float = 0.94,
    eta_generador: float = 0.95,
    v_min: float = 0.0,
    v_max: float = 15.0,
    paso: float = 1.0,
) -> list[dict]:
    """Genera una tabla con la curva de potencia en kW para un rango de velocidades."""
    curva = []
    v = v_min
    while v <= v_max + 1e-9:
        res = calcular_potencia_aerogenerador(
            diametro_m=diametro_m,
            velocidad_viento_ms=v,
            densidad_aire=densidad_aire,
            cp=cp,
            eta_mecanica=eta_mecanica,
            eta_generador=eta_generador,
        )
        curva.append(
            {
                "Velocidad (m/s)": round(v, 2),
                "Potencia Disponible (kW)": round(res.potencia_disponible_kw, 2),
                "Límite de Betz (kW)": round(res.potencia_betz_kw, 2),
                "Potencia Útil (kW)": round(res.potencia_util_kw, 2),
            }
        )
        v += paso
    return curva


if __name__ == "__main__":
    # Ejemplo de ejecución en consola
    resultado = calcular_potencia_aerogenerador(
        diametro_m=80.0,
        velocidad_viento_ms=10.0,
        densidad_aire=1.225,
        cp=0.42,
        eta_mecanica=0.94,
        eta_generador=0.95,
    )
    print(f"Área de barrido:       {resultado.area_barrido_m2:,.2f} m²")
    print(f"Potencia disponible:   {resultado.potencia_disponible_kw:,.2f} kW")
    print(f"Límite de Betz:        {resultado.potencia_betz_kw:,.2f} kW")
    print(f"Potencia útil (real):  {resultado.potencia_util_kw:,.2f} kW")
    print(f"Eficiencia global:     {resultado.eficiencia_global * 100:.2f} %")
