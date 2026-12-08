# Simulador de cargas eléctricas puntuales

Proyecto final, tercer parcial de **Mecánica y Electromagnetismo** (ESCOM-IPN, grupo 2CV2).

**Integrante:** Mauricio López Juárez

## Descripción

Programa en Python que analiza un sistema de cargas eléctricas puntuales en una dimensión (eje x) o dos dimensiones (plano xy). Con la **ley de Coulomb** y el **principio de superposición**:

- calcula la distancia y la fuerza que cada carga ejerce sobre una carga elegida, indica si la interacción es atractiva o repulsiva y obtiene la **fuerza neta** (componentes, magnitud y dirección o sentido);
- calcula el **campo eléctrico total** en los puntos que defina el usuario (mínimo 3), con la contribución de cada carga;
- comprueba que se cumpla la relación **F = qE**;
- grafica las cargas (rojo para +, azul para −), las fuerzas individuales, la fuerza neta y las **líneas de campo**, coloreadas según la intensidad.

Constante usada: k = 8.99 × 10⁹ N·m²/C². Las cargas se pueden capturar en C, mC, μC o nC y las posiciones en m, cm o mm. Internamente todo se convierte al SI, así que los resultados salen en m, N y N/C.

### Validaciones

- Solo acepta datos numéricos y repite la pregunta si el dato no es válido.
- No permite cargas de valor cero ni dos cargas en la misma posición.
- No permite calcular el campo en la posición de una carga, porque ahí r = 0.
- No calcula la fuerza de una carga sobre sí misma.
- Pide al menos 2 cargas en 1D, al menos 3 en 2D y al menos 3 puntos de campo.

El proyecto tiene **dos interfaces** que usan el mismo modelo físico:

- 🌐 **Aplicación web** (`app.py`, Streamlit): tablas editables, resultados al instante, cálculo paso a paso y gráficas.
- 💻 **Versión de consola** (`simulador.py`): menú interactivo en la terminal.

**App en línea:** https://simulador-cargas-mauricio.streamlit.app/
**Repositorio:** https://github.com/MauricioLopez123/simulador-cargas

## Lenguaje y librerías

- **Python 3.8+**
- **NumPy**: operaciones con vectores
- **Matplotlib**: gráficas (`streamplot` para las líneas de campo)
- **Plotly**: gráficas interactivas (zoom, desplazamiento y valores al pasar el mouse)
- **Pandas**: tablas de datos y resultados
- **Streamlit**: interfaz web

## Instalación

```bash
git clone <URL-del-repositorio>
cd simulador-cargas
pip install -r requirements.txt
```

## Ejecución

**Aplicación web** (se abre en el navegador en http://localhost:8501):

```bash
streamlit run app.py
```

En la barra lateral se elige 1D o 2D, las unidades, el tipo de gráfica (interactiva con zoom o estática) y se pueden cargar los 3 casos de prueba con un clic. Las cargas y los puntos se editan directamente en las tablas.

**Versión de consola** (menú para capturar tus propias cargas):

```bash
python simulador.py
```

**Casos de prueba del reporte** (cargan los datos automáticamente):

```bash
python simulador.py --ejemplo 1            # Caso 1: una dimensión
python simulador.py --ejemplo 2            # Caso 2: dos dimensiones
python simulador.py --ejemplo 3 --guardar  # Caso 3: además guarda las gráficas en figuras/
```

Otras opciones: `--sin-graficas` muestra solo los resultados numéricos.

## Ejemplo de uso

```
MENÚ PRINCIPAL
  1) Capturar un sistema de cargas nuevo
  2) Cargar un caso de prueba del reporte
  0) Salir
Opción: 1

¿En qué dimensión quieres trabajar?  -> 2
Unidad de las cargas:  -> 3 (μC)      Unidad de las posiciones: -> 1 (m)
¿Cuántas cargas? -> 3
  q1 = 2    en (0, 0)
  q2 = -3   en (0.3, 0)
  q3 = 4    en (0, 0.4)
¿Sobre qué carga quieres calcular la fuerza? -> 1 (q1)
Puntos de campo: (0.3, 0.4), (0.15, 0), (-0.2, -0.2)
```

Salida (fragmento):

```
  F(q2→q1): atractiva
     distancia r = 0.3000 m
     |F| = k|q1·q2|/r² = 5.9933e-01 N
     Fx =  5.9933e-01 N   Fy =  0.0000e+00 N   θ = 0.00°
  F(q3→q1): repulsiva
     distancia r = 0.4000 m
     |F| = k|q1·q3|/r² = 4.4950e-01 N
     Fx =  0.0000e+00 N   Fy = -4.4950e-01 N   θ = 270.00°

  >>> FUERZA NETA (suma vectorial)
     Fx =  5.9933e-01 N   Fy = -4.4950e-01 N
     |F_neta| = √(Fx² + Fy²) = 7.4917e-01 N
     dirección θ = 323.13° (medido desde +x, antihorario)
```

Después se abren dos ventanas: la gráfica de fuerzas y la de líneas de campo.

## Estructura del proyecto

```
simulador-cargas/
├── app.py             # interfaz web (Streamlit)
├── simulador.py       # interfaz de consola
├── fisica.py          # modelo físico: Coulomb, superposición, campo
├── graficas.py        # gráficas estáticas (Matplotlib)
├── graficas_web.py    # gráficas interactivas con zoom (Plotly)
├── requirements.txt   # dependencias
├── README.md
├── figuras/           # gráficas de los casos de prueba (--guardar)
└── capturas/          # capturas de la aplicación web
```

## Publicar la app en internet (Streamlit Community Cloud, gratis)

1. Sube este proyecto a un repositorio **público** de GitHub.
2. Entra a https://share.streamlit.io con tu cuenta de GitHub.
3. Elige **Create app**, selecciona el repositorio, la rama `main` y el archivo `app.py`.
4. Presiona **Deploy**. En unos minutos tendrás un link para compartir.

## Herramientas de IA

Se usó Claude (Anthropic) como apoyo para estructurar el código, generar las gráficas y redactar la documentación. Los resultados se verificaron con cálculos a mano incluidos en el reporte.
