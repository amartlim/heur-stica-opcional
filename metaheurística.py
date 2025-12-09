import time
import math
import random

puntos = [(0,0), (1,5), (4,2), (6,6), (8,3), (3,7), (7,1)]
n = len(puntos)

def distancia_euclidiana(p1, p2):
    """
    Calcula la distancia euclídea entre dos puntos p1 y p2.
    """
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

# Matriz de distancias entre todas las parejas de puntos
matriz_distancias = [
    [distancia_euclidiana(puntos[i], puntos[j]) for j in range(n)]
    for i in range(n)
]

def calcular_distancia_ruta(ruta):
    """
    Calcula la longitud total de una ruta cerrada (vuelve al inicio).
    La ruta es una lista de índices de ciudades.
    """
    distancia_total = 0.0
    for i in range(len(ruta)):
        ciudad_actual = ruta[i]
        ciudad_siguiente = ruta[(i + 1) % len(ruta)]  # vuelve al origen al final
        distancia_total += matriz_distancias[ciudad_actual][ciudad_siguiente]
    return distancia_total

def ruta_a_coordenadas(ruta):
    """
    Convierte una ruta de índices a coordenadas (x, y).
    """
    return [puntos[i] for i in ruta]

#  1. Recocido Simulado

def recocido_simulado_tsp(num_iteraciones=5000, temperatura_inicial=100.0, alfa=0.995):
    """
    Recocido simulado para el TSP.
    - Solución inicial: ruta aleatoria.
    - Vecino: intercambiar dos ciudades.
    - Acepta soluciones peores con probabilidad dependiente de la temperatura.
    """
    # Ruta inicial aleatoria
    ruta_actual = list(range(n))
    random.shuffle(ruta_actual)
    coste_actual = calcular_distancia_ruta(ruta_actual)

    mejor_ruta = ruta_actual[:]
    mejor_coste = coste_actual

    temperatura = temperatura_inicial
    inicio = time.time()

    for _ in range(num_iteraciones):
        # Generar vecino: swap de dos posiciones
        i, j = random.sample(range(n), 2)
        ruta_vecina = ruta_actual[:]
        ruta_vecina[i], ruta_vecina[j] = ruta_vecina[j], ruta_vecina[i]

        coste_vecino = calcular_distancia_ruta(ruta_vecina)
        diferencia = coste_vecino - coste_actual

        # Criterio de aceptación (Metropolis)
        if diferencia < 0 or random.random() < math.exp(-diferencia / temperatura):
            ruta_actual, coste_actual = ruta_vecina, coste_vecino
            if coste_actual < mejor_coste:
                mejor_ruta, mejor_coste = ruta_actual[:], coste_actual

        # Enfriamiento de la temperatura
        temperatura *= alfa
        if temperatura < 1e-4:
            temperatura = 1e-4

    fin = time.time()
    tiempo_ejecucion = fin - inicio
    return mejor_ruta, mejor_coste, tiempo_ejecucion

#  2. Búsqueda Tabú

def busqueda_tabu_tsp(num_iteraciones=1000, tenencia_tabu=7):
    """
    Búsqueda tabú para el TSP.
    - Solución inicial: ruta aleatoria.
    - Vecindario: todos los swaps (i, j).
    - Lista tabú para evitar volver a movimientos recientes.
    """
    ruta_actual = list(range(n))
    random.shuffle(ruta_actual)
    coste_actual = calcular_distancia_ruta(ruta_actual)

    mejor_ruta = ruta_actual[:]
    mejor_coste = coste_actual

    # Diccionario: movimiento (ciudad_a, ciudad_b) -> iteración hasta la que es tabú
    lista_tabu = {}

    inicio = time.time()

    for iteracion in range(num_iteraciones):
        mejor_vecino = None
        mejor_coste_vecino = float('inf')
        mejor_movimiento = None

        # Recorremos todos los vecinos por intercambio de dos posiciones
        for i in range(n - 1):
            for j in range(i + 1, n):
                ruta_vecina = ruta_actual[:]
                ruta_vecina[i], ruta_vecina[j] = ruta_vecina[j], ruta_vecina[i]
                movimiento = (ruta_actual[i], ruta_actual[j])

                coste_vecino = calcular_distancia_ruta(ruta_vecina)

                # Comprobamos si el movimiento es tabú y no mejora el mejor global
                if lista_tabu.get(movimiento, 0) > iteracion and coste_vecino >= mejor_coste:
                    continue  # descartamos por ser tabú sin aspiración

                # Actualizamos mejor vecino encontrado
                if coste_vecino < mejor_coste_vecino:
                    mejor_vecino = ruta_vecina
                    mejor_coste_vecino = coste_vecino
                    mejor_movimiento = movimiento

        if mejor_vecino is None:
            # No se ha encontrado ningún vecino válido (raro, pero por si acaso)
            break

        # Actualizamos la solución actual
        ruta_actual = mejor_vecino
        coste_actual = mejor_coste_vecino

        # Marcamos el movimiento como tabú durante varias iteraciones
        if mejor_movimiento:
            lista_tabu[mejor_movimiento] = iteracion + tenencia_tabu

        # Actualizamos la mejor solución global
        if coste_actual < mejor_coste:
            mejor_ruta, mejor_coste = ruta_actual[:], coste_actual

    fin = time.time()
    tiempo_ejecucion = fin - inicio
    return mejor_ruta, mejor_coste, tiempo_ejecucion

#  3. Colonia de Hormigas (ACO)

def colonia_hormigas_tsp(num_hormigas=None, num_iteraciones=100, alfa=1.0, beta=5.0, evaporacion=0.5, Q=100):
    """
    Algoritmo de Colonia de Hormigas para el TSP.
    - Varias hormigas construyen rutas probabilísticas.
    - Las mejores rutas refuerzan feromonas.
    - Las feromonas se evaporan en cada iteración.
    """
    if num_hormigas is None:
        num_hormigas = n  # por defecto, una hormiga por ciudad

    # Matriz de feromonas (inicialmente todo a 1)
    feromonas = [[1.0 for _ in range(n)] for _ in range(n)]

    # Visibilidad: 1 / distancia (cuanto más cerca, más atractivo)
    visibilidad = [
        [0 if i == j else 1.0 / matriz_distancias[i][j] for j in range(n)]
        for i in range(n)
    ]

    mejor_ruta_global = None
    mejor_coste_global = float('inf')

    inicio = time.time()

    for _ in range(num_iteraciones):
        todas_rutas = []
        todos_costes = []

        # Cada hormiga construye una ruta completa
        for _h in range(num_hormigas):
            ciudad_inicio = random.randrange(n)
            ruta = [ciudad_inicio]
            no_visitadas = set(range(n)) - {ciudad_inicio}

            # Construcción de la ruta de la hormiga
            while no_visitadas:
                i = ruta[-1]
                denominador = 0.0

                # Calculamos el denominador para las probabilidades
                for j in no_visitadas:
                    tau = feromonas[i][j] ** alfa
                    eta = visibilidad[i][j] ** beta
                    denominador += tau * eta

                # Calculamos probabilidad de ir a cada ciudad no visitada
                probabilidades = []
                for j in no_visitadas:
                    tau = feromonas[i][j] ** alfa
                    eta = visibilidad[i][j] ** beta
                    p = (tau * eta) / denominador
                    probabilidades.append((j, p))

                # Selección por ruleta (roulette wheel selection)
                r = random.random()
                acumulado = 0.0
                siguiente_ciudad = None
                for j, p in probabilidades:
                    acumulado += p
                    if r <= acumulado:
                        siguiente_ciudad = j
                        break
                if siguiente_ciudad is None:
                    # Por si acaso hay problemas numéricos, cogemos una ciudad cualquiera
                    siguiente_ciudad = list(no_visitadas)[-1]

                ruta.append(siguiente_ciudad)
                no_visitadas.remove(siguiente_ciudad)

            coste_ruta = calcular_distancia_ruta(ruta)
            todas_rutas.append(ruta)
            todos_costes.append(coste_ruta)

            # Actualizamos mejor solución global si mejora
            if coste_ruta < mejor_coste_global:
                mejor_ruta_global = ruta[:]
                mejor_coste_global = coste_ruta

        # Evaporación de feromonas en todas las aristas
        for i in range(n):
            for j in range(n):
                feromonas[i][j] *= (1 - evaporacion)
                if feromonas[i][j] < 1e-6:
                    feromonas[i][j] = 1e-6  # umbral mínimo para no llegar a cero

        # Depositar feromonas según la calidad de las rutas
        for ruta, coste_ruta in zip(todas_rutas, todos_costes):
            deposito = Q / coste_ruta
            for i in range(n):
                a = ruta[i]
                b = ruta[(i + 1) % n]
                feromonas[a][b] += deposito
                feromonas[b][a] += deposito  # grafo no dirigido

    fin = time.time()
    tiempo_ejecucion = fin - inicio
    return mejor_ruta_global, mejor_coste_global, tiempo_ejecucion

#main
if __name__ == "__main__":
    # Fijamos semilla para reproducibilidad
    random.seed(42)

    # Ejecutar las tres metaheurísticas
    ruta_sa, coste_sa, tiempo_sa = recocido_simulado_tsp()
    ruta_tabu, coste_tabu, tiempo_tabu = busqueda_tabu_tsp()
    ruta_aco, coste_aco, tiempo_aco = colonia_hormigas_tsp()

    # Mejor coste encontrado entre los tres métodos
    mejor_coste_global = min(coste_sa, coste_tabu, coste_aco)

    def mostrar_resultado(nombre, ruta, coste, tiempo):
        """
        Imprime de forma bonita los resultados de un método.
        """
        porcentaje_sobre_mejor = (
            (coste - mejor_coste_global) / mejor_coste_global * 100
            if mejor_coste_global > 0 else 0
        )
        print(f"{nombre}:")
        print(f"  Ruta (índices): {ruta}")
        print(f"  Ruta (coords):  {ruta_a_coordenadas(ruta)}")
        print(f"  Distancia total: {coste:.4f}")
        print(f"  Tiempo: {tiempo * 1000:.2f} ms")
        print(f"  % sobre la mejor: {porcentaje_sobre_mejor:.2f}%")
        print()

    print("Resultados sobre puntos:", puntos)
    print("========================================\n")

    mostrar_resultado("Recocido Simulado", ruta_sa, coste_sa, tiempo_sa)
    mostrar_resultado("Búsqueda Tabú", ruta_tabu, coste_tabu, tiempo_tabu)
    mostrar_resultado("Colonia de Hormigas (ACO)", ruta_aco, coste_aco, tiempo_aco)

    # Comentarios breves (ventajas y desventajas)
    print("Comentarios breves:")
    print("- Recocido Simulado: sencillo de programar, rápido y capaz de escapar de óptimos locales,")
    print("  pero depende bastante de la temperatura inicial y del número de iteraciones.")
    print("- Búsqueda Tabú: explora mejor el vecindario evitando ciclos, aunque es algo más lenta")
    print("  porque evalúa muchos vecinos en cada iteración.")
    print("- Colonia de Hormigas: suele encontrar buenas soluciones estables, aunque tiene más")
    print("  parámetros y es más compleja de ajustar.\n")

    # Reflexión final (máx 5 líneas)
    print("Reflexión final:")
    print("En este problema pequeño (7 puntos) las tres metaheurísticas consiguen soluciones muy similares,")
    print("cercanas al óptimo. El recocido simulado es el más sencillo de programar y probar.")
    print("La búsqueda tabú mejora la exploración controlando los movimientos prohibidos.")
    print("La colonia de hormigas aprovecha la información acumulada de muchas soluciones, pero requiere más ajuste.")
