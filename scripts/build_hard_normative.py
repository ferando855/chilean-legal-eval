"""Build a 36-case strict-normative challenge split (3 per class across all 12 classes).

Each filing uses a neutral suma and terse realistic Chilean courtroom prose that relies on
knowing the exact content of specific CC / CPC / COT articles (without naming the class in prose).
Every gold_article UID is verified against data/codes/corpus_articles.jsonl.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import yaml

HARD_CASES: list[dict] = [
    # 1. demanda_declarativa (3)
    {
        "id": "H01-01", "split": "hard", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680", "CC:2515"], "confusion_pair": "cpc680_n7_vs_demanda_ejecutiva",
        "text": (
            "EN LO PRINCIPAL: Presentación judicial. OTROSÍ: Acompaña instrumento.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Andrés Salas Pino, abogado, por Cooperativa del Sur, a US. digo: Habiendo transcurrido cuatro años desde "
            "el vencimiento del documento de crédito suscrito por don Héctor Tapia por $14.000.000, deduzco formalmente "
            "la acción contemplada en el artículo 680 N° 7 del CPC en relación con el artículo 2515 inciso 2° del CC.\n"
            "POR TANTO, ruego a US. dar curso progresivo a esta presentación y citar a audiencia conforme a derecho."
        ),
    },
    {
        "id": "H01-02", "split": "hard", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "ordinaria",
        "gold_articles": ["CC:1682", "CC:1683", "CPC:254"], "confusion_pair": "cc1683_vs_incidente_nulidad",
        "text": (
            "EN LO PRINCIPAL: Solicita declaración legal respecto de escritura pública. OTROSÍ: Documentos.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Marcela Vega Toro, por sí, domiciliada en calle Condell N° 810, a US. digo: Concurriendo el presupuesto "
            "del artículo 1682 del Código Civil respecto de la convención otorgada por don Luis Araya, ejerzo la "
            "legitimación que me confiere el artículo 1683 del mismo cuerpo legal, cumpliendo las menciones del artículo "
            "254 del CPC contra el adquirente individualizado.\n"
            "POR TANTO, ruego a US. tener por deducida esta acción y acogerla en definitiva con costas."
        ),
    },
    {
        "id": "H01-03", "split": "hard", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680", "CC:945"], "confusion_pair": "cpc680_n9_vs_precautoria",
        "text": (
            "EN LO PRINCIPAL: Solicita orden judicial respecto de obra en predio colindante. OTROSÍ: Plano.\n\n"
            "S.J.L. EN LO CIVIL DE OVALLE\n\n"
            "Claudia Pizarro Cortés, agricultora, a US. digo: El propietario del predio vecino realizó excavaciones que "
            "merman mi suministro de agua sin beneficio propio. Invoco expresamente la vía del artículo 680 N° 9 del CPC "
            "en relación con el artículo 945 del Código Civil.\n"
            "POR TANTO, ruego a US. citar a comparendo y acoger lo pedido en sentencia definitiva."
        ),
    },
    # 2. demanda_ejecutiva (3)
    {
        "id": "H02-01", "split": "hard", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437"], "confusion_pair": "cpc434_n2_vs_gestion_preparatoria",
        "text": (
            "EN LO PRINCIPAL: Inicia procedimiento por saldo impago. OTROSÍ: Acompaña copia autorizada.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Felipe Morales Reyes, abogado, por Inversiones Biobío SpA, a US. digo: Constando una deuda líquida y "
            "actualmente exigible de $22.000.000 en el instrumento comprendido en el numeral 2° del artículo 434 del CPC, "
            "ocurro conforme al artículo 437 del mismo Código en contra de Constructora Maule Ltda.\n"
            "POR TANTO, ruego a US. despachar el mandamiento que en derecho corresponde con costas."
        ),
    },
    {
        "id": "H02-02", "split": "hard", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "hacer_no_hacer",
        "gold_articles": ["CPC:530", "CPC:532"], "confusion_pair": "cpc530_532_vs_demanda_ordinaria",
        "text": (
            "EN LO PRINCIPAL: Solicita suscripción forzada de instrumento. OTROSÍ: Copia autorizada.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Daniela Otero Ruiz, abogada, por Inmobiliaria Norte SpA, a US. digo: Habiendo incumplido la contraparte "
            "la prestación determinada que consta en escritura pública exigible, invoco los artículos 530 y 532 del CPC "
            "a fin de que el tribunal proceda en los términos allí previstos si el obligado no suscribe dentro de plazo.\n"
            "POR TANTO, ruego a US. dar curso conforme al artículo 532 del CPC."
        ),
    },
    {
        "id": "H02-03", "split": "hard", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "hacer_no_hacer",
        "gold_articles": ["CPC:530", "CPC:544"], "confusion_pair": "cpc544_vs_precautoria",
        "text": (
            "EN LO PRINCIPAL: Solicita aplicación de apremio por contravención a obligación pactada. OTROSÍ: Escritura.\n\n"
            "S.J.L. EN LO CIVIL DE VIÑA DEL MAR\n\n"
            "Rodrigo Silva Peña, abogado, por don Carlos Araya, a US. digo: Habiéndose ejecutado por el obligado una "
            "obra expresamente prohibida en escritura pública cuya destrucción es factible, ocurro al tenor del artículo "
            "544 en relación con el artículo 530 del CPC.\n"
            "POR TANTO, ruego a US. despachar el mandamiento correspondiente conforme al artículo 544 del CPC."
        ),
    },
    # 3. gestion_preparatoria (3)
    {
        "id": "H03-01", "split": "hard", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "reconocer_firma_confesar_deuda",
        "gold_articles": ["CPC:435", "CPC:436"], "confusion_pair": "cpc435_vs_cpc273_n5",
        "text": (
            "EN LO PRINCIPAL: Solicita audiencia previa de citación personal. OTROSÍ: Acompaña instrumento privado.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Tomás Herrera Lagos, abogado, por Proveedora Central SpA, a US. digo: Careciendo de instrumento suficiente, "
            "solicito a US. ordenar la diligencia regulada en los artículos 435 y 436 del Código de Procedimiento Civil "
            "respecto de don Patricio Muñoz Vera por la suma de $9.500.000.\n"
            "POR TANTO, ruego a US. fijar día y hora bajo el apercibimiento del artículo 435 del CPC."
        ),
    },
    {
        "id": "H03-02", "split": "hard", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CC:1377"], "confusion_pair": "cc1377_vs_demanda_ejecutiva",
        "text": (
            "EN LO PRINCIPAL: Solicita trámite previo de notificación judicial. OTROSÍ: Acompaña escritura y certificado.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Sofía Castro Vera, abogada, por Banco Regional, a US. digo: Habiendo fallecido el obligado antes de "
            "iniciarse procedimiento compulsivo, vengo en dar estricto cumplimiento al artículo 1377 del Código Civil "
            "respecto de los sucesores individualizados en el cuerpo de esta presentación.\n"
            "POR TANTO, ruego a US. ordenar practicar la diligencia del artículo 1377 del CC."
        ),
    },
    {
        "id": "H03-03", "split": "hard", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CPC:438", "CPC:439"], "confusion_pair": "cpc438_vs_peritaje_cpc281",
        "text": (
            "EN LO PRINCIPAL: Solicita designación de perito sin audiencia previa. OTROSÍ: Acompaña copia autorizada.\n\n"
            "S.J.L. EN LO CIVIL DE TALCA\n\n"
            "Esteban Araya Soto, abogado, por Agrícola del Maule S.A., a US. digo: No existiendo en poder del deudor "
            "la especie debida según escritura pública vencida, solicito practicar la diligencia previa de los artículos "
            "438 N° 2 y 439 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. proceder conforme al artículo 438 del CPC."
        ),
    },
    # 4. medida_prejudicial_o_precautoria (3)
    {
        "id": "H04-01", "split": "hard", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_preparatoria",
        "gold_articles": ["CPC:273", "CPC:287"], "confusion_pair": "cpc273_n5_vs_cpc435",
        "text": (
            "EN LO PRINCIPAL: Solicita audiencia previa de reconocimiento de firma. OTROSÍ: Señala futura acción.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Catalina Muñoz Ríos, abogada, por Consultora Sur SpA, a US. digo: Cumpliendo la carga del artículo 287 "
            "del CPC, solicito decretar la diligencia prevista en el numeral 5° del artículo 273 del Código de "
            "Procedimiento Civil respecto del instrumento privado suscrito por don Marcos León.\n"
            "POR TANTO, ruego a US. decretar en todo caso la actuación solicitada conforme al artículo 273 N° 5 del CPC."
        ),
    },
    {
        "id": "H04-02", "split": "hard", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_probatoria",
        "gold_articles": ["CPC:284"], "confusion_pair": "cpc284_vs_cpc435",
        "text": (
            "EN LO PRINCIPAL: Solicita citación previa de urgencia a absolver posiciones. OTROSÍ: Antecedentes.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Ignacio Oyarzo Peña, abogado, por Comercial Pacífico Ltda., a US. digo: Existiendo motivo fundado para "
            "temer el pronto alejamiento del territorio nacional del futuro demandado, ocurro al tenor estricto del "
            "artículo 284 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. acceder a la solicitud del artículo 284 del CPC bajo apercibimiento legal."
        ),
    },
    {
        "id": "H04-03", "split": "hard", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "precautoria",
        "gold_articles": ["CPC:279", "CPC:290"], "confusion_pair": "cpc279_290_vs_embargo",
        "text": (
            "EN LO PRINCIPAL: Solicita aseguramiento patrimonial previo con caución. OTROSÍ: Comprobantes.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Lorena Soto Bravo, abogada, por Distribuidora Araucanía SpA, a US. digo: Concurriendo motivos graves y "
            "calificados y ofreciendo fianza suficiente para responder de perjuicios, solicito decretar la medida del "
            "artículo 290 N° 4 en los términos del artículo 279 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. acoger la petición conforme a los artículos 279 y 290 del CPC."
        ),
    },
    # 5. contestacion_defensa_fondo (3)
    {
        "id": "H05-01", "split": "hard", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "excepcion_anomala",
        "gold_articles": ["CPC:310", "CC:2515"], "confusion_pair": "cpc310_vs_cpc464_n17",
        "text": (
            "EN LO PRINCIPAL: Opone excepción en estado actual de la causa. OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Pablo Reyes Silva, abogado, por la parte demandada en autos Rol C-4119-2024, a US. digo: No habiéndose "
            "dictado todavía citación para oír sentencia, hago uso de la facultad conferida en el artículo 310 del "
            "Código de Procedimiento Civil, alegando la extinción contemplada en el artículo 2515 del Código Civil.\n"
            "POR TANTO, ruego a US. tenerla por opuesta en conformidad al artículo 310 del CPC."
        ),
    },
    {
        "id": "H05-02", "split": "hard", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:309", "CC:1552"], "confusion_pair": "cpc309_vs_cpc303",
        "text": (
            "EN LO PRINCIPAL: Evacua trámite de rigor y formula defensa. OTROSÍ: Documentos.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Verónica Campos Vera, abogada, por Constructora Sur S.A., en causa Rol C-2904-2024, a US. digo: "
            "Dando cumplimiento íntegro a los numerales del artículo 309 del Código de Procedimiento Civil, solicito "
            "el rechazo de la acción invocando la regla del artículo 1552 del Código Civil.\n"
            "POR TANTO, ruego a US. tener por evacuada esta presentación conforme al artículo 309 del CPC."
        ),
    },
    {
        "id": "H05-03", "split": "hard", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "excepcion_anomala",
        "gold_articles": ["CPC:310", "CC:1568"], "confusion_pair": "cpc310_pago_vs_cpc464_n9",
        "text": (
            "EN LO PRINCIPAL: Hace valer antecedente escrito extintivo en segunda instancia. OTROSÍ: Acompaña recibo.\n\n"
            "ILTMA. CORTE DE APELACIONES DE VALPARAÍSO\n\n"
            "Nicolás Morales Díaz, abogado, por la demandada en causa Rol Corte 1904-2024, a US. Iltma. digo: "
            "Antes de la vista de la causa y al tenor expreso del artículo 310 del CPC en relación con el artículo "
            "1568 del Código Civil, opongo la defensa fundada en el instrumento escrito que se acompaña.\n"
            "POR TANTO, ruego a US. Iltma. acoger esta alegación del artículo 310 del CPC."
        ),
    },
    # 6. excepcion_dilatoria (3)
    {
        "id": "H06-01", "split": "hard", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "ineptitud_libelo",
        "gold_articles": ["CPC:303", "CPC:305"], "confusion_pair": "cpc303_n4_vs_cpc464_n4",
        "text": (
            "EN LO PRINCIPAL: Opone excepción legal previa. OTROSÍ: Suspensión.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Sebastián Lagos Pérez, abogado, por la demandada en autos Rol C-7120-2024, a US. digo: Dentro del plazo "
            "del artículo 305 del CPC, deduzco la causal del numeral 4° del artículo 303 del Código de Procedimiento "
            "Civil respecto del libelo notificado a mi parte.\n"
            "POR TANTO, ruego a US. acoger esta presentación conforme al artículo 303 N° 4 del CPC con costas."
        ),
    },
    {
        "id": "H06-02", "split": "hard", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303", "CPC:304"], "confusion_pair": "cpc304_mixta_vs_cpc310",
        "text": (
            "EN LO PRINCIPAL: Deduce defensa de previo y especial pronunciamiento. OTROSÍ: Acompaña escritura.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Camila Vera Rojas, abogada, por Servicios Mineros Ltda., en causa Rol C-1901-2024, a US. digo: "
            "Antes de entrar a discutir el fondo, hago uso de la facultad especial prevista en el artículo 304 en "
            "relación con el artículo 303 del Código de Procedimiento Civil respecto de la transacción ya celebrada.\n"
            "POR TANTO, ruego a US. tramitar y fallar esta oposición conforme al artículo 304 del CPC."
        ),
    },
    {
        "id": "H06-03", "split": "hard", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303", "CC:2357"], "confusion_pair": "cpc303_n5_vs_cpc464_n5",
        "text": (
            "EN LO PRINCIPAL: Opone objeción previa del artículo 303 N° 5 del CPC. OTROSÍ: Individualiza bienes.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Diego Fuentes Araya, abogado, por don Julio Morales en autos Rol C-2140-2024, a US. digo: En tiempo y "
            "forma previos a la contestación, invoco el numeral 5° del artículo 303 del CPC en armonía con el artículo "
            "2357 del Código Civil.\n"
            "POR TANTO, ruego a US. acoger esta excepción conforme al artículo 303 N° 5 del CPC."
        ),
    },
    # 7. oposicion_excepciones_ejecutivo (3)
    {
        "id": "H07-01", "split": "hard", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": "cpc464_n4_vs_cpc303_n4",
        "text": (
            "EN LO PRINCIPAL: Opone excepción legal del numeral 4°. OTROSÍ: Señala medios probatorios.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Paula Ortiz Morales, abogada, por Comercial Andes Ltda., en autos Rol C-8820-2024, a US. digo: Dentro de "
            "plazo legal y cumpliendo la carga del artículo 465 del CPC, deduzco la causal del número 4° del artículo "
            "464 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. declararla admisible y acogerla conforme al artículo 464 N° 4 del CPC."
        ),
    },
    {
        "id": "H07-02", "split": "hard", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "falta_requisitos_titulo",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": "cpc464_n7_vs_contestacion",
        "text": (
            "EN LO PRINCIPAL: Formula defensa conforme al artículo 464 N° 7 del CPC. OTROSÍ: Ofrece prueba.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Cristóbal Reyes Peña, abogado, por Agrícola Cautín SpA, en causa Rol C-3108-2024, a US. digo: Dentro del "
            "término fatal aplicable tras el requerimiento, opongo la causal contemplada en el numeral 7° del artículo "
            "464 del CPC, ofreciendo en el otrosí la prueba del artículo 465.\n"
            "POR TANTO, ruego a US. acoger esta presentación y absolver a mi representada con costas."
        ),
    },
    {
        "id": "H07-03", "split": "hard", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "prescripcion_ejecutiva",
        "gold_articles": ["CPC:464", "CC:2515"], "confusion_pair": "cpc464_n17_vs_cpc310",
        "text": (
            "EN LO PRINCIPAL: Opone defensa del numeral 17°. OTROSÍ: Prueba documental.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Javier Morales Castro, abogado, por don Luis Paredes, en causa Rol C-1705-2024, a US. digo: Ocurro dentro "
            "de plazo legal invocando expresamente el artículo 464 N° 17 del Código de Procedimiento Civil en relación "
            "con el artículo 2515 del Código Civil.\n"
            "POR TANTO, ruego a US. declarar admisible y acoger la causal del artículo 464 N° 17 del CPC."
        ),
    },
    # 8. incidente_nulidad_procesal (3)
    {
        "id": "H08-01", "split": "hard", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:79", "CPC:83"], "confusion_pair": "cpc79_vs_reposicion_vs_abandono",
        "text": (
            "EN LO PRINCIPAL: Solicita rescisión de lo actuado en rebeldía. OTROSÍ: Certificado médico.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Fernanda Salas Vera, abogada, por la demandada en causa Rol C-5210-2024, a US. digo: Habiendo cesado hace "
            "dos días el impedimento insuperable acreditado en el otrosí, ocurro dentro de tercero día ejerciendo el "
            "derecho consagrado en el artículo 79 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. tramitar y acoger esta solicitud conforme al artículo 79 del CPC."
        ),
    },
    {
        "id": "H08-02", "split": "hard", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "falta_emplazamiento",
        "gold_articles": ["CPC:80"], "confusion_pair": "cpc80_vs_cc1684_rescision",
        "text": (
            "EN LO PRINCIPAL: Pide rescisión al tenor del artículo 80 del CPC. OTROSÍ: Certificado de residencia.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Rodrigo Pino Tapia, abogado, por don Sergio Muñoz en autos Rol C-3199-2023, a US. digo: Habiendo tenido "
            "noticia de este juicio recién hace tres días y no habiendo llegado jamás las copias a poder de mi "
            "representado por hecho no imputable, ejerzo la vía del artículo 80 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. acoger esta presentación conforme al artículo 80 del CPC."
        ),
    },
    {
        "id": "H08-03", "split": "hard", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:84"], "confusion_pair": "cpc83_vs_casacion_forma",
        "text": (
            "EN LO PRINCIPAL: Solicita invalidación de actuación judicial. OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Bárbara Araya Soto, abogada, por la parte demandada en autos Rol C-2809-2024, a US. digo: Dentro de quinto "
            "día desde que apareció en el proceso el vicio que causa perjuicio irreparable a mi parte, deduzco la "
            "incidencia regulada en los artículos 83 y 84 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. dar traslado y acoger la solicitud del artículo 83 del CPC."
        ),
    },
    # 9. incidente_termino_anormal (3)
    {
        "id": "H09-01", "split": "hard", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:152", "CPC:154"], "confusion_pair": "cpc152_vs_prescripcion",
        "text": (
            "EN LO PRINCIPAL: Solicita declaración legal por inactividad procesal. OTROSÍ: Certificación.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Gonzalo Muñoz Vera, abogado, por la demandada en causa Rol C-4112-2023, a US. digo: Habiendo transcurrido "
            "el plazo legal desde la última resolución recaída en gestión útil sin existir sentencia ejecutoriada, "
            "promuevo la solicitud regulada en los artículos 152 y 154 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. dar traslado y acoger lo pedido conforme al artículo 152 del CPC."
        ),
    },
    {
        "id": "H09-02", "split": "hard", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "desistimiento_demanda",
        "gold_articles": ["CPC:148", "CPC:150"], "confusion_pair": "cpc148_vs_cpc152",
        "text": (
            "EN LO PRINCIPAL: Presentación conforme al artículo 148 del CPC. OTROSÍ: Acredita facultad especial.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Valentina Lagos Silva, abogada, por la actora en causa Rol C-1920-2024, a US. digo: Ya notificada la "
            "demanda a la contraparte, vengo en ejercer formalmente la prerrogativa de los artículos 148, 149 y 150 "
            "del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. tramitar esta presentación conforme al artículo 148 del CPC."
        ),
    },
    {
        "id": "H09-03", "split": "hard", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "desistimiento_demanda",
        "gold_articles": ["CPC:151"], "confusion_pair": "cpc151_reconvencion_vs_contestacion",
        "text": (
            "EN LO PRINCIPAL: Presentación al tenor del artículo 151 del CPC. OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Esteban Contreras Morales, abogado, por la demandada y actora reconvencional en autos Rol C-1330-2024, "
            "con poder suficiente, a US. digo: Vengo en formular la manifestación prevista en el artículo 151 del "
            "Código de Procedimiento Civil respecto de la reconvención deducida por mi parte.\n"
            "POR TANTO, ruego a US. proveer conforme al artículo 151 del CPC."
        ),
    },
    # 10. inhabilidad_o_competencia_organica (3)
    {
        "id": "H10-01", "split": "hard", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "implicancia",
        "gold_articles": ["COT:195"], "confusion_pair": "cot195_n6_vs_cot196_n6",
        "text": (
            "EN LO PRINCIPAL: Hace presente causal legal del artículo 195 N° 6 del COT. OTROSÍ: Antecedentes.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Daniela Morales Soto, abogada, por la demandada en causa Rol C-6620-2024, a US. digo: Consta que el "
            "cónyuge del señor Juez mantiene causa pendiente en que debe fallar como juez una de las partes de este "
            "juicio, configurándose exactamente el numeral 6° del artículo 195 del Código Orgánico de Tribunales.\n"
            "POR TANTO, ruego a US. resolver esta presentación conforme al artículo 195 N° 6 del COT."
        ),
    },
    {
        "id": "H10-02", "split": "hard", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "recusacion",
        "gold_articles": ["COT:196"], "confusion_pair": "cot196_n14_vs_cot195",
        "text": (
            "EN LO PRINCIPAL: Hace presente causal legal del artículo 196 N° 14 del COT. OTROSÍ: Consignación.\n\n"
            "ILTMA. CORTE DE APELACIONES DE VALPARAÍSO\n\n"
            "Ignacio Vera Pino, abogado, por la demandante en causa Rol C-2988-2024, a US. Iltma. digo: Habiéndose "
            "acreditado el supuesto fáctico contemplado en el numeral 14° del artículo 196 del Código Orgánico de "
            "Tribunales respecto del magistrado de primera instancia, solicito a US. Iltma. declarar la inhabilidad "
            "correspondiente.\n"
            "POR TANTO, ruego a US. Iltma. acoger esta solicitud conforme al artículo 196 N° 14 del COT."
        ),
    },
    {
        "id": "H10-03", "split": "hard", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "competencia_organica",
        "gold_articles": ["COT:112", "COT:109"], "confusion_pair": "cot112_vs_cpc303",
        "text": (
            "EN LO PRINCIPAL: Invoca regla orgánica del artículo 112 del COT. OTROSÍ: Certificado de prevención.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Carolina Peña Rojas, abogada, por Inversiones Sur Ltda., en gestión voluntaria Rol V-402-2024, digo: "
            "Habiendo prevenido otro tribunal igualmente habilitado en el mismo asunto, solicito aplicar los artículos "
            "109 y 112 del Código Orgánico de Tribunales.\n"
            "POR TANTO, ruego a US. declarar la falta de aptitud orgánica para conocer por prevención previa."
        ),
    },
    # 11. recurso_ordinario (3)
    {
        "id": "H11-01", "split": "hard", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "hecho",
        "gold_articles": ["CPC:203"], "confusion_pair": "cpc203_vs_cot545_queja",
        "text": (
            "EN LO PRINCIPAL: Deduce impugnación del artículo 203 del CPC. OTROSÍ: Certificado de notificación.\n\n"
            "ILTMA. CORTE DE APELACIONES DE SANTIAGO\n\n"
            "Matías Soto Lagos, abogado, por la demandada en causa Rol C-7090-2024, a US. Iltma. digo: Dentro de "
            "quinto día desde que el tribunal a quo negó lugar a la alzada procedente, ocurro al tenor literal del "
            "artículo 203 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. Iltma. acoger esta presentación conforme al artículo 203 del CPC."
        ),
    },
    {
        "id": "H11-02", "split": "hard", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "reposicion",
        "gold_articles": ["CPC:181", "CPC:201"], "confusion_pair": "cpc201_inc2_vs_hecho",
        "text": (
            "EN LO PRINCIPAL: Solicita enmienda ante el mismo tribunal conforme al artículo 201 inc. 2° del CPC.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Loreto Araya Morales, abogada, por la demandante en causa Rol C-1510-2023, a US. digo: Dentro de tercero "
            "día y existiendo error de hecho en el cómputo del plazo, deduzco la solicitud prevista en el inciso "
            "segundo del artículo 201 en relación con el artículo 181 del CPC.\n"
            "POR TANTO, ruego a US. dejar sin efecto la resolución impugnada."
        ),
    },
    {
        "id": "H11-03", "split": "hard", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "apelacion",
        "gold_articles": ["CPC:186", "CPC:189"], "confusion_pair": "cpc186_vs_cpc767",
        "text": (
            "EN LO PRINCIPAL: Deduce recurso legal conforme a los artículos 186 y 189 del CPC. OTROSÍ: Peticiones.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Rodrigo Campos Vera, abogado, por la demandada en juicio ordinario Rol C-2201-2023, a US. digo: "
            "Causándonos agravio la sentencia dictada en autos, ocurro dentro de plazo legal al tenor de los "
            "artículos 186 y 189 del Código de Procedimiento Civil, exponiendo fundamentos y peticiones concretas.\n"
            "POR TANTO, ruego a US. conceder este recurso para ante el tribunal superior jerárquico."
        ),
    },
    # 12. recurso_extraordinario (3)
    {
        "id": "H12-01", "split": "hard", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_forma",
        "gold_articles": ["CPC:768"], "confusion_pair": "cpc768_n6_vs_cpc310",
        "text": (
            "EN LO PRINCIPAL: Deduce impugnación por causal del artículo 768 N° 6 del CPC. OTROSÍ: Patrocinio.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Felipe Silva Muñoz, abogado habilitado, por la parte demandada en autos Rol C-4109-2023, a US. digo: "
            "Contra la sentencia definitiva recién notificada, invoco expresamente el numeral 6° del artículo 768 "
            "del Código de Procedimiento Civil por haberse dictado contra otra pasada en autoridad de cosa juzgada "
            "oportunamente alegada.\n"
            "POR TANTO, ruego a US. conceder el recurso conforme al artículo 768 N° 6 del CPC."
        ),
    },
    {
        "id": "H12-02", "split": "hard", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "queja",
        "gold_articles": ["COT:545", "COT:548"], "confusion_pair": "cot545_vs_cpc203",
        "text": (
            "EN LO PRINCIPAL: Presentación al tenor del artículo 545 del COT. OTROSÍ: Certificado del art. 548.\n\n"
            "EXCMA. CORTE SUPREMA\n\n"
            "Sofía Morales Peña, abogada, por Servicios Australes SpA, a V.E. digo: No procediendo recurso ordinario "
            "ni extraordinario alguno contra la interlocutoria que puso término al juicio, ocurro dentro de quinto día "
            "invocando los artículos 545 y 548 del Código Orgánico de Tribunales.\n"
            "POR TANTO, ruego a V.E. acoger esta presentación conforme al artículo 545 del COT."
        ),
    },
    {
        "id": "H12-03", "split": "hard", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_fondo",
        "gold_articles": ["CPC:767", "CPC:772"], "confusion_pair": "cpc767_vs_cpc186",
        "text": (
            "EN LO PRINCIPAL: Deduce impugnación de derecho conforme al artículo 767 del CPC. OTROSÍ: Patrocinio.\n\n"
            "ILTMA. CORTE DE APELACIONES DE CONCEPCIÓN\n\n"
            "Andrés Vega Salas, abogado habilitado, por la demandada en causa Rol Corte 2401-2024, a US. Iltma. digo: "
            "Contra la sentencia definitiva inapelable de segunda instancia, deduzco la acción de derecho estricto "
            "regulada en los artículos 767 y 772 del CPC por error de derecho en la aplicación del artículo 1545 CC.\n"
            "POR TANTO, ruego a US. Iltma. elevar los antecedentes a la Excma. Corte Suprema."
        ),
    },
]


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    taxonomy = yaml.safe_load((root / "configs/taxonomy.yaml").read_text(encoding="utf-8"))
    valid_map = {c["id"]: set(c["subclasses"]) for c in taxonomy["classes"]}
    valid_uids = {
        json.loads(line)["uid"]
        for line in (root / "data/codes/corpus_articles.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    errors: list[str] = []
    for c in HARD_CASES:
        lbl, sub = c["gold_label"], c["gold_sublabel"]
        if lbl not in valid_map or sub not in valid_map[lbl]:
            errors.append(f"{c['id']}: invalid {lbl}/{sub}")
        for u in c["gold_articles"]:
            if u not in valid_uids:
                errors.append(f"{c['id']}: missing {u}")
    if errors:
        print("ERRORS:", errors)
        sys.exit(1)

    out_path = root / "data/dataset/hard_normative.jsonl"
    with out_path.open("w", encoding="utf-8") as f:
        for c in HARD_CASES:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    counts = Counter(c["gold_label"] for c in HARD_CASES)
    print(f"Wrote {out_path} ({len(HARD_CASES)} cases, {len(counts)} classes, min={min(counts.values())}, max={max(counts.values())})")


if __name__ == "__main__":
    main()
