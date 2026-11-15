# Business Impact Analysis

Módulo para Odoo Community 19 que extiende `grcbit_base` sin modificar sus
archivos. Requiere que sus dependencias estén disponibles en la ruta de
addons. Para instalarlo, actualice la lista de aplicaciones e instale
**GRCBIT Business Impact Analysis**; para una versión ya instalada, actualice
el módulo desde Aplicaciones o con `-u grcbit_bia`.

## Configuración y acceso

Asigne a cada usuario el rol BIA correspondiente: lector, analista, aprobador
o gerente. El analista prepara análisis y acciones; el aprobador revisa y
aprueba; el gerente reúne ambos permisos y configura las categorías y los
niveles de impacto. Los registros BIA están limitados a las compañías
permitidas al usuario. Los participantes y responsables se seleccionan del
catálogo de empleados.

Configure las categorías y niveles de impacto en el menú Business Impact
Analysis. Los niveles marcados como inaceptables se utilizan para sugerir los
objetivos de recuperación; las sugerencias deben revisarse antes de aplicarlas.

## Flujo

1. Cree un análisis desde el menú BIA o desde un proceso. Complete alcance,
   responsables, escenarios, horizontes, impactos, RTO, MTPD y MBCO.
2. Registre períodos críticos, procedimientos alternos, recursos, dependencias,
   activos IT, datos, terceros y acciones según corresponda. Guarde el análisis,
   los escenarios y horizontes antes de seleccionarlos en las evaluaciones.
3. Envíe el análisis a revisión y apruébelo. Se exige al menos una evaluación
   para cada combinación de escenario y horizonte. Los detalles dejan de
   ser editables una vez enviado; las acciones pueden actualizarse desde el
   menú **Improvement Actions**.
4. El gerente puede crear una nueva versión de un análisis aprobado, vencido
   o sustituido. El análisis aprobado vigente se conserva hasta que se apruebe
   la nueva versión. El historial registra los cambios de estado.

El proceso programado avisa de las revisiones próximas cuando el analista o
responsable tiene un usuario asociado, y marca vencidos los análisis cuya
fecha de revisión ya pasó. El reporte imprimible resume el alcance, los
objetivos de continuidad y las evaluaciones de impacto.
