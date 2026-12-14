#!/usr/bin/env bash
# Exporta los datos de la base (contenedor proto-db-carga, o el que indique CONTENEDOR) a db/datos.sql.gz.
# Se excluyen plan, widget y referencia porque ya los inserta schema.sql; sus ajustes van al final.
set -e
cd "$(dirname "$0")/.."
C=${CONTENEDOR:-proto-db-carga}
{ docker exec "$C" pg_dump -U plataforma -d plataforma --data-only --no-owner \
    --exclude-table-data=plan --exclude-table-data=widget --exclude-table-data=referencia
  echo "UPDATE public.referencia SET nombre = 'ETF MSCI IPSA', fuente = 'Yahoo Finanzas (ETF, aprox. del índice)' WHERE codigo = 'IPSA';"
  echo "UPDATE public.referencia SET nombre = 'USD/CLP', fuente = 'Yahoo Finanzas' WHERE codigo = 'USDCLP';"
  echo "UPDATE public.referencia SET fuente = 'Yahoo Finanzas' WHERE codigo IN ('SP500', 'COBRE', 'NASDAQ', 'DOWJONES', 'BOVESPA', 'EURCLP', 'ORO', 'BRENT');"
  echo "UPDATE public.referencia SET fuente = 'mindicador.cl (Banco Central y CMF)' WHERE codigo IN ('UF', 'IPC', 'TPM');"
  # estado inicial de la demostración, aunque la base local se haya usado: 6 activos seguidos y disposición por defecto
  echo "DELETE FROM public.disposicion_pantalla;"
  echo "DELETE FROM public.seguimiento WHERE usuario_id = (SELECT id FROM public.usuario WHERE correo = 'demo@ejemplo.cl');"
  echo "INSERT INTO public.seguimiento (usuario_id, activo_id, desde) SELECT u.id, a.id, now() - make_interval(mins => (10 - k)::int) FROM public.usuario u, unnest(ARRAY['SQM-B','FALABELLA','LTM','COPEC','CHILE','CENCOSUD']) WITH ORDINALITY AS s(sim, k) JOIN public.activo a ON a.simbolo = s.sim WHERE u.correo = 'demo@ejemplo.cl';"
} | gzip -9 > db/datos.sql.gz
ls -la db/datos.sql.gz
