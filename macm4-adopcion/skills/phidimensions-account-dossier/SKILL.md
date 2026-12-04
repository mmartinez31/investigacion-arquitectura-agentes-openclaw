---
name: "phidimensions-account-dossier"
description: "Generar dossiers de cuenta PhiDimensions: estructura de 10 secciones, metodologia de investigacion, captura de contactos Apollo/Lusha, build JSON a docx y QA."
---

# Dossier de cuenta PhiDimensions

Investigar UNA cuenta (empresa, prospecto o cliente de consultoria MuleSoft / integracion de PhiDimensions) y producir un dossier .docx con toda la informacion que la ejecutiva de cuenta necesita para dar seguimiento: a quien contactar, por que canal, con que mensaje, y con datos verificables y trazables.

## Cuando usar este skill

Cuando se pida un dossier (o varios) de una o mas cuentas: investigar la empresa, su situacion financiera, estatus MuleSoft, stack, partner detras, mapa de decisores de tecnologia con sus datos de contacto, y plan de acercamiento. Un dossier por compania.

## Salida y definicion de "terminado"

Un .docx por cuenta, con las 10 secciones completas y, en la seccion 8, al menos el decisor principal con email y/o telefono verificado mas su LinkedIn. No se deja nada "por identificar" sin haberlo intentado con las herramientas disponibles. Nada se envia a ningun contacto sin aprobacion de Miguel.

## Herramientas y skills requeridos

- **Navegador con sesion del usuario** (browser, profile=user): LinkedIn logueado + Recruiter, Apollo logueado, Lusha (extension). Es obligatorio: la captura de contactos y la triangulacion de partner dependen de estas sesiones.
- **web_search / web_fetch**: datos corporativos y financieros (razon social, grupo, ingresos/primas, calificacion, dominio de correo) verificados con fuentes primarias (sitio oficial, Superfinanciera, informes anuales, prensa seria).
- **python-docx** (build del .docx) ya instalado.
- **Regla dura de oversight**: el trabajo de browser con clicks (LinkedIn/Apollo/Lusha) se hace en la sesion principal, en la ventana que el usuario mira, narrando cada paso. Nunca delegarlo a un subagente; si se delega, notificar avance cada <=1 minuto. Stop del usuario = alto total.

## Insumos a minar antes de empezar (mucho ya esta investigado)

En `/Users/sssllc/phidimensions_ventas/inteligencia-de-clientes/`:
- `REPORTE-MuleSoft-Colombia.md` y `REPORTE-VENTAS-MuleSoft-Colombia.md` (estatus MuleSoft, engagement de AE, triangulacion).
- `ICP-empresas-con-presupuesto.md` (perfil y valor de la cuenta).
- `CONTACTOS-MuleSoft-Colombia.md` (decisores tecnicos ya identificados + grado de conexion).
- `PLAN-DE-ENTRADA-cuentas.md`.
- `metodologia-investigacion.md` (metodo completo de perfiles, contacto y triangulacion: leerlo).

## Estructura del dossier (10 secciones obligatorias)

1. **Resumen ejecutivo**: 2-4 frases + bullets. Quien es la cuenta, por que es prospecto, gancho tecnico, decisor principal identificado, partner (si lo hay). Sin frases pendientes tipo "por identificar" si se pudo cerrar.
2. **Identificacion y datos corporativos**: razon social, grupo/respaldo, industria, domicilio, dominio de correo (verificado), perfil ICP.
3. **Situacion financiera y senales de presupuesto**: tabla Dato/Valor/Fuente/Confianza (ingresos, utilidad, activos, inversion en tecnologia, afiliados/clientes).
4. **Estatus MuleSoft**: Clasificacion (usuaria | sin MuleSoft prospecto | reactivacion), Evidencia, Engagement comercial MuleSoft, Partner.
5. **Stack tecnologico**: intro + tabla Capa/Tecnologia/Senal o evidencia/Confianza. Distinguir hecho de inferencia.
6. **Triangulacion de partner**: bullets con el resultado (partner + comercial del partner con URL, o "sin partner detectable" con la evidencia revisada).
7. **Mapa de ejecutivos de tecnologia**: tabla Persona/Rol/Grado/LinkedIn + un bloque por persona (rol, verificacion, por que importa, actividad LinkedIn, contacto). Clasificar: decisor ejecutivo (CIO/Director), decisor tecnico (arquitecto), influenciador (dev/ingeniero), patrocinador.
8. **Puntos de contacto por persona**: tabla Persona/Email/Telefono/Canal verificado/Estado. Aqui van los datos reales capturados (ver "Captura de contactos"). Email es prioridad; telefono secundario.
9. **Plan de acercamiento sugerido**: mensaje central, punto de entrada ejecutivo y tecnico, angulo (usuaria vs prospecto), activo de credibilidad (Miguel es MuleSoft Ambassador, Hall of Fame). Cierra con "Nada se envia a ningun contacto sin aprobacion de Miguel".
10. **Fuentes y trazabilidad**: como se obtuvo y verifico cada bloque, con fuente, fecha y confianza, redactado para que la ejecutiva pueda comprobarlo.

## Metodologia (procedimiento por cuenta, sin dejar nada abierto)

1. **Datos corporativos y financieros**: web_search/web_fetch verificados con fuente primaria; marcar confianza.
2. **Estatus MuleSoft y stack**: de los reportes + inferencia marcada de perfiles/vacantes.
3. **Organigrama de TI**: LinkedIn People por empresa actual + keywords (CIO, Director de Tecnologia, Arquitectura, Integracion, Plataformas, Data, IA). Si la empresa no expone el decisor por keyword, entrar por la **pestana de empleados de la empresa** (`/company/<slug>/people/?keywords=...`); es la via fiable. Confirmar empleador actual (no homonimos, no consultores del partner).
4. **Perfil por persona**: identificacion, trayectoria, foco tecnico, actividad LinkedIn, rol en la decision, ganchos.
5. **Capturar contactos** (ver seccion siguiente).
6. **Triangulacion de partner** (ver seccion siguiente). Cerrarla.
7. **Plan de entrada**: a quien contactar primero, por que canal, con que gancho (timing + foco tecnico).

## Captura de contactos (metodo validado, sin screenshots)

El email/telefono se captura por persona en Apollo (y se cruza con Lusha cuando aplica). Apollo ignora el clic sintetico de JS; hay que usar clic real por coordenadas. Flujo que funciona:

1. Navegar la pestana de Apollo a `https://app.apollo.io/#/people?qKeywords=<Nombre>%20<Empresa>`. Usar nombre + empresa; si da 0 resultados probar variantes (sin segundo apellido, con el dominio corto). Universidades y algunas cajas tienen baja cobertura en Apollo.
2. **Agrandar el viewport a 1280x1100** (act resize). Con ventana corta, la unica fila queda tapada por el header y el footer y el clic falla.
3. Por DOM: localizar la hoja con texto exacto "Acceder a correo electronico" (o "Solicitar numero de telefono" / "Acceder a movil" para telefono), subir al ancestro con `cursor:pointer`, sacar `getBoundingClientRect`, y verificar con `elementFromPoint` que el centro esta encima (hit:true, no tapado por header/footer ni tooltip).
4. `clickCoords` en el centro del boton. Esperar 4-5 s. Leer el email/telefono del DOM (regex sobre el texto de la fila). Cada reveal gasta 1 credito (hay miles disponibles; la calidad del dato vale mas que el credito).
5. **Cruce y confianza**: marcar Verificado si Apollo y Lusha coinciden (o la fuente lo da verificado), Probable si solo una fuente lo tiene. Anotar siempre fuente + fecha + estado. Apollo marca calidad del email (Bueno / Justo): registrar la calidad. Si el telefono de Apollo es de otro pais (p.ej. +1 para alguien en Colombia), marcarlo "por verificar", no como telefono local.
6. **Nunca inventar** email ni telefono. Si no hay match verificable, dejar el formato corporativo claramente etiquetado "(inferido, pendiente de verificar)" y estado pendiente; no presentarlo como dato real.

Notas tecnicas del browser tool: en `act` el `targetId` del request debe coincidir con el de la accion; usar el targetId crudo (p.ej. "1"). El screenshot del browser puede fallar en este entorno (no retorna imagen), por eso todo el flujo es por DOM, no por captura.

## Triangulacion de partner (metodo del grafo)

El partner se confirma cuando un **lider tecnico del cliente** esta conectado a la vez con (a) un **AE/SE de MuleSoft Colombia** (roster en los reportes) y (b) el **comercial / account manager de un partner** (NO el consultor de delivery; el nodo que prueba es el comercial). Ejecutar: abrir el perfil del lider tecnico, revisar conexiones filtrando por MuleSoft / nombre del partner; corroborar con Recruiter por par (skill=MuleSoft + empresa actual=<Partner> + keyword=<Cliente>). Cerrar nombrando partner + comercial con URL, o declarar "sin partner detectable" con la evidencia. Metodo secundario (debil): experiencia de consultores MuleSoft del partner que nombren al cliente, marcado Probable. No usar la skill MuleSoft de un empleado como prueba de compra; manda el ground truth de Miguel.

## Reglas de escritura (obligatorias)

- Nunca em dash. Usar dos puntos, coma, parentesis o dos frases.
- Profesional, directo, al grano. Sin relleno, sin meta-comentarios, sin lenguaje de folleto ni contraste retorico "X, no Y" ni coloquialismos.
- Orden cronologico cuando haya secuencia (fases, antes/durante/despues).
- Cada dato relevante (financiero, stack, MuleSoft, partner, contacto) lleva FUENTE + CONFIANZA (Confirmado/Verificado, Probable, Inferido, Sin confirmar). Distinguir hecho de inferencia.
- El build (`build_from_json.py`) ya saneja em/en dash con `S()`, pero igual escribir limpio en el JSON.

## Pipeline de generacion (JSON a docx)

El dossier se escribe como JSON y un script lo convierte a .docx con el layout aprobado.

1. Escribir `/Users/sssllc/phidimensions_ventas/inteligencia-de-clientes/cuentas-2026-06/_build/json/<slug>.json` siguiendo el esquema (ver `templates/dossier.schema.json` de este skill y los JSON ya aprobados como ejemplo).
2. Generar: `cd .../_build && python3 build_from_json.py` (regenera todos los .docx desde sus JSON; el JSON trae `cartera` y `archivo` que definen la ruta de salida).
3. Para parchar contactos sin reescribir todo el JSON: `patch_contact.py <slug> <subcadena_nombre> <email> <telefono> <estado>` y luego rebuild.
4. Para una carpeta de cuentas nueva, replicar `_build/` (build_from_json.py + json/ + patch_contact.py) en la carpeta del proyecto activo y ajustar la constante BASE.

## Validacion (QA antes de entregar)

Correr el chequeo de `scripts/validar_dossiers.py` (o equivalente) sobre los .docx generados y confirmar, por cuenta:
- Las 10 secciones presentes.
- Seccion 7 con al menos 1 persona y su LinkedIn.
- Seccion 8 con el decisor principal y un dato de contacto real (email y/o telefono), no solo "pendiente".
- Que el decisor que encabeza la seccion 8 sea el contactable (si el primero quedo sin dato y hay un secundario con contacto, capturar el primero o reordenar).
- Sin "por identificar" / "por capturar" en contactos si se pudo cerrar.
- Ojo con la deteccion de tablas: el header es "Telefono" o "Telefono" con tilde segun el build; el chequeo debe tolerar la tilde.

Llevar una tabla de seguimiento `EMAILS-CAPTURADOS.md` con Cuenta/Persona/Rol/LinkedIn/Email/Telefono/Fuente y un resumen de cobertura (con email, solo telefono, sin match).

## Esquema JSON (claves obligatorias)

Ver `templates/dossier.schema.json`. Resumen de claves: `cartera`, `archivo`, `nombre`, `subtitulo`, `meta`, `resumen`, `resumen_bullets[]`, `corp[][2]`, `fin[][4]`, `mulesoft[][2]`, `stack_intro`, `stack[][4]`, `triangulacion[]`, `exec_table[][4]` (Persona/Rol/Grado/LinkedIn), `exec_detalle[]{titulo,bullets[]}`, `contacto_intro`, `contactos[][5]` (Persona/Email/Telefono/Canal/Estado), `plan[]`, `fuentes[]`.

## Referencias

- Metodologia completa: `/Users/sssllc/phidimensions_ventas/inteligencia-de-clientes/metodologia-investigacion.md`.
- Brief de construccion: `.../cuentas-2026-06/_build/SUBAGENT-BRIEF.md`.
- Ejemplos aprobados (molde): los JSON en `.../cuentas-2026-06/_build/json/` y los .docx en `mariagabriela/` y `sara/`.
- Memorias relacionadas: trazabilidad y calidad en inteligencia; atribucion de partner MuleSoft; no subagentes para browser con clicks; verificar con fuentes primarias.
