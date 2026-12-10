
"""
Configuración general del proyecto de planificación multiobjetivo
de rutas de drones en entornos urbanos.

Este archivo centraliza los parámetros de la simulación para
garantizar que los tres algoritmos trabajen bajo las mismas
condiciones experimentales.
"""

# ============================================================
# 1. CONFIGURACIÓN DEL MAPA
# ============================================================

# Dimensiones de la ciudad simulada, expresadas en kilómetros.
ANCHO_MAPA = 10.0
ALTO_MAPA = 10.0

# Coordenadas de la base central desde la que sale el dron
# y a la que debe regresar después de completar las entregas.
HUB = (5.0, 5.0)

# Número de destinos de las cuatro instancias obligatorias
# especificadas en el enunciado de la actividad.
TAMANOS_INSTANCIAS = [10, 15, 20, 25]

# Número de estaciones de recarga disponibles en cada mapa.
NUM_ESTACIONES = 4

# Número de polígonos que representan zonas de vuelo prohibido.
NUM_ZONAS_NO_FLY = 3

# Distancia mínima, en kilómetros, entre los puntos generados
# y las zonas prohibidas.
MARGEN_SEGURIDAD = 0.1


# ============================================================
# 2. CONFIGURACIÓN DE LA BATERÍA
# ============================================================

# Capacidad máxima de la batería del dron.
CAPACIDAD_BATERIA = 100.0

# El dron comienza cada recorrido con la batería completa.
BATERIA_INICIAL = CAPACIDAD_BATERIA

# Unidades de batería consumidas por kilómetro recorrido
# en condiciones de referencia, sin efecto del viento.
CONSUMO_POR_KM = 5.0

# Autonomía nominal del dron, expresada en kilómetros.
AUTONOMIA_NOMINAL = CAPACIDAD_BATERIA / CONSUMO_POR_KM

# Intensidad relativa del efecto del viento sobre el consumo.
# Un valor de 0.10 permite una variación de hasta un 10 %
# dependiendo de la dirección del desplazamiento.
FACTOR_VIENTO = 0.10


# ============================================================
# 3. CONFIGURACIÓN EXPERIMENTAL
# ============================================================

# Número de ejecuciones de cada algoritmo por instancia,
# tal y como exige el enunciado de la actividad.
NUM_REPLICAS = 5

# Semilla utilizada para generar los mapas de forma reproducible.
# Mantener la misma semilla permite volver a generar los mismos
# datos sin depender de valores aleatorios diferentes.
SEMILLA_DATOS = 42

# Semillas independientes para las cinco réplicas experimentales.
# Permiten reproducir el comportamiento del algoritmo aleatorizado.
SEMILLAS_EXPERIMENTOS = [101, 102, 103, 104, 105]


# ============================================================
# 4. COMPROBACIÓN DE LA CONFIGURACIÓN
# ============================================================

# Este bloque solo se ejecuta cuando lanzamos directamente
# este archivo desde la terminal.
# No se ejecutará cuando otros archivos importen sus constantes.
if __name__ == "__main__":

    print("CONFIGURACIÓN DE LA SIMULACIÓN")
    print("-" * 40)

    print(f"Dimensiones del mapa: {ANCHO_MAPA} x {ALTO_MAPA} km")
    print(f"Coordenadas del hub: {HUB}")
    print(f"Instancias: {TAMANOS_INSTANCIAS}")
    print(f"Estaciones de recarga: {NUM_ESTACIONES}")
    print(f"Zonas no-fly: {NUM_ZONAS_NO_FLY}")
    print(f"Margen de seguridad: {MARGEN_SEGURIDAD} km")

    print(f"Capacidad de batería: {CAPACIDAD_BATERIA}")
    print(f"Batería inicial: {BATERIA_INICIAL}")
    print(f"Consumo base por km: {CONSUMO_POR_KM}")
    print(f"Autonomía nominal: {AUTONOMIA_NOMINAL} km")
    print(f"Factor de viento: {FACTOR_VIENTO}")

    print(f"Número de réplicas: {NUM_REPLICAS}")
    print(f"Semilla de datos: {SEMILLA_DATOS}")
    print(f"Semillas experimentales: {SEMILLAS_EXPERIMENTOS}")

    print("-" * 40)
    print("Configuración cargada correctamente.")
