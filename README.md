
# Planificación multiobjetivo de rutas de drones en entornos urbanos

## 1. Descripción del proyecto

Este proyecto se desarrolla como parte de la Actividad 2 de la asignatura Diseño Avanzado de Algoritmos del Bachelor en Informática.

El objetivo es resolver un problema de planificación de rutas de drones en un entorno urbano con restricciones geométricas y energéticas. Cada dron debe partir de un hub central, visitar todos los destinos de entrega una única vez y regresar al punto de partida, evitando las zonas de vuelo prohibido y respetando las limitaciones de batería.

El problema considera tres objetivos de minimización:

- Distancia total recorrida.
- Riesgo acumulado durante el trayecto.
- Número de recargas realizadas.

Se utiliza un grafo dirigido con pesos vectoriales para representar los desplazamientos permitidos entre los distintos nodos.

## 2. Algoritmos implementados

Se han desarrollado tres técnicas de resolución:

### Branch & Bound

Algoritmo exacto basado en la exploración de soluciones mediante backtracking y la aplicación de cotas inferiores que permiten descartar ramas de búsqueda.

Se establece un límite temporal de 10 segundos por ejecución. Cuando se alcanza este límite, se devuelven las soluciones no dominadas encontradas hasta ese momento, sin garantizar su optimalidad global.

### Heurística geométrica

Algoritmo constructivo basado en la visibilidad entre nodos y la detección de intersecciones con polígonos.

Utiliza una búsqueda en haz (Beam Search), diferentes configuraciones de pesos y estimaciones del coste pendiente para seleccionar las rutas parciales más prometedoras.

### Recocido simulado

Metaheurística que utiliza las soluciones obtenidas por la heurística geométrica como punto de partida.

Explora nuevas alternativas mediante modificaciones aleatorias de las rutas y permite aceptar temporalmente soluciones de mayor coste para reducir el riesgo de quedar atrapado en óptimos locales.

Los tres algoritmos mantienen un conjunto de soluciones no dominadas mediante el criterio de dominancia de Pareto.

## 3. Estructura del proyecto

    actividad_drones/
    ├── datasets/
    ├── exact_bb/
    ├── geo_heuristic/
    ├── metaheuristic/
    ├── graficas/
    │   ├── mapas/
    │   ├── resultados/
    │   └── rutas/
    ├── resultados/
    │   └── experimentos/
    ├── tests/
    ├── configuracion.py
    ├── experimentos.py
    ├── generar_datos.py
    ├── geometria.py
    ├── grafo.py
    ├── integracion.py
    ├── main.py
    ├── mediciones.py
    ├── metricas.py
    ├── pareto.py
    ├── validar_datasets.py
    ├── visualizar_mapas.py
    ├── visualizar_resultados.py
    ├── visualizar_rutas.py
    ├── requirements.txt
    ├── .gitignore
    └── README.md

## 4. Requisitos e instalación

El proyecto se ha desarrollado y probado en el siguiente entorno:

- Sistema operativo: Windows 10.
- Python: 3.12.6.
- Matplotlib: 3.11.2.

Los algoritmos y las pruebas unitarias utilizan únicamente librerías de la biblioteca estándar de Python. Matplotlib se emplea para generar las representaciones gráficas.

Para instalar las dependencias, ejecutar desde la raíz del proyecto:

```bash
python -m pip install -r requirements.txt
```

## 5. Ejecución del programa

El archivo main.py constituye el punto de entrada común para los tres algoritmos.

Para ejecutar todos los algoritmos sobre una instancia:

```bash
python main.py datasets/instancia_10.json
```

También es posible ejecutar cada algoritmo de forma independiente:

```bash
python main.py datasets/instancia_10.json --algoritmo exact_bb
```

```bash
python main.py datasets/instancia_10.json --algoritmo geo_heuristic
```

```bash
python main.py datasets/instancia_10.json --algoritmo metaheuristic
```

Para consultar los parámetros disponibles:

```bash
python main.py --help
```

Los resultados de estas ejecuciones se guardan en la carpeta resultados/integracion/.

## 6. Instancias del problema

La carpeta datasets contiene cuatro instancias en formato JSON:

| Archivo | Destinos |
|---|---:|
| instancia_10.json | 10 |
| instancia_15.json | 15 |
| instancia_20.json | 20 |
| instancia_25.json | 25 |

Cada instancia incluye un hub central, cuatro estaciones de recarga, tres zonas de vuelo prohibido y los parámetros asociados al consumo y a la capacidad de la batería.

Las instancias se pueden validar mediante:

```bash
python validar_datasets.py
```

## 7. Experimentación

La evaluación experimental se realiza sobre las cuatro instancias, utilizando los tres algoritmos y cinco réplicas por combinación.

En total, se realizan 60 réplicas experimentales.

Los principales parámetros utilizados son:

| Parámetro | Valor |
|---|---|
| Número de destinos | 10, 15, 20 y 25 |
| Réplicas por combinación | 5 |
| Límite temporal de Branch & Bound | 10 segundos |
| Ancho del haz | 10 |
| Temperatura inicial | 1.0 |
| Temperatura mínima | 0.001 |
| Factor de enfriamiento | 0.995 |
| Máximo de iteraciones por configuración | 1500 |
| Semillas aleatorias | 42, 43, 44, 45 y 46 |

Las métricas analizadas son:

- Tiempo de ejecución.
- Memoria pico.
- Hipervolumen dominado.
- Diversidad de las soluciones.
- Número de soluciones no dominadas.
- Distancia, riesgo y número de recargas.

Las mediciones de tiempo y memoria se realizan en ejecuciones independientes para evitar que la instrumentación de memoria altere los tiempos registrados.

Para reproducir el experimento completo sin modificar los resultados originales:

```bash
python experimentos.py --salida resultados/reproduccion
```

También se puede realizar una prueba reducida:

```bash
python experimentos.py --destinos 10 --replicas 1 --salida resultados/prueba
```

Los directorios de salida deben estar vacíos o no existir previamente.

Los tiempos de ejecución y las mediciones de memoria pueden variar dependiendo del equipo utilizado. En Branch & Bound, el límite temporal también puede afectar a las soluciones encontradas.

## 8. Resultados experimentales

Los resultados originales se encuentran en resultados/experimentos/.

| Archivo | Contenido |
|---|---|
| configuracion_experimental.json | Entorno y parámetros del experimento |
| resultados_completos.json | Resultados detallados de las réplicas |
| resultados_replicas.csv | Mediciones individuales |
| resumen_experimental.csv | Resultados estadísticos |
| limites_normalizacion.json | Límites utilizados para normalizar los objetivos |
| fronteras_pareto.json | Fronteras acumuladas por algoritmo e instancia |
| replicas/ | Resultados individuales en formato JSON |

Estos archivos permiten consultar y analizar los resultados sin necesidad de repetir los experimentos.

## 9. Representaciones gráficas

Para generar los mapas de las instancias:

```bash
python visualizar_mapas.py
```

Para generar las gráficas de tiempo, memoria, hipervolumen, diversidad y fronteras de Pareto:

```bash
python visualizar_resultados.py
```

Para representar las rutas obtenidas:

```bash
python visualizar_rutas.py
```

Las representaciones se guardan en formato PNG y SVG dentro de la carpeta graficas/.

Antes de representar cada ruta, se comprueba nuevamente su viabilidad geométrica y energética.

## 10. Pruebas y validación

El proyecto incluye 137 pruebas unitarias destinadas a comprobar el funcionamiento de los distintos componentes.

Las pruebas abarcan:

- Operaciones geométricas y detección de intersecciones.
- Dominancia y fronteras de Pareto.
- Funcionamiento de los tres algoritmos.
- Integración y validación de rutas.
- Medición del rendimiento.
- Cálculo de las métricas multiobjetivo.

Para ejecutar todas las pruebas:

```bash
python -m unittest discover -s tests -v
```

La validación de las rutas comprueba que todos los destinos se visitan una única vez, que el recorrido comienza y termina en el hub, que no se atraviesan zonas de vuelo prohibido y que se respetan las restricciones de batería.

## 11. Contexto académico

Actividad 2 — Diseño Avanzado de Algoritmos.

Bachelor en Informática.
