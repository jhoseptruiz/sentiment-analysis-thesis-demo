# Guía de etiquetado de titulares, v2

Reemplaza a `guia_etiquetado.md` (v1, 21-11-2026), que se conserva para comparar.
Se aplica a cada par (empresa, titular): la misma noticia puede tener etiquetas
distintas para dos empresas.

## 0. Base metodológica

**Pregunta guía y reglas generales.** Siguen los protocolos de tres corpus de
referencia:

- **Financial PhraseBank** (Malo et al., 2014). La pregunta es si, desde el punto
  de vista de un inversionista, la noticia puede tener un efecto positivo,
  negativo o neutro en el precio de la acción. Lo que no tiene relevancia
  económica es neutro.
- **SemEval-2017 Task 5** (Cortis et al., 2017). El sentimiento se asigna a una
  empresa desde el punto de vista de un inversionista. Información que implica
  una tendencia futura favorable es positiva.
- **SEntFiN 1.0** (Sinha et al., 2022):
  - "Pensar como inversionista y no especular con conocimiento previo: el
    sentimiento sale solo de lo que dice el titular."
  - Si la entidad es un regulador u organismo de gobierno, no aplica el
    sentimiento financiero.
  - Se entrena a los anotadores con ejemplos y una lista de casos ambiguos
    resueltos (aquí, la sección 4).

**Dónde se equivocan hasta los expertos.**

- En SEntFiN, los anotadores coinciden en 98 % al separar positivo de negativo,
  pero solo en 80 % al separar neutro de positivo.
- En SemEval-2017, tres anotadores expertos lograron una correlación promedio de
  0,54 en titulares.
- Por eso la tabla de la sección 2 resuelve con evidencia empírica qué tipo de
  hecho es positivo y cuál es neutro: la reacción promedio del precio medida en
  estudios de eventos.

## 1. Relevancia (sí / no)

**Relevante:** el titular trata del negocio de la empresa cotizada:

- resultados y finanzas;
- inversiones, compras y ventas de activos;
- regulación, juicios y sanciones;
- operación;
- gobierno corporativo;
- clasificación de riesgo;
- su movimiento en bolsa o las recomendaciones de analistas.

**No relevante:**

- **Alias equivocado o entidad homónima:**
  - CCU como Centro Cultural Universitario;
  - Huachipato como club de fútbol;
  - Colbún como comuna;
  - personas que solo comparten el apellido.
- **Patrocinios, responsabilidad social, cultura, deportes, premios y rankings de
  marca empleadora.**
- **Promociones, descuentos, campañas y noticias de servicio al consumidor:**
  horarios, cómo hacer un trámite, reclamos individuales.
- **Notas donde la empresa aparece solo de pasada** o como fuente de una opinión
  general sobre el país, por ejemplo "CEO de X: el país necesita…".
- **El "Caso SQM" político**, salvo que implique una sanción a la empresa.

## 2. Sentimiento (solo si es relevante)

**Pregunta:** ¿cómo reaccionaría en promedio el precio de **esta** acción ante
este hecho?

La tabla dice qué hacer con cada tipo de hecho corporativo. La columna
"Evidencia" es el resultado típico en la literatura de estudios de eventos.

| Hecho que informa el titular | Clase | Evidencia (dirección de la reacción del precio) |
|---|---|---|
| Utilidades o resultados al alza o sobre lo esperado | + | Ball y Brown (1968) |
| Utilidades a la baja, pérdidas o bajo lo esperado | − | ídem |
| Aumento o inicio de dividendos | + | Michaely, Thaler y Womack (1995) |
| Recorte o suspensión de dividendos | − | ídem |
| Recompra de acciones; compra de acciones por controladores o ejecutivos | + | Ikenberry, Lakonishok y Vermaelen (1995) |
| Aumento de capital o emisión de acciones | − | Asquith y Mullins (1986) |
| Emisión de bonos o refinanciamiento rutinario | 0 | Eckbo (1986): reacción cercana a cero |
| La empresa **es comprada** o recibe una oferta (OPA) | + | Andrade, Mitchell y Stafford (2001) |
| La empresa **compra** otra empresa | 0 | ídem: el comprador queda cerca de cero en promedio |
| La empresa **vende** un activo o negocio (desinversión) | + | Jain (1985); Hite, Owers y Rogers (1987) |
| Plan de inversión o expansión con monto concreto (planta, proyecto, nuevo formato) | + | McConnell y Muscarella (1985) |
| Sube la clasificación de riesgo | + | Holthausen y Leftwich (1986): efecto débil |
| Baja la clasificación de riesgo | − | ídem: efecto claro y significativo |
| Mejora la recomendación de un analista o el precio objetivo | + | Womack (1996) |
| Empeora la recomendación de un analista | − | ídem |
| Sanción, multa o fallo **material**; investigación formal del regulador | − | Karpoff y Lott (1993) |
| Fallo favorable o multa anulada | + | — |
| Huelga, paralización, cierre de planta, ciberataque, accidente con paralización | − | — |
| Alza en bolsa reportada en el titular | + | (es el hecho mismo) |
| Caída en bolsa reportada en el titular | − | (es el hecho mismo) |
| Nombramientos y cambios de ejecutivos sin conflicto | 0 | — |
| Apertura rutinaria de una tienda o ruta sin monto de inversión | 0 | — |
| Opinión, entrevista o noticia mixta | 0 | — |
| Hecho inmaterial: reclamo de un cliente, multa menor | 0 | — |

**Material** significa que el titular da un monto relevante para la empresa o
habla de paralización, licencia o regulador sectorial. Si no lo dice, es neutro.

## 3. Reglas generales

1. **Solo el texto del titular**, sin lo que se sabe de lo que pasó después
   (regla de SEntFiN).
2. **Si el titular informa un hecho de la tabla, manda la tabla**, aunque el tono
   sea neutro. Ejemplo: "CMPC vende su operación forestal en Argentina por
   US$170 millones" es + porque es una desinversión.
3. **Expectativas y anuncios cuentan igual que los hechos**: "prevé", "planea",
   "evalúa invertir US$X".
4. **Comparaciones entre empresas** ("Falabella supera a SQM en bolsa"): + para la
   que sube, 0 para la otra salvo que el titular diga que cae.
5. **Hechos mixtos → 0.** Por ejemplo:
   - "SQM triplica utilidades, pero anticipa menores precios";
   - "Latam gana más, pero rebaja previsiones";
   - "CCU mejora en el trimestre, pero cae en el acumulado".

   Se probó la regla "manda lo más reciente o la previsión" y empeoró el acuerdo
   con la muestra humana (5 de 5 casos; prueba del 22-11-2026). Está pendiente
   de validar contra el retorno de mercado.

   **No es mixto** que suba el ingreso y caiga la utilidad: manda la utilidad,
   que es lo que mira el mercado (Ball y Brown, 1968). "Ganancias caen pese a
   alza de ingresos" es −.
6. **Empresas reguladas** (sanitarias, eléctricas):
   - El alza de tarifas fijada por decreto o proceso tarifario es + (ingreso
     regulado).
   - Los avisos de cortes programados, planes por lluvias, recargos estacionales
     y atención a clientes son servicio al consumidor: no relevante.
   - Las compensaciones masivas a clientes son −.
7. **Juicios y multas:**
   - Un fallo o indemnización por un caso individual con monto menor no es
     relevante.
   - Una multa del regulador sectorial es relevante: 0 si el monto es menor, −
     si es material.
8. **Accidente fatal en planta:** − solo si hay paralización o sanción; si no, 0.

## 4. Casos ambiguos resueltos

Salen de los desacuerdos entre la v1 y la muestra humana del 22-11.

| Titular (resumido) | v1 | v2 | Por qué |
|---|---|---|---|
| CMPC vende negocio de corrugados a Smurfit Westrock por US$420 M | 0 | + | desinversión |
| Grupo Faro Verde adquiere activos forestales de CMPC | 0 | + | desinversión (CMPC es quien vende) |
| Cencosud figuraría entre los interesados en comprar supermercados Toledo | 0 | 0 | Cencosud es el comprador |
| Nuevo megaproyecto de Cencosud: US$28 millones | 0 | + | inversión con monto |
| Cencosud acelera la expansión de Don Salva: tienda 12, apunta a 40 | 0 | + | plan de expansión concreto |
| Cencosud inaugura un Santa Isabel en Lautaro | 0 | 0 | apertura rutinaria sin monto |
| Santander declara su optimismo por la reforma al mercado de capitales | 0 | 0 | opinión |
| Gerente de Banco de Chile prevé un positivo 2027 | 0 | 0 | opinión de la propia empresa, sin cifras |
| PriceSmart y Banco de Chile anuncian una alianza | 0 | 0 | sin monto ni efecto en el negocio |
| Corte ordena a Santander restituir $89 millones a un cliente | 0 | x | monto inmaterial para un banco: caso individual |
| Kast recibe a la presidenta de Santander | 0 | x | la empresa aparece de pasada |
| CEO de Copec: "el país requiere el rol de las empresas" | 0 | x | opinión sobre el país |
| Walmart y Copec inauguran la primera hidrolinera para camiones | 0 | 0 | proyecto sin monto: rutina |
| CMPC advierte riesgos por incendios forestales | 0 | − | riesgo operacional concreto para la empresa |
| Sorprenden a dos sujetos robando madera de un predio de CMPC | 0 | x | hecho policial inmaterial |

## Referencias

Hay que verificarlas antes de citarlas en el informe. Están puestas de memoria,
salvo las tres primeras, que se leyeron el 22-11-2026.

- Cortis, K., et al. (2017). SemEval-2017 Task 5: Fine-Grained Sentiment Analysis on Financial Microblogs and News. *SemEval-2017*, 519–535. *(leído)*
- Malo, P., et al. (2014). Good debt or bad debt: Detecting semantic orientations in economic texts. *JASIST*, 65(4). *(dataset card leído)*
- Sinha, A., Kedas, S., Kumar, R. y Malo, P. (2022). SEntFiN 1.0: Entity-aware sentiment analysis for financial news. *JASIST*, 73(9), 1314–1335. *(leído)*
- Andrade, G., Mitchell, M. y Stafford, E. (2001). New evidence and perspectives on mergers. *Journal of Economic Perspectives*, 15(2).
- Asquith, P. y Mullins, D. (1986). Equity issues and offering dilution. *Journal of Financial Economics*, 15.
- Ball, R. y Brown, P. (1968). An empirical evaluation of accounting income numbers. *Journal of Accounting Research*, 6(2).
- Eckbo, B. E. (1986). Valuation effects of corporate debt offerings. *Journal of Financial Economics*, 15.
- Hite, G., Owers, J. y Rogers, R. (1987). The market for interfirm asset sales. *Journal of Financial Economics*, 18.
- Holthausen, R. y Leftwich, R. (1986). The effect of bond rating changes on common stock prices. *Journal of Financial Economics*, 17.
- Ikenberry, D., Lakonishok, J. y Vermaelen, T. (1995). Market underreaction to open market share repurchases. *Journal of Financial Economics*, 39.
- Jain, P. (1985). The effect of voluntary sell-off announcements on shareholder wealth. *Journal of Finance*, 40(1).
- Karpoff, J. y Lott, J. (1993). The reputational penalty firms bear from committing criminal fraud. *Journal of Law and Economics*, 36(2).
- McConnell, J. y Muscarella, C. (1985). Corporate capital expenditure decisions and the market value of the firm. *Journal of Financial Economics*, 14.
- Michaely, R., Thaler, R. y Womack, K. (1995). Price reactions to dividend initiations and omissions. *Journal of Finance*, 50(2).
- Womack, K. (1996). Do brokerage analysts' recommendations have investment value? *Journal of Finance*, 51(1).

## 5. Adiciones v2.1 (22-11-2026)

Salen de los casos dudosos que reportaron los 4 anotadores al etiquetar la
ampliación (9.734 titulares). Fijan lo que ya decidieron, en su mayoría de forma
coincidente.

| Hecho | Clase | Nota |
|---|---|---|
| Venta de acciones por un controlador, un accionista relevante o un ejecutivo | − | simétrico de la compra (+) |
| Oferta secundaria: los accionistas venden en bolsa | − | ídem |
| Número concreto de unidades (aviones, tiendas, MW, m²) en un plan de expansión | + | cuenta como "monto concreto" |
| "Millonaria inversión" sin cifra ni unidades | 0 | |
| Entrada a un índice bursátil (IPSA, MSCI) | + | demanda por indexación |
| Salida de un índice bursátil | − | |
| Despidos masivos | 0 | ajuste de costos o debilidad: ambiguo |
| Recorte del plan de inversión | − | |
| Caída masiva del servicio reportada por el regulador (p. ej., Subtel) | − | operacional |
| Caída del servicio reportada solo por usuarios | x | servicio al consumidor |
| Fin de una huelga o reapertura tras una clausura | + | fin de la paralización |
| Cierre de una sola sucursal o tienda | 0 | simétrico de la apertura rutinaria |
| Cierre de varias tiendas o salida de un negocio | − | |
| Demanda presentada con monto material (no fallada) | − | riesgo concreto |
| Control rutinario de fusiones de la FNE (o de la Comisión Europea) | 0 | trámite, no infracción |
| Investigación de la FNE por una conducta | − | |
| Multa a un director o ejecutivo (no a la empresa) | 0 | |
| Competidor que amenaza el negocio ("X pone en riesgo a Y") | − | |
| Utilidad sube, pero cae el negocio o el ingreso | + | manda la utilidad |
| Utilidad cae, pero mejora la liquidez o la deuda | − | manda la utilidad |

**Multas y sanciones del regulador sectorial (CMF, SMA, SEC, SISS, Subtel):**

- Son − salvo que el titular dé un monto claramente inmaterial para la empresa;
  en ese caso, 0.
- Si no hay monto, es −.
- La misma noticia contada con y sin monto puede quedar con clases distintas.
  Es una limitación conocida del etiquetado por titular.

**Entidades del mismo grupo:**

- Una filial de la empresa cotizada es relevante: Entel Perú, Bci Perú, City
  National Bank de Bci, Cencosud Scotiabank.
- Una empresa hermana o matriz extranjera que no consolida en la cotizada no es
  relevante: Itaú Unibanco, Santander Argentina, Engie Perú, Entel Bolivia
  (estatal).

**Homónimos conocidos:**

- Salfa S.A., la automotora, no es SalfaCorp.
- "Oro blanco" como litio o joyas no es la Sociedad Oro Blanco / Pampa.
- El parque eólico Parque Arauco (La Rioja) no es la empresa.
- CCU de la BUAP, de la UNAM o de Capecoast no es CCU.
- Huachipato como club no es CAP.
- BCI como interfaz cerebro-computador no es el banco.
