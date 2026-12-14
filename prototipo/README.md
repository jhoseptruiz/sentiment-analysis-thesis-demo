# Prototipo · Pantalla principal, noticias y mapa de relaciones

Prototipo funcional de la pantalla principal de la plataforma (CU_13), con datos reales:
precios de los 31 emisores del MSCI IPSA y referencias (Yahoo Finanzas) y noticias en español
(Google News) clasificadas por el modelo de sentimiento, e indicadores UF, IPC y TPM (mindicador.cl),
hasta el 19-11-2026.

Implementa la arquitectura del Capítulo 6 del informe: PostgreSQL 16 con el modelo de datos de la
Sección 6.2, una API REST en FastAPI con los servicios de la Sección 6.1 que usa la pantalla, y una
interfaz en React + TypeScript con la guía de estilos de la Sección 6.3.

## Cómo abrirlo

Requiere Docker (Docker Desktop en Windows o macOS).

```bash
docker compose up --build
```

Luego abrir **http://localhost:8000**. La primera vez tarda unos minutos: compila la interfaz y carga
la base. La documentación interactiva de la API queda en http://localhost:8000/api/docs.

Para detenerlo: `Ctrl+C` y `docker compose down` (agregar `-v` para borrar también la base).

## Qué se puede hacer

- **Módulo 1, gráfico y seguimiento:** cambiar entre los activos seguidos; buscar cualquier emisor
  del catálogo y seguirlo o dejar de seguirlo (límite del plan: 10); cambiar el período (1S, 1M, 3M, 1A);
  pasar el cursor por una marca para ver los titulares de esa jornada; ver la señal informativa con
  sus componentes y pesos (Ecuación 1.1).
- **Módulo 2, noticias:** feed de los activos seguidos con fuente, hora, sentimiento, confianza e
  impacto; filtro por sentimiento; al pulsar una noticia se muestra su activo en el gráfico.
- **Módulo 3, referencias:** ETF MSCI IPSA, S&P 500, USD/CLP y cobre, con su variación y evolución.
- **Página de noticias (CU_10):** titulares destacados y tabla de las últimas noticias de todo el catálogo,
  con filtros por alcance (todas o mis activos), sentimiento, sector y texto del titular, y "Cargar más".
  Al buscar un emisor en la barra superior estando en esta página, se filtran sus noticias.
- **Detalle de una noticia (CU_09):** al pulsarla se abre un panel con la clasificación en cada activo vinculado
  (sentimiento, confianza, jornada asignada, impacto y modelo), el enlace al medio, "Ver en el gráfico" y más
  noticias del mismo activo.
- **Mapa de relaciones (CU_14, plan Pro):** la cadena de valor del activo elegido: proveedores a la izquierda,
  clientes a la derecha, competencia abajo y propiedad arriba. Las relaciones comerciales se leyeron en los titulares
  (por ejemplo, Mallplaza y Parque Arauco son proveedores de espacio comercial de Falabella; Santander y Entel son
  clientes de LATAM Pass; Fepasa y Transap transportan carga para CMPC), cada una con los titulares que la respaldan.
  Cada tarjeta del catálogo muestra además la variación del día, la señal y la correlación de los retornos diarios con
  el activo central (250 jornadas). Se colorea por variación, señal o sentimiento y se ordena por titulares,
  correlación o variación. Clic en una tarjeta abre el detalle con el respaldo y los titulares (que abren la noticia);
  doble clic centra el mapa. El mapa ocupa la ventana sin desplazamiento: cada columna muestra las tarjetas que
  caben y el resto queda en "+N más", que abre la lista completa; la correlación y la señal van en el tooltip.
- **Enlaces directos:** `#/noticias`, `#/noticias/<id>` y `#/relaciones/<símbolo>`.
- **Tema claro y oscuro** con el botón de la barra superior.
- **Personalizar la pantalla (CU_17):** al pasar el cursor sobre un recuadro aparecen sus controles:
  **⠿** (arriba al centro) para moverlo, la esquina inferior derecha para cambiar su tamaño y **✕**
  para quitarlo. El botón **▦ Widgets** agrega widgets del catálogo (cotización del activo, lista de
  seguimiento con señal, comparación de activos, mapa de calor del catálogo, indicadores
  macroeconómicos y alertas recientes) y permite restablecer la disposición por defecto. Cada cambio se
  guarda solo en la base de datos (tabla `disposicion_pantalla`). Cada recuadro tiene un tamaño mínimo
  y su contenido se ajusta al espacio disponible.
- **Posición libre y reordenamiento:** un recuadro queda donde se suelta, aunque haya espacio vacío arriba.
  Si se suelta sobre otro, se reordenan: los de una misma fila (igual alto) o columna (igual ancho)
  cambian de orden conservando su tamaño; si no comparten fila ni columna, intercambian lugar y tamaño.
  Mientras se arrastra, los demás recuadros se mueven a su lugar futuro y un aviso abajo indica qué pasará.
- **Página de alto fijo:** la grilla ajusta el alto de sus filas a la ventana, así que la página no se
  desplaza; noticias y referencias se desplazan dentro de su recuadro. Si no hay espacio para un widget
  nuevo, se achica el recuadro al que más le sobra alto; un movimiento que no cabe se deshace.
- **Plan Pro:** el usuario de demostración tiene el plan máximo (historial completo, 20 activos,
  pantalla personalizable y alertas). El control de acceso por plan se aplica en el servidor (RNF-02).

## Alcance y límites del prototipo

- No hay inicio de sesión: todas las solicitudes actúan como el usuario de demostración (plan Pro).
- Las alertas de la demostración (SQM-B, LTM: noticia nueva; Falabella, Copec: cambio de signo de la señal)
  y sus notificaciones se generaron desde los datos reales con la regla del proceso de alertas.
- Mindicador.cl no publica aún el IPC de 2026: el widget muestra el último disponible con su fecha.
- Los datos están congelados al 19-11-2026; no corre el proceso programado de obtención.
- Las clasificaciones son predicciones **fuera de muestra** de BETO + FinancES v2 (ventana expansiva):
  ningún titular fue clasificado por un modelo que lo vio al entrenar.
- Yahoo Finanzas repite el cierre de casi todos los emisores chilenos en 57 jornadas de jul-oct 2026;
  esas jornadas se descartan, por lo que el gráfico de 1 año salta ese tramo.
- Yahoo no publica el MSCI IPSA: se muestra el ETF que lo replica como aproximación.
- La métrica de impacto usa una fórmula candidata (mediana del movimiento en días con noticias de la
  clase ÷ mediana del movimiento en todas las jornadas del último año); se definirá con pruebas.
- **Mapa de relaciones, extracción con LLM (RF-31):** `carga/relaciones_llm.csv` tiene las relaciones que un LLM (Claude)
  leyó en 992 titulares candidatos (los que nombran a dos emisores y los de un emisor con palabras como alianza,
  contrato o arriendo): 125 relaciones de proveedor, competidor o controlador, con 83 empresas fuera del catálogo. Se
  cargan como propuestas, que en el sistema aprueba el Administrador (CU_32). Las 22 alianzas detectadas (por ejemplo,
  Codelco–SQM) no se cargan porque RF-27 no tiene ese tipo. En el sistema la extracción la hace el proceso programado.
- **Mapa de relaciones, apariciones conjuntas:** las apariciones conjuntas (RF-29) se calculan desde los titulares con el
  diccionario de alias usado para recolectar las noticias. La demostración usa una ventana de 365 días y un umbral
  de 3 noticias, porque el corpus trae pocas noticias por emisor (RF-29 indica 90 días; es un parámetro).
- **Mapa de relaciones, parte de demostración:** las 14 relaciones de propiedad (controladores y grupo económico)
  se cargaron a mano desde información pública y se marcan como "demostración"; en el sistema provienen de la CMF
  y de GLEIF (RF-28). No hay relaciones propuestas por el LLM (RF-31) ni revisión del administrador (CU_32).
- La página Mercado sigue fuera del alcance del prototipo.
- Gráfico: TradingView Lightweight Charts (Apache 2.0), que exige mostrar su logotipo.

## Estructura

```
db/schema.sql        esquema generado desde el modelo de datos del informe
db/datos.sql.gz      datos reales (se cargan solos al crear la base)
backend/app/         API FastAPI (main.py), señal e impacto (senal.py) y vinculación por alias (alias.py)
frontend/src/        interfaz React + TypeScript (App.tsx, modulos.tsx, paginas/, componentes/);
                     paleta.css se genera desde la guía de estilos
carga/               cargador de datos (cargar.py, demo.py, relaciones.py) y exportación del volcado
                     (solo para regenerar los datos)
```

## Desarrollo

```bash
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt yfinance
docker compose up -d db                                  # base en 127.0.0.1:55432
cd backend && ../.venv/bin/uvicorn app.main:app --reload # API en :8000
cd frontend && npm install && npm run dev                # interfaz en :5173 (reenvía /api a :8000)
```
