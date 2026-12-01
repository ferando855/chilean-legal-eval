"""Hand-crafted synthetic Chilean judicial filings (Classes 7-12, 12 cases each = 72 cases).
Zero real PII. Split deterministically: 2 dev (1 standard + 1 borderline) + 10 test (5 standard + 5 borderline) per class.
"""

from __future__ import annotations

CASES_PART_2: list[dict] = [
    # =========================================================================
    # 7. oposicion_excepciones_ejecutivo (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C07-S01", "split": "dev", "tier": "standard",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "falta_requisitos_titulo",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Se opone a la ejecución deduciendo excepción del artículo 464 N° 7 del CPC. "
            "OTROSÍ: Señala medios de prueba.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Cristóbal Palma Rojas, abogado, por la ejecutada Distribuidora Andes Ltda., en juicio ejecutivo Rol C-8102-2024, "
            "a US. respetuosamente digo:\n"
            "Dentro de plazo legal desde el requerimiento de pago, vengo en oponerme a la ejecución deduciendo la excepción "
            "del artículo 464 N° 7 del Código de Procedimiento Civil, esto es, la falta de alguno de los requisitos o "
            "condiciones establecidos por las leyes para que el título tenga fuerza ejecutiva, atendido que el pagaré "
            "acompañado no pagó oportunamente el impuesto de timbres y estampillas y carece de fecha cierta de vencimiento "
            "que haga actualmente exigible la obligación.\n"
            "POR TANTO, conforme a los artículos 464 N° 7 y 465 del CPC, ruego a US. declarar admisible la excepción y "
            "absolver a mi representada de la ejecución con costas."
        ),
    },
    {
        "id": "C07-S02", "split": "test", "tier": "standard",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "prescripcion_ejecutiva",
        "gold_articles": ["CPC:464", "CC:2515"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción de prescripción de la acción ejecutiva (art. 464 N° 17 del CPC). "
            "OTROSÍ: Ofrece medios probatorios.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Lorena Díaz Fuentes, abogada, por don Víctor Hugo Soto, ejecutado en autos ejecutivos Rol C-4190-2024, digo:\n"
            "Habiendo sido requerido de pago hace tres días, vengo en oponerme a la ejecución haciendo valer la excepción "
            "del artículo 464 N° 17 del Código de Procedimiento Civil, fundada en la prescripción extintiva de la acción "
            "ejecutiva emanada de la escritura de mutuo, pues transcurrieron más de tres años desde que la obligación se "
            "hizo exigible (art. 2515 CC) antes de la notificación válida de la demanda ejecutiva.\n"
            "POR TANTO, ruego a US. acoger la excepción del art. 464 N° 17 del CPC y alzar los embargos trabados, con costas."
        ),
    },
    {
        "id": "C07-S03", "split": "test", "tier": "standard",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepciones a la ejecución del artículo 464 N° 6 y N° 9 del CPC (falsedad del título y pago). "
            "OTROSÍ: Medios de prueba.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Javier Herrera Muñoz, abogado, por Comercial Biobío SpA, ejecutada en causa ejecutiva Rol C-2980-2024, digo:\n"
            "Dentro del término legal del artículo 459 del CPC, opongo a la demanda ejecutiva las excepciones de falsedad "
            "del título (art. 464 N° 6 CPC) —por haber sido adulterado el monto del instrumento— y, en subsidio, de pago "
            "parcial de la deuda (art. 464 N° 9 CPC), señalando en el otrosí los documentos y peritaje caligráfico de que "
            "me valdré.\n"
            "POR TANTO, ruego a US. tener por opuestas las excepciones y acogerlas con expresa condena en costas."
        ),
    },
    {
        "id": "C07-S04", "split": "test", "tier": "standard",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Se opone a la ejecución deduciendo excepción de concesión de esperas o prórroga del plazo "
            "(art. 464 N° 11 CPC). OTROSÍ: Acompaña convenio de repactación y ofrece prueba.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Camila Araya Sepúlveda, abogada, por don Marcos León Pino, ejecutado en juicio ejecutivo Rol C-1870-2024, digo:\n"
            "Con anterioridad a la demanda ejecutiva, el banco ejecutante suscribió un convenio de repactación otorgando "
            "seis meses de gracia vigentes a la fecha del requerimiento. Conforme al artículo 464 N° 11 del Código de "
            "Procedimiento Civil, opongo la excepción de concesión de esperas o prórroga del plazo.\n"
            "POR TANTO, ruego a US. declarar admisible la excepción del art. 464 N° 11 del CPC y rechazar la ejecución."
        ),
    },
    {
        "id": "C07-S05", "split": "test", "tier": "standard",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "falta_requisitos_titulo",
        "gold_articles": ["CPC:464", "CPC:438"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción del artículo 464 N° 7 del CPC por iliquidez de la obligación. "
            "OTROSÍ: Señala medios de prueba.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Ignacio Oyarzo Vega, abogado, por Constructora Norte Chico Ltda., ejecutada en juicio ejecutivo Rol C-3115-2024, "
            "a US. digo:\n"
            "La escritura pública invocada como título ejecutivo no contiene una obligación líquida ni liquidable mediante "
            "simples operaciones aritméticas, pues depende de estados de pago objetados y multas no determinadas. Opongo "
            "formalmente la excepción del artículo 464 N° 7 del CPC.\n"
            "POR TANTO, ruego a US. acoger esta oposición a la ejecución y alzar el embargo trabado, con costas."
        ),
    },
    {
        "id": "C07-S06", "split": "test", "tier": "standard",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción de nulidad de la obligación en juicio ejecutivo (art. 464 N° 14 CPC). "
            "OTROSÍ: Ofrece prueba documental y testimonial.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Valentina Soto Herrera, abogada, por doña Carmen Gloria Peña, ejecutada en autos ejecutivos Rol C-2040-2024, "
            "a US. respetuosamente digo:\n"
            "Dentro del plazo legal tras el requerimiento de pago, me opongo a la ejecución invocando el artículo 464 N° 14 "
            "del Código de Procedimiento Civil, por adolecer el mutuo contenido en el título de nulidad absoluta al haberse "
            "suscrito mediante mandato sin facultad expresa para contratar créditos.\n"
            "POR TANTO, ruego a US. tener por opuesta la excepción del art. 464 N° 14 del CPC y absolver a la ejecutada."
        ),
    },
    {
        "id": "C07-B01", "split": "dev", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:459", "CPC:465"], "confusion_pair": "cpc464_n4_vs_cpc303_n4",
        "text": (
            "EN LO PRINCIPAL: Opone excepción de ineptitud del libelo e incompetencia. OTROSÍ: Medios de prueba.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Sebastián Rivas Pizarro, abogado, por Comercializadora Maipo Ltda., en causa Rol C-9450-2024, a US. digo:\n"
            "Habiendo sido requerida de pago mi representada hace cinco días tras despacharse mandamiento de ejecución y "
            "embargo, y dentro del plazo fatal del artículo 459 del CPC, vengo en oponer en un solo escrito (art. 465 CPC) "
            "las excepciones de los números 1° y 4° del artículo 464 del Código de Procedimiento Civil, denunciando la "
            "incompetencia territorial del tribunal y la falta de individualización precisa del monto en la demanda.\n"
            "POR TANTO, ruego a US. declarar admisibles estas excepciones del artículo 464 y absolver de la ejecución."
        ),
    },
    {
        "id": "C07-B02", "split": "test", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "prescripcion_ejecutiva",
        "gold_articles": ["CPC:464", "CC:2515"], "confusion_pair": "cpc464_n17_vs_cpc310",
        "text": (
            "EN LO PRINCIPAL: Alega prescripción de la obligación perseguida. OTROSÍ: Ofrece prueba documental.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Fernanda Campos Vera, abogada, por don Esteban Morales, requerido de pago en autos Rol C-7782-2024, digo:\n"
            "Encontrándome dentro del plazo legal de ocho días desde el requerimiento efectuado por el receptor judicial "
            "en el cuaderno de apremio, deduzco oposición formal amparada en el numeral 17° del artículo 464 del CPC en "
            "relación con el artículo 2515 del Código Civil, toda vez que la acción emanada del pagaré vencido hace más de "
            "un año se encuentra legalmente prescrita.\n"
            "POR TANTO, ruego a US. acoger la causal del artículo 464 N° 17 del CPC y ordenar alzar el embargo."
        ),
    },
    {
        "id": "C07-B03", "split": "test", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": "cpc464_n14_vs_nulidad_procesal",
        "text": (
            "EN LO PRINCIPAL: Solicita declaración de nulidad del título y obligación cobrada. OTROSÍ: Medios de prueba.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Mauricio Castro Araya, abogado, por Servicios Industriales Loa SpA, en causa Rol C-3180-2024, a US. digo:\n"
            "Requerida de pago mi representada el día martes recién pasado, comparezco dentro del plazo del artículo 459 "
            "del CPC haciendo valer la defensa específica del número 14° del artículo 464 del mismo Código, alegando la "
            "nulidad de la obligación suscrita en contravención a prohibición estatutaria expresa, y ofreciendo en el otrosí "
            "los medios probatorios exigidos por el artículo 465.\n"
            "POR TANTO, ruego a US. tener por deducida esta oposición conforme al artículo 464 N° 14 y rechazar la ejecución."
        ),
    },
    {
        "id": "C07-B04", "split": "test", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "falta_requisitos_titulo",
        "gold_articles": ["CPC:464", "CPC:434"], "confusion_pair": "cpc464_n7_vs_contestacion",
        "text": (
            "EN LO PRINCIPAL: Impugna mérito del documento cobrado en autos. OTROSÍ: Prueba documental.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Nicolás Ojeda Barrientos, abogado, por Agrícola Llanquihue Ltda., en autos Rol C-1922-2024, a US. digo:\n"
            "Habiéndose despachado mandamiento de ejecución y practicado el requerimiento de pago con fecha 14 de noviembre "
            "de 2024, formulo oposición fundada en el numeral 7° del artículo 464 del CPC, por cuanto la factura electrónica "
            "acompañada fue oportunamente reclamada ante el SII y carece por ende de los requisitos legales del artículo 434 "
            "para tener fuerza ejecutiva.\n"
            "POR TANTO, ruego a US. acoger la causal del art. 464 N° 7 del CPC y dejar sin efecto la ejecución."
        ),
    },
    {
        "id": "C07-B05", "split": "test", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:438"], "confusion_pair": "cpc464_n8_vs_gestion_avaluacion",
        "text": (
            "EN LO PRINCIPAL: Objeta monto fijado en avalúo de especie debida. OTROSÍ: Medios de prueba.\n\n"
            "S.J.L. EN LO CIVIL DE TALCA\n\n"
            "Andrea Muñoz Lagos, abogada, por Exportadora Maule SpA, en causa Rol C-2211-2024, a US. respetuosamente digo:\n"
            "Despachado el mandamiento de ejecución por el valor pericial de la especie y requerida de pago mi representada "
            "hace cuatro días, vengo en deducir la oposición contemplada en el numeral 8° del artículo 464 del Código de "
            "Procedimiento Civil, por existir exceso manifiesto de avalúo respecto del precio real de mercado al tenor del "
            "artículo 438 incisos 2° y 3° del mismo Código.\n"
            "POR TANTO, ruego a US. admitir a tramitación esta excepción del artículo 464 N° 8 del CPC y rebajar la ejecución."
        ),
    },
    {
        "id": "C07-B06", "split": "test", "tier": "borderline",
        "gold_label": "oposicion_excepciones_ejecutivo", "gold_sublabel": "otra_ejecutiva",
        "gold_articles": ["CPC:464", "CPC:465"], "confusion_pair": "cpc464_n5_vs_cpc303_n5",
        "text": (
            "EN LO PRINCIPAL: Invoca beneficio de excusión y caducidad de fianza. OTROSÍ: Señala prueba.\n\n"
            "S.J.L. EN LO CIVIL DE VALDIVIA\n\n"
            "Rodrigo Salas Peña, abogado, por don Sergio Gallardo —requerido de pago como avalista y fiador en cuaderno "
            "de apremio Rol C-1402-2024—, a US. digo:\n"
            "Dentro del término legal para oponerse a la ejecución, invoco expresamente el numeral 5° del artículo 464 del "
            "Código de Procedimiento Civil, alegando la caducidad de la fianza y el beneficio de excusión, ofreciendo en el "
            "otrosí los medios probatorios exigidos por el artículo 465.\n"
            "POR TANTO, ruego a US. declarar admisible la excepción del art. 464 N° 5 del CPC y absolver al ejecutado."
        ),
    },

    # =========================================================================
    # 8. incidente_nulidad_procesal (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C08-S01", "split": "dev", "tier": "standard",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "falta_emplazamiento",
        "gold_articles": ["CPC:80", "CPC:83"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Promueve incidente de nulidad de todo lo obrado por falta de emplazamiento (art. 80 CPC). "
            "OTROSÍ: Acompaña certificado de viajes y domicilio.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Claudia Ramírez Paredes, abogada, por don Rodrigo Soto Vera, en autos Rol C-6120-2024, a US. digo:\n"
            "Recién el día 18 de noviembre de 2024 mi representado tomó conocimiento personal de la existencia de este juicio "
            "al ser bloqueada su cuenta bancaria, constatando que la demanda fue notificada por el art. 44 en un domicilio "
            "donde no reside desde 2021. Dentro de quinto día hábil y conforme al artículo 80 del Código de Procedimiento "
            "Civil, promuevo incidente de rescisión y nulidad de todo lo obrado por falta de emplazamiento.\n"
            "POR TANTO, ruego a US. dar traslado incidental y declarar nulo todo lo obrado desde la supuesta notificación."
        ),
    },
    {
        "id": "C08-S02", "split": "test", "tier": "standard",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:84"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Deduce incidente de nulidad procesal de actuación probatoria (art. 83 CPC). "
            "OTROSÍ: Acredita perjuicio procesal.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Tomás Fuentes Morales, abogado, por la parte demandada en autos Rol C-3310-2024, a US. digo:\n"
            "La audiencia de prueba testimonial celebrada el día de ayer se realizó sin haberse notificado válidamente por "
            "cédula la resolución que recibió la causa a prueba, privando a mi parte del derecho a repreguntar y tachar "
            "testigos. Concurriendo un vicio que irroga perjuicio reparable solo con la declaración de nulidad, promuevo "
            "dentro de quinto día incidente de nulidad procesal conforme a los artículos 83 y 84 del CPC.\n"
            "POR TANTO, ruego a US. declarar la nulidad de la audiencia testimonial y retrotraer el proceso al estado legal."
        ),
    },
    {
        "id": "C08-S03", "split": "test", "tier": "standard",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:79"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Incidente de rescisión de lo obrado por impedimento de fuerza mayor (art. 79 CPC). "
            "OTROSÍ: Acompaña certificado de hospitalización.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Paula Contreras Silva, abogada, por doña María Eugenia Lagos, en autos Rol C-2019-2024, a US. digo:\n"
            "Mi representada sufrió un accidente grave el 10 de octubre de 2024 que la mantuvo hospitalizada e inconsciente "
            "hasta hace dos días, impidiéndole absolutamente comparecer a la audiencia de absolución de posiciones celebrada "
            "en su rebeldía. Dentro de tercero día desde que cesó el impedimento y conforme al artículo 79 del Código de "
            "Procedimiento Civil, solicito se rescinda lo obrado durante dicha rebeldía.\n"
            "POR TANTO, ruego a US. acoger este incidente del artículo 79 del CPC y dejar sin efecto la resolución de "
            "confesión tácita."
        ),
    },
    {
        "id": "C08-S04", "split": "test", "tier": "standard",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "falta_emplazamiento",
        "gold_articles": ["CPC:80", "CPC:83"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Incidente de nulidad de todo lo obrado por defecto grave en la notificación personal subsidiaria. "
            "OTROSÍ: Acompaña certificado de residencia y cuentas de servicios.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Andrés Molina Tapia, abogado, por don Felipe Jara Morales, demandado rebelde en causa Rol C-1511-2024, digo:\n"
            "Por un hecho que no me es imputable, jamás llegaron a mis manos las copias de la demanda ni de la resolución "
            "recaída en ella, pues el receptor practicó búsquedas en un inmueble comercial clausurado en 2022. Habiendo "
            "tomado conocimiento personal del juicio hace dos días, promuevo incidente de nulidad de todo lo obrado conforme "
            "al artículo 80 del CPC.\n"
            "POR TANTO, ruego a US. suspender la tramitación del juicio y declarar nulo todo lo obrado en rebeldía."
        ),
    },
    {
        "id": "C08-S05", "split": "test", "tier": "standard",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:84"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Promueve incidente de nulidad procesal de remate judicial. OTROSÍ: Acompaña avisos.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Javier Bustos Reyes, abogado, por la ejecutada Inversiones Elqui Ltda., en autos ejecutivos Rol C-1102-2023, "
            "a US. digo:\n"
            "La subasta pública verificada hace tres días adolece de un vicio esencial insubsanable, pues las publicaciones "
            "legales omitieron el día exacto y los deslindes del inmueble, impidiendo la concurrencia de postores y causando "
            "gravísimo perjuicio patrimonial. Conforme a los artículos 83 y 84 del CPC, deduzco incidente de nulidad procesal "
            "del remate.\n"
            "POR TANTO, ruego a US. declarar nulo el remate judicial verificado y todo lo obrado con posterioridad."
        ),
    },
    {
        "id": "C08-S06", "split": "test", "tier": "standard",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:84"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita se declare de oficio o a petición de parte la nulidad procesal de la notificación "
            "del embargo (arts. 83 y 84 CPC). OTROSÍ: Suspensión del apremio.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Sofía Araya Pizarro, abogada, por la ejecutada en causa Rol C-4020-2024, a US. respetuosamente digo:\n"
            "El acta de embargo y requerimiento carece de firma del ministro de fe y omite la individualización de los bienes "
            "embargados, vulnerando las formas sustanciales del procedimiento y causando indefensión directa a mi parte. "
            "Dentro de quinto día desde que apareció el vicio en el expediente electrónico, promuevo incidente de nulidad "
            "procesal conforme a los artículos 83 y 84 del CPC.\n"
            "POR TANTO, ruego a US. declarar nula el acta impugnada y ordenar practicar la diligencia conforme a derecho."
        ),
    },
    {
        "id": "C08-B01", "split": "dev", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "falta_emplazamiento",
        "gold_articles": ["CPC:80", "CPC:83"], "confusion_pair": "nulidad_art80_vs_rescision_civil",
        "text": (
            "EN LO PRINCIPAL: Solicita rescisión de actuaciones judiciales. OTROSÍ: Acompaña certificado de PDI.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Nicolás Vega Morales, abogado, por don Sergio Alarcón, en causa Rol C-8890-2023, a US. digo:\n"
            "Sin cuestionar la validez de contrato alguno ni invocar normas del Código Civil, ocurro ante US. dentro de "
            "quinto día desde que mi representado tuvo noticia real de este juicio, acreditando que por encontrarse fuera "
            "del país jamás recibió las copias de la demanda. Al tenor expreso del artículo 80 del CPC, corresponde rescindir "
            "todo lo obrado en rebeldía y tenerlo por notificado desde esta fecha.\n"
            "POR TANTO, ruego a US. dar tramitación incidental y acoger la rescisión de lo obrado conforme al artículo 80 CPC."
        ),
    },
    {
        "id": "C08-B02", "split": "test", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:79", "CPC:83"], "confusion_pair": "cpc79_fuerza_mayor_vs_recurso_reposicion",
        "text": (
            "EN LO PRINCIPAL: Pide dejar sin efecto resolución dictada en rebeldía por caso fortuito. OTROSÍ: Documentos.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Camila Espinoza Soto, abogada, por la demandada en causa Rol C-2905-2024, a US. respetuosamente digo:\n"
            "No vengo en reponer una resolución errónea del tribunal sino en ejercer la acción incidental prevista en el "
            "artículo 79 del Código de Procedimiento Civil, dentro de tercero día desde que cesó el impedimento de fuerza "
            "mayor (corte masivo de conectividad y hospitalización de urgencia acreditada) que me impidió evacuar el trámite "
            "dentro de plazo.\n"
            "POR TANTO, ruego a US. tramitar incidentalmente esta petición y rescindir lo obrado conforme al artículo 79 CPC."
        ),
    },
    {
        "id": "C08-B03", "split": "test", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:84"], "confusion_pair": "nulidad_procesal_vs_casacion_forma",
        "text": (
            "EN LO PRINCIPAL: Solicita invalidación de actuación viciada en primera instancia. OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE VIÑA DEL MAR\n\n"
            "Diego Contreras Lagos, abogado, por la demandante en juicio ordinario Rol C-3711-2024, a US. digo:\n"
            "No habiéndose dictado sentencia definitiva aún, y constatado hace dos días que el tribunal dictó resolución "
            "citando a oír sentencia estando pendiente un incidente de previo y especial pronunciamiento sin fallar, vengo "
            "en impetrar la invalidación de dicha actuación al tenor de los artículos 83 y 84 inciso final del CPC, por "
            "existir un vicio del procedimiento que solo se repara anulando lo actuado.\n"
            "POR TANTO, ruego a US. corregir el procedimiento y declarar nula la citación para oír sentencia."
        ),
    },
    {
        "id": "C08-B04", "split": "test", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "falta_emplazamiento",
        "gold_articles": ["CPC:80", "CPC:83"], "confusion_pair": "nulidad_art80_vs_oposicion_464",
        "text": (
            "EN LO PRINCIPAL: Impugna validez del procedimiento ejecutivo por defecto de emplazamiento. OTROSÍ: Documentos.\n\n"
            "S.J.L. EN LO CIVIL DE CHILLÁN\n\n"
            "Patricia Morales Ruiz, abogada, por don Guillermo Pino, en causa ejecutiva Rol C-1804-2024, a US. digo:\n"
            "No vengo en oponer excepciones del artículo 464 del CPC al título ejecutivo, pues el plazo nunca corrió al no "
            "haber existido notificación válida: el receptor certificó entrega en una dirección inexistente. Tomando "
            "conocimiento hoy del embargo en el Registro de Propiedad, ejerzo el remedio incidental del artículo 80 en "
            "relación con el artículo 83 del CPC.\n"
            "POR TANTO, ruego a US. declarar nulo todo lo obrado en el juicio y ordenar practicar nuevo emplazamiento legal."
        ),
    },
    {
        "id": "C08-B05", "split": "test", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:84"], "confusion_pair": "nulidad_procesal_vs_abandono",
        "text": (
            "EN LO PRINCIPAL: Pide invalidar lo actuado por falta de firma de ministro de fe en notificación. OTROSÍ: Custodia.\n\n"
            "S.J.L. EN LO CIVIL DE VALDIVIA\n\n"
            "Héctor Navarrete Soto, abogado, por la demandada en causa Rol C-1020-2024, a US. respetuosamente digo:\n"
            "Habiendo comparecido mi parte dentro de quinto día desde que tuvo conocimiento del vicio, denuncio que la "
            "notificación de la interlocutoria de prueba carece de autorización del receptor judicial competente, privándonos "
            "de presentar lista de testigos. Fundado en el artículo 83 del CPC, solicito invalidar dicha notificación y toda "
            "actuación derivada de ella.\n"
            "POR TANTO, ruego a US. dar traslado y declarar la nulidad procesal solicitada."
        ),
    },
    {
        "id": "C08-B06", "split": "test", "tier": "borderline",
        "gold_label": "incidente_nulidad_procesal", "gold_sublabel": "vicio_procedimiento",
        "gold_articles": ["CPC:83", "CPC:84"], "confusion_pair": "nulidad_procesal_vs_excepcion_dilatoria",
        "text": (
            "EN LO PRINCIPAL: Solicita corrección de oficio y nulidad de actuaciones realizadas por mandatario sin poder "
            "en etapa probatoria. OTROSÍ: Acompaña antecedentes.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Bárbara Rojas Vega, abogada, por la parte demandada en autos ordinarios Rol C-2104-2023, a US. digo:\n"
            "Encontrándose el juicio ya en etapa de prueba y habiéndose extinguido por muerte el mandato judicial de quien "
            "presentó las últimas actuaciones de la actora hace cuatro días, solicito al tribunal ejercer la facultad "
            "correctora del inciso final del artículo 84 y declarar la nulidad de dichas actuaciones conforme al artículo 83 "
            "del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. declarar nulas las actuaciones posteriores a la extinción del mandato."
        ),
    },

    # =========================================================================
    # 9. incidente_termino_anormal (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C09-S01", "split": "dev", "tier": "standard",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:152", "CPC:153", "CPC:154"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita se declare el abandono del procedimiento (art. 152 del CPC). "
            "OTROSÍ: Acompaña tabla cronológica de actuaciones.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Felipe Sandoval Muñoz, abogado, por la parte demandada en juicio ordinario Rol C-4102-2023, a US. digo:\n"
            "Desde la última resolución recaída en gestión útil para dar curso progresivo a los autos —dictada con fecha "
            "2 de febrero de 2024— han transcurrido más de ocho meses de absoluta inactividad de todas las partes, sin que "
            "exista sentencia ejecutoriada. Sin haber realizado gestión alguna que implique renuncia, solicito a US. declarar "
            "el abandono del procedimiento conforme a los artículos 152, 153 y 154 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. dar traslado y declarar abandonado el procedimiento con costas."
        ),
    },
    {
        "id": "C09-S02", "split": "test", "tier": "standard",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "desistimiento_demanda",
        "gold_articles": ["CPC:148", "CPC:149", "CPC:150"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Se desiste de la demanda (art. 148 del CPC). OTROSÍ: Acredita facultad especial del art. 7° inc. 2°.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Carolina Morales Araya, abogada, por la demandante Comercial del Puerto SpA —contando con facultad expresa "
            "para desistirse en primera instancia—, en autos ordinarios Rol C-2812-2024, a US. respetuosamente digo:\n"
            "Habiendo sido ya notificada la demanda al demandado, vengo en desistirme expresamente de la demanda deducida "
            "en autos, en conformidad a los artículos 148, 149 y 150 del Código de Procedimiento Civil, solicitando se "
            "confiera el traslado incidental de rigor y se tenga por extinguida la acción.\n"
            "POR TANTO, ruego a US. tener por presentado el desistimiento de la demanda y acogerlo conforme a derecho."
        ),
    },
    {
        "id": "C09-S03", "split": "test", "tier": "standard",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:152", "CPC:153"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Incidente de abandono del procedimiento en juicio ejecutivo (art. 153 inc. 2° del CPC). "
            "OTROSÍ: Certificado de inactividad.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Rodrigo Pérez Carrasco, abogado, por el ejecutado don Juan Carlos Reyes, en causa ejecutiva Rol C-1902-2020, "
            "a US. digo:\n"
            "Habiéndose omitido oponer excepciones y estando ejecutoriada la sentencia en el cuaderno principal, han "
            "transcurrido más de tres años y cuatro meses desde la última gestión útil en el procedimiento de apremio "
            "destinada a obtener el cumplimiento forzado de la obligación. Conforme al inciso segundo del artículo 153 del "
            "Código de Procedimiento Civil, corresponde declarar el abandono del procedimiento.\n"
            "POR TANTO, ruego a US. dar traslado al ejecutante y declarar abandonado el procedimiento, alzando los embargos."
        ),
    },
    {
        "id": "C09-S04", "split": "test", "tier": "standard",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "desistimiento_demanda",
        "gold_articles": ["CPC:148", "CPC:151"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Desistimiento de demanda reconvencional (art. 151 del CPC). OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Javiera Muñoz Lagos, abogada, por la demandada y demandante reconvencional en autos ordinarios Rol C-5520-2024, "
            "con poder suficiente, a US. digo:\n"
            "Vengo en desistirme expresamente de la demanda reconvencional deducida en contra de la actora principal, al "
            "tenor de los artículos 148 y 151 del Código de Procedimiento Civil, debiendo tenerse por aceptado con solo "
            "proveerlo salvo oposición contraria dentro de tercero día.\n"
            "POR TANTO, ruego a US. tener por desistida la demanda reconvencional en los términos del artículo 151 del CPC."
        ),
    },
    {
        "id": "C09-S05", "split": "test", "tier": "standard",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:152", "CPC:154"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Promueve incidente especial de abandono del procedimiento. OTROSÍ: Solicita certificación.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Martín Castro Orellana, abogado, por la demandada Agrícola Malleco Ltda., en causa sumaria Rol C-780-2023, digo:\n"
            "La última resolución útil en estos autos data del 15 de enero de 2024, habiendo transcurrido a la fecha más de "
            "nueve meses sin que la demandante realizara gestión útil alguna para dar curso progresivo al procedimiento. "
            "Invocando los artículos 152 y 154 del Código de Procedimiento Civil, pido declarar abandonado el procedimiento.\n"
            "POR TANTO, ruego a US. conferir traslado y declarar el abandono del procedimiento con costas."
        ),
    },
    {
        "id": "C09-S06", "split": "test", "tier": "standard",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "desistimiento_demanda",
        "gold_articles": ["CPC:148", "CPC:150"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Desistimiento total de la demanda civil. OTROSÍ: Solicita archivo de la causa.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Daniela Pizarro Araya, abogada, en representación de la actora Inversiones Valle del Elqui SpA, con facultad "
            "especial vigente, en causa Rol C-1988-2024, a US. digo:\n"
            "Por instrucciones expresas de mi mandante, vengo en desistirme formalmente de la demanda ya notificada en estos "
            "autos, conforme a los artículos 148, 149 y 150 del Código de Procedimiento Civil, asumiendo los efectos de "
            "extinción de las acciones a que se refiere el artículo 150.\n"
            "POR TANTO, ruego a US. tramitar incidentalmente el desistimiento y dictar resolución que lo acoja."
        ),
    },
    {
        "id": "C09-B01", "split": "dev", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:152", "CPC:155"], "confusion_pair": "abandono_cpc152_vs_prescripcion",
        "text": (
            "EN LO PRINCIPAL: Solicita sanción procesal por inactividad de las partes. OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Andrés Herrera Valdés, abogado, por la demandada Constructora del Sur S.A., en causa Rol C-5110-2023, digo:\n"
            "Habiendo transcurrido siete meses completos desde la última resolución recaída en gestión útil sin que las "
            "partes impulsaran el juicio, y actuando como primera gestión tras reanudarse el expediente para no incurrir "
            "en la renuncia tácita del artículo 155 del CPC, solicito aplicar la consecuencia jurídica del artículo 152 "
            "del Código de Procedimiento Civil, sin alegar prescripción de la obligación sustantiva.\n"
            "POR TANTO, ruego a US. dar traslado incidental y acoger lo pedido conforme a los artículos 152 y 154 del CPC."
        ),
    },
    {
        "id": "C09-B02", "split": "test", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "desistimiento_demanda",
        "gold_articles": ["CPC:148", "CPC:150"], "confusion_pair": "desistimiento_vs_retiro_vs_abandono",
        "text": (
            "EN LO PRINCIPAL: Renuncia a continuar la acción deducida en autos ya notificados. OTROSÍ: Poder especial.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Loreto Vera Campos, abogada, por la actora Logística Minera SpA, en juicio ordinario Rol C-3100-2024, digo:\n"
            "Habiéndose notificado la demanda el 4 de agosto de 2024, no procede ya el mero retiro sin trámite, sino la "
            "manifestación formal regulada en los artículos 148 inciso segundo, 149 y 150 del Código de Procedimiento Civil "
            "para poner término a la instancia con efecto de cosa juzgada respecto de las acciones renunciadas.\n"
            "POR TANTO, ruego a US. conferir traslado al demandado y acoger esta solicitud conforme al Título XV del Libro Primero."
        ),
    },
    {
        "id": "C09-B03", "split": "test", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:153", "CPC:156"], "confusion_pair": "abandono_ejecutivo_3anos_vs_prescripcion_464",
        "text": (
            "EN LO PRINCIPAL: Pide término de procedimiento de apremio por transcurso de tres años. OTROSÍ: Alzamiento.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Cristián Lagos Peña, abogado, por el ejecutado don Pedro Araya, en causa Rol C-812-2019, a US. digo:\n"
            "No vengo en oponer excepciones del artículo 464 —plazo hace años vencido— ni a pedir la prescripción del crédito "
            "(art. 156 CPC deja a salvo las acciones), sino a invocar el plazo especial de tres años de inactividad en "
            "cuaderno de apremio establecido en el inciso segundo del artículo 153 del CPC desde la última gestión útil "
            "cumplida en mayo de 2021.\n"
            "POR TANTO, ruego a US. declarar terminado el procedimiento en conformidad al artículo 153 inc. 2° del CPC."
        ),
    },
    {
        "id": "C09-B04", "split": "test", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:152", "CPC:154"], "confusion_pair": "abandono_como_excepcion_art154_vs_excepcion_dilatoria",
        "text": (
            "EN LO PRINCIPAL: Hace valer pérdida del procedimiento por vía de excepción frente a reactivación de la actora.\n\n"
            "S.J.L. EN LO CIVIL DE VALDIVIA\n\n"
            "Sofía Oyarzún Silva, abogada, por la demandada Sociedad Forestal Sur Ltda., en autos Rol C-940-2023, digo:\n"
            "Habiendo la demandante presentado ayer una solicitud de reactivación tras más de diez meses de paralización "
            "total, y haciendo uso de la vía de excepción autorizada por el artículo 154 en relación con el artículo 152 del "
            "CPC antes de realizar cualquier otra gestión, solicito se declare extinguido el procedimiento por inactividad.\n"
            "POR TANTO, ruego a US. tramitar esta alegación incidentalmente y declarar la pérdida de lo obrado conforme a "
            "los artículos 152 y 154 del CPC."
        ),
    },
    {
        "id": "C09-B05", "split": "test", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "desistimiento_demanda",
        "gold_articles": ["CPC:148", "CPC:149"], "confusion_pair": "desistimiento_parcial_vs_transaccion",
        "text": (
            "EN LO PRINCIPAL: Manifiesta voluntad unilateral de extinguir una de las acciones deducidas. OTROSÍ: Facultad.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Esteban Vargas Molina, abogado, por la demandante en autos ordinarios Rol C-2610-2024, con facultad especial, "
            "a US. digo:\n"
            "No existiendo contrato bilateral de transacción (art. 2446 CC), sino una decisión unilateral de mi mandante "
            "respecto de la acción subsidiaria de daño moral una vez ya notificada la demanda, ocurro conforme a los "
            "artículos 148 y 149 del CPC para que se tramite incidentalmente esta renuncia procesal y se limite el juicio "
            "solo al cobro de daño emergente.\n"
            "POR TANTO, ruego a US. dar traslado conforme al artículo 148 del CPC y tener por extinguida dicha acción."
        ),
    },
    {
        "id": "C09-B06", "split": "test", "tier": "borderline",
        "gold_label": "incidente_termino_anormal", "gold_sublabel": "abandono_procedimiento",
        "gold_articles": ["CPC:152", "CPC:153", "CPC:156"], "confusion_pair": "abandono_vs_nulidad_procesal",
        "text": (
            "EN LO PRINCIPAL: Pide declarar la pérdida de todo lo actuado por transcurso del plazo de seis meses.\n\n"
            "S.J.L. EN LO CIVIL DE CHILLÁN\n\n"
            "Marcela Fuentes Ortiz, abogada, por el demandado don Luis Paredes, en juicio ordinario Rol C-1215-2023, digo:\n"
            "Sin denunciar vicio procesal alguno del artículo 83, constato que la última providencia útil para avanzar el "
            "juicio se dictó hace ocho meses —siendo inútiles los meros escritos de cambio de correo electrónico—. Por ello, "
            "pido aplicar la sanción de pérdida del derecho a continuar el procedimiento establecida en los artículos 152, "
            "153 y 156 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. dar traslado y acoger la solicitud conforme al Título XVI del Libro Primero del CPC."
        ),
    },

    # =========================================================================
    # 10. inhabilidad_o_competencia_organica (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C10-S01", "split": "dev", "tier": "standard",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "implicancia",
        "gold_articles": ["COT:195", "CPC:114", "CPC:115"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Promueve incidente de implicancia del señor Juez Titular (art. 195 N° 5 del COT). "
            "OTROSÍ: Acompaña copia de patrocinio anterior y boleta de consignación.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Ignacio Contreras Silva, abogado, por la demandada Inversiones Cordillera SpA, en autos Rol C-7012-2024, digo:\n"
            "Que habiendo tomado conocimiento el día de ayer de que el actual magistrado titular intervino anteriormente como "
            "abogado apoderado de la contraparte en la gestión preparatoria vinculada a esta misma causa, promuevo formal "
            "incidente de implicancia fundado en el artículo 195 N° 5 del Código Orgánico de Tribunales, en relación con "
            "los artículos 114 y 115 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. declararse implicado e inhabilitado de pleno derecho para seguir conociendo de esta causa."
        ),
    },
    {
        "id": "C10-S02", "split": "test", "tier": "standard",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "recusacion",
        "gold_articles": ["COT:196", "CPC:113", "CPC:118"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Promueve recusación de juez de letras por causal del artículo 196 N° 15 del COT. "
            "OTROSÍ: Acompaña comprobante de consignación y antecedentes.\n\n"
            "ILTMA. CORTE DE APELACIONES DE VALPARAÍSO\n\n"
            "Valentina Rojas Díaz, abogada, por la demandante en causa Rol C-3105-2024 del 2° Juzgado Civil de Valparaíso, "
            "a US. Iltma. respetuosamente digo:\n"
            "Conforme a los artículos 196 N° 15 y 204 del Código Orgánico de Tribunales y artículos 113 y 118 del CPC, "
            "vengo en promover incidente de recusación en contra del señor Juez de la causa por mantener con el representante "
            "legal de la demandada una amistad íntima manifestada por actos reiterados de estrecha familiaridad.\n"
            "POR TANTO, ruego a US. Iltma. acoger la recusación y declarar inhabilitado al magistrado para seguir conociendo."
        ),
    },
    {
        "id": "C10-S03", "split": "test", "tier": "standard",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "recusacion",
        "gold_articles": ["CPC:124", "COT:196"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Deduce recusación amistosa (art. 124 del CPC). OTROSÍ: Acompaña antecedentes.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Matías Pino Morales, abogado, por la demandada en causa Rol C-2290-2024, a US. respetuosamente digo:\n"
            "Antes de ocurrir ante la Iltma. Corte de Apelaciones, y haciendo uso de la vía prevista en el artículo 124 "
            "del Código de Procedimiento Civil, vengo en solicitar respetuosamente a US. que, en carácter de recusación "
            "amistosa, se sirva declarar la concurrencia de la causal del artículo 196 N° 5 del COT por ser US. deudor "
            "hipotecario vigente de la institución bancaria demandante.\n"
            "POR TANTO, ruego a US. acoger esta recusación amistosa y declararse inhabilitado."
        ),
    },
    {
        "id": "C10-S04", "split": "test", "tier": "standard",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "competencia_organica",
        "gold_articles": ["COT:109", "COT:110", "COT:111"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Promueve cuestión de competencia por inhibitoria fundada en regla de radicación (art. 109 COT). "
            "OTROSÍ: Acompaña certificado de causa radicada.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Paula Mendoza Soto, abogada, por Constructora Central S.A., a US. respetuosamente digo:\n"
            "Que ante el 4° Juzgado Civil de Viña del Mar se pretende conocer de un incidente accesorio derivado de la "
            "ejecución ya radicada legalmente ante este tribunal conforme a las reglas de radicación y extensión de los "
            "artículos 109 y 111 del Código Orgánico de Tribunales. En conformidad al artículo 102 del CPC, promuevo "
            "cuestión de competencia por inhibitoria para que US. se declare competente y dirija exhorto al otro juzgado.\n"
            "POR TANTO, ruego a US. acoger la inhibitoria y requerir la remisión de los antecedentes."
        ),
    },
    {
        "id": "C10-S05", "split": "test", "tier": "standard",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "implicancia",
        "gold_articles": ["COT:195", "CPC:115"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita declaración de implicancia por causal del artículo 195 N° 1 del COT. "
            "OTROSÍ: Acompaña certificado de dominio.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Esteban Araya Fuentes, abogado, por la parte demandante en causa Rol C-1410-2024, a US. digo:\n"
            "Consta en la inscripción conservatoria adjunta que el juez subrogante a cargo de la causa tiene interés personal "
            "directo en la servidumbre discutida en autos por ser copropietario del predio sirviente. Conforme al artículo "
            "195 N° 1 del Código Orgánico de Tribunales y artículo 115 del CPC, deduzco incidente de implicancia.\n"
            "POR TANTO, ruego a US. declarar su implicancia legal y abstenerse de intervenir en la causa."
        ),
    },
    {
        "id": "C10-S06", "split": "test", "tier": "standard",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "competencia_organica",
        "gold_articles": ["COT:50", "COT:108"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Promueve cuestión de competencia absoluta por fuero mayor (art. 50 N° 2 del COT). "
            "OTROSÍ: Acompaña decreto de nombramiento.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Gonzalo Silva Paredes, abogado, por el demandado en causa Rol C-8801-2024, a US. respetuosamente digo:\n"
            "Siendo mi representado actualmente Ministro de Estado en ejercicio, concurre la regla de competencia absoluta "
            "por fuero establecida en el artículo 50 N° 2 del Código Orgánico de Tribunales, correspondiendo el conocimiento "
            "en primera instancia a un Ministro de la Iltma. Corte de Apelaciones respectiva. Siendo la competencia absoluta "
            "improrrogable y de orden público (art. 108 y 182 COT), solicito declarar la incompetencia absoluta de este juzgado.\n"
            "POR TANTO, ruego a US. declararse absolutamente incompetente y remitir los autos al tribunal competente."
        ),
    },
    {
        "id": "C10-B01", "split": "dev", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "implicancia",
        "gold_articles": ["COT:195"], "confusion_pair": "cot195_n4_implicancia_vs_cot196_n2_recusacion",
        "text": (
            "EN LO PRINCIPAL: Hace presente causal legal de inhabilidad del magistrado. OTROSÍ: Certificado de nacimiento.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Daniela Otero Bustos, abogada, por la demandada en causa Rol C-6044-2024, a US. respetuosamente digo:\n"
            "Se ha verificado documentalmente que el señor Juez de la causa es padre del abogado patrocinante de la parte "
            "demandante. Invocando expresamente el numeral 4° del artículo 195 del Código Orgánico de Tribunales, solicito "
            "a US. declarar configurada dicha inhabilidad de orden público y apartarse de inmediato del conocimiento del pleito.\n"
            "POR TANTO, ruego a US. tener por promovida esta inhabilidad conforme al artículo 195 N° 4 del COT y acogerla."
        ),
    },
    {
        "id": "C10-B02", "split": "test", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "recusacion",
        "gold_articles": ["COT:196"], "confusion_pair": "cot196_n2_recusacion_vs_cot195_n4_implicancia",
        "text": (
            "EN LO PRINCIPAL: Hace presente causal legal de inhabilidad por parentesco con abogado. OTROSÍ: Certificados.\n\n"
            "ILTMA. CORTE DE APELACIONES DE CONCEPCIÓN\n\n"
            "Roberto Vargas Peña, abogado, por la demandante en causa Rol C-2914-2024 del 1° Juzgado Civil, a US. Iltma. digo:\n"
            "El juez de primera instancia que conoce de la causa es hermano del abogado patrocinante de la parte demandada, "
            "vínculo que consta en los certificados del Registro Civil acompañados. Fundado estrictamente en el numeral 2° "
            "del artículo 196 del Código Orgánico de Tribunales —y previa consignación legal—, solicito a US. Iltma. declarar "
            "inhabilitado al referido magistrado.\n"
            "POR TANTO, ruego a US. Iltma. acoger esta solicitud conforme al artículo 196 N° 2 del COT."
        ),
    },
    {
        "id": "C10-B03", "split": "test", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "recusacion",
        "gold_articles": ["COT:196", "COT:195"], "confusion_pair": "cot196_n18_sa_cerrada_vs_cot195_n1",
        "text": (
            "EN LO PRINCIPAL: Promueve inhabilidad del juez por participación accionaria en sociedad anónima cerrada. "
            "OTROSÍ: Acompaña registro de accionistas y consignación.\n\n"
            "ILTMA. CORTE DE APELACIONES DE SANTIAGO\n\n"
            "Camila Herrera Pino, abogada, por la demandada en causa Rol C-8105-2024, a US. Iltma. respetuosamente digo:\n"
            "La sociedad demandante Inmobiliaria Cordillera S.A. es una sociedad anónima cerrada en la que el juez titular "
            "posee acciones registradas. Pese a la salvedad del N° 1 del artículo 195 del COT, la ley tipifica expresamente "
            "este supuesto en el numeral 18° del artículo 196 del Código Orgánico de Tribunales, razón por la cual deduzco "
            "la incidencia ante el tribunal superior jerárquico.\n"
            "POR TANTO, ruego a US. Iltma. declarar procedente la inhabilidad del artículo 196 N° 18 del COT."
        ),
    },
    {
        "id": "C10-B04", "split": "test", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "recusacion",
        "gold_articles": ["COT:196"], "confusion_pair": "cot196_n1_cuarto_grado_vs_cot195_n2",
        "text": (
            "EN LO PRINCIPAL: Solicita inhabilitación de juez por parentesco colateral en cuarto grado. OTROSÍ: Certificados.\n\n"
            "ILTMA. CORTE DE APELACIONES DE LA SERENA\n\n"
            "Felipe Morales Tapia, abogado, por la demandada en causa Rol C-1208-2024, a US. Iltma. digo:\n"
            "El magistrado de primera instancia es primo hermano —pariente consanguíneo colateral en cuarto grado— del "
            "demandante don Luis Alberto Vega. Excediendo el segundo grado colateral, esta hipótesis encuadra exactamente "
            "en el numeral 1° del artículo 196 del Código Orgánico de Tribunales, por lo que vengo en solicitar a US. Iltma. "
            "declarar su inhabilidad legal.\n"
            "POR TANTO, ruego a US. Iltma. acoger esta presentación en conformidad al artículo 196 N° 1 del COT."
        ),
    },
    {
        "id": "C10-B05", "split": "test", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "implicancia",
        "gold_articles": ["COT:195"], "confusion_pair": "cot195_n7_implicancia_vs_cot196_n7_recusacion",
        "text": (
            "EN LO PRINCIPAL: Denuncia inhabilidad absoluta por causa pendiente sobre idéntica cuestión jurídica. "
            "OTROSÍ: Acompaña copia de demanda.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Ximena Soto Morales, abogada, por la demandada en causa Rol C-4501-2024, a US. respetuosamente digo:\n"
            "Consta que la cónyuge del señor Juez mantiene actualmente juicio pendiente ante otro tribunal civil en que se "
            "ventila exactamente la misma cuestión jurídica sobre interpretación de cláusula de reajuste que debe fallarse "
            "en estos autos. Concurriendo la hipótesis literal del artículo 195 N° 7 del Código Orgánico de Tribunales, "
            "solicito a US. declararse legalmente inhabilitado ante este mismo tribunal.\n"
            "POR TANTO, ruego a US. acoger esta causal del artículo 195 N° 7 del COT."
        ),
    },
    {
        "id": "C10-B06", "split": "test", "tier": "borderline",
        "gold_label": "inhabilidad_o_competencia_organica", "gold_sublabel": "competencia_organica",
        "gold_articles": ["COT:111", "COT:112", "COT:134"], "confusion_pair": "competencia_organica_cot_vs_excepcion_dilatoria",
        "text": (
            "EN LO PRINCIPAL: Solicita declinación de conocimiento por prevención y radicación ante otro tribunal. "
            "OTROSÍ: Acompaña certificado de prevención.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Diego Ahumada Reyes, abogado, por Inversiones Reloncaví Ltda., en gestión voluntaria de posesión efectiva "
            "testada Rol V-214-2024, a US. digo:\n"
            "Habiendo prevenido con anterioridad el 1° Juzgado Civil de Puerto Montt en el conocimiento de este mismo asunto "
            "no contencioso, opera la regla de prevención o inexcusabilidad del artículo 112 en relación con los artículos "
            "109 y 148 del Código Orgánico de Tribunales, cesando la competencia de cualquier otro tribunal igualmente "
            "habilitado.\n"
            "POR TANTO, ruego a US. declarar que previno el 1° Juzgado Civil conforme al artículo 112 del COT y abstenerse."
        ),
    },

    # =========================================================================
    # 11. recurso_ordinario (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C11-S01", "split": "dev", "tier": "standard",
        "gold_label": "recurso_ordinario", "gold_sublabel": "reposicion",
        "gold_articles": ["CPC:181"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone recurso de reposición (art. 181 CPC). OTROSÍ: Apelación subsidiaria.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Javiera Contreras Muñoz, abogada, por la demandante en autos ordinarios Rol C-4120-2024, a US. digo:\n"
            "Dentro de quinto día hábil desde su notificación por el estado diario, vengo en deducir recurso de reposición "
            "en contra del decreto de fecha 18 de noviembre de 2024 que tuvo por no acompañada la documental de mi parte, "
            "haciendo presente que los archivos sí fueron cargados en tiempo y forma en la Oficina Judicial Virtual. "
            "Conforme al artículo 181 del Código de Procedimiento Civil, solicito a US. dejar sin efecto dicha resolución "
            "y tener por acompañados los documentos.\n"
            "POR TANTO, ruego a US. acoger el recurso de reposición y enmendar el decreto impugnado."
        ),
    },
    {
        "id": "C11-S02", "split": "test", "tier": "standard",
        "gold_label": "recurso_ordinario", "gold_sublabel": "apelacion",
        "gold_articles": ["CPC:186", "CPC:187", "CPC:189"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone recurso de apelación en contra de sentencia definitiva. OTROSÍ: Patrocinio.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Cristóbal Vera Salas, abogado, por la demandada Constructora Litoral SpA, en juicio ordinario Rol C-2901-2023, "
            "a US. respetuosamente digo:\n"
            "Dentro del plazo de diez días desde la notificación de la sentencia definitiva que acogió la demanda de "
            "indemnización, vengo en deducir recurso de apelación conforme a los artículos 186, 187 y 189 del Código de "
            "Procedimiento Civil, conteniendo este escrito los fundamentos de hecho y de derecho que demuestran el error "
            "en la valoración de la prueba pericial y las peticiones concretas sometidas a la Iltma. Corte de Apelaciones.\n"
            "POR TANTO, ruego a US. conceder el recurso de apelación en ambos efectos y elevar los autos al superior jerárquico."
        ),
    },
    {
        "id": "C11-S03", "split": "test", "tier": "standard",
        "gold_label": "recurso_ordinario", "gold_sublabel": "hecho",
        "gold_articles": ["CPC:203", "CPC:204"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone verdadero recurso de hecho (art. 203 CPC). OTROSÍ: Solicita orden de no innovar.\n\n"
            "ILTMA. CORTE DE APELACIONES DE SANTIAGO\n\n"
            "Camila Lagos Paredes, abogada, por la parte demandada en juicio ordinario Rol C-5810-2024 del 12° Juzgado Civil "
            "de Santiago, a US. Iltma. respetuosamente digo:\n"
            "Dentro de quinto día desde la notificación de la resolución de 20 de noviembre de 2024 por la cual el tribunal "
            "a quo denegó indebidamente el recurso de apelación deducido contra la sentencia interlocutoria que rechazó el "
            "abandono del procedimiento, vengo en interponer recurso de hecho conforme a los artículos 203 y 204 del CPC.\n"
            "POR TANTO, ruego a US. Iltma. pedir informe al juez recurrido, acoger el recurso de hecho y declarar admisible "
            "la apelación denegada."
        ),
    },
    {
        "id": "C11-S04", "split": "test", "tier": "standard",
        "gold_label": "recurso_ordinario", "gold_sublabel": "reposicion",
        "gold_articles": ["CPC:181", "CPC:319"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Recurso de reposición con apelación subsidiaria contra interlocutoria de prueba (art. 319 CPC). "
            "OTROSÍ: Lista de testigos.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Andrés Muñoz Pino, abogado, por la parte demandante en autos ordinarios Rol C-1940-2024, a US. digo:\n"
            "Dentro de tercero día desde la notificación por cédula de la resolución que recibió la causa a prueba, deduzco "
            "recurso de reposición conforme a los artículos 319 y 181 del Código de Procedimiento Civil, solicitando se "
            "agregue un punto de prueba relativo a la cuantía del lucro cesante alegado en la demanda, y se modifique el "
            "punto segundo por resultar impreciso.\n"
            "POR TANTO, ruego a US. acoger la reposición modificando el auto de prueba o, en subsidio, conceder apelación."
        ),
    },
    {
        "id": "C11-S05", "split": "test", "tier": "standard",
        "gold_label": "recurso_ordinario", "gold_sublabel": "apelacion",
        "gold_articles": ["CPC:186", "CPC:189", "CPC:194"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Deduce recurso de apelación contra sentencia interlocutoria que acoge excepción dilatoria. "
            "OTROSÍ: Solicita se eleven compulsas digitales.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Sofía Riffo Sandoval, abogada, por la demandante en autos ordinarios Rol C-3012-2024, a US. digo:\n"
            "Dentro de quinto día hábil, interpongo recurso de apelación conforme a los artículos 186, 187 y 189 del CPC "
            "en contra de la sentencia interlocutoria que acogió la excepción dilatoria de ineptitud del libelo, exponiendo "
            "los fundamentos de hecho y derecho que acreditan la completa suficiencia de la demanda y pidiendo su revocación.\n"
            "POR TANTO, ruego a US. conceder la apelación para ante la Iltma. Corte de Apelaciones de Temuco."
        ),
    },
    {
        "id": "C11-S06", "split": "test", "tier": "standard",
        "gold_label": "recurso_ordinario", "gold_sublabel": "hecho",
        "gold_articles": ["CPC:196", "CPC:203"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone falso recurso de hecho por errónea concesión de efectos de la apelación "
            "(art. 196 CPC). OTROSÍ: Acompaña resolución.\n\n"
            "ILTMA. CORTE DE APELACIONES DE CONCEPCIÓN\n\n"
            "Matías Orellana Castro, abogado, por la demandante en causa ejecutiva Rol C-4110-2024 del 3° Juzgado Civil, "
            "a US. Iltma. digo:\n"
            "Habiendo el tribunal a quo concedido en ambos efectos la apelación deducida por el ejecutado, en abierta "
            "contravención al artículo 194 N° 1 del CPC —debiendo otorgarse únicamente en el solo efecto devolutivo—, "
            "ocurro ante US. Iltma. dentro de plazo legal deduciendo falso recurso de hecho conforme al artículo 196 CPC.\n"
            "POR TANTO, ruego a US. Iltma. enmendar la resolución y declarar concedida la apelación en el solo efecto devolutivo."
        ),
    },
    {
        "id": "C11-B01", "split": "dev", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "hecho",
        "gold_articles": ["CPC:203", "CPC:204"], "confusion_pair": "recurso_hecho_cpc203_vs_queja_cot545",
        "text": (
            "EN LO PRINCIPAL: Deduce recurso ante el tribunal superior por denegación de alzada. OTROSÍ: Certificado.\n\n"
            "ILTMA. CORTE DE APELACIONES DE SANTIAGO\n\n"
            "Rodrigo Salas Bustos, abogado, por la demandante en causa Rol C-7019-2024 del 8° Juzgado Civil de Santiago, "
            "a US. Iltma. respetuosamente digo:\n"
            "El tribunal inferior declaró inadmisible una apelación plenamente procedente contra la sentencia definitiva "
            "de primera instancia. No se invoca jurisdicción disciplinaria sino el remedio procesal específico consagrado "
            "en los artículos 203 y 204 del Código de Procedimiento Civil, dentro del plazo legal de cinco días desde la "
            "notificación de la negativa.\n"
            "POR TANTO, ruego a US. Iltma. acoger esta impugnación conforme al artículo 203 del CPC y declarar admisible la alzada."
        ),
    },
    {
        "id": "C11-B02", "split": "test", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "reposicion",
        "gold_articles": ["CPC:181"], "confusion_pair": "reposicion_extraordinaria_cpc181_vs_casacion",
        "text": (
            "EN LO PRINCIPAL: Solicita reconsideración extraordinaria de auto con nuevos antecedentes. OTROSÍ: Acompaña contrato.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Valeria Ortiz Vera, abogada, por la demandada en causa Rol C-4902-2024, a US. digo:\n"
            "Aun cuando han transcurrido más de cinco días desde que se dictó el auto que fijó el monto de la caución "
            "precautoria, acompañando hoy nuevos antecedentes documentales que alteran sustancialmente el valor de los bienes "
            "afectados, hago uso de la facultad especial prevista en el inciso primero del artículo 181 del Código de "
            "Procedimiento Civil para que el mismo tribunal modifique o deje sin efecto dicha resolución.\n"
            "POR TANTO, ruego a US. acoger esta solicitud conforme al artículo 181 inciso 1° del CPC y rebajar la caución."
        ),
    },
    {
        "id": "C11-B03", "split": "test", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "apelacion",
        "gold_articles": ["CPC:186", "CPC:189"], "confusion_pair": "apelacion_enmienda_vs_casacion_fondo",
        "text": (
            "EN LO PRINCIPAL: Deduce recurso legal contra sentencia definitiva de primera instancia. OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Ignacio Tapia Morales, abogado, por la demandada en autos ordinarios Rol C-1984-2023, a US. digo:\n"
            "La sentencia definitiva de primer grado nos causa agravio al condenar al pago de perjuicios no acreditados "
            "en el proceso y aplicar erróneamente el artículo 1556 del Código Civil. No deduciendo impugnación de derecho "
            "estricto ni pidiendo invalidación formal, sino que el tribunal superior enmiende con arreglo a derecho el "
            "fallo dictado por el inferior, ocurro al tenor de los artículos 186, 187 y 189 del Código de Procedimiento Civil, "
            "formulando peticiones concretas de revocación total.\n"
            "POR TANTO, ruego a US. conceder este recurso para ante la Iltma. Corte de Apelaciones de La Serena."
        ),
    },
    {
        "id": "C11-B04", "split": "test", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "reposicion",
        "gold_articles": ["CPC:181", "CPC:201"], "confusion_pair": "reposicion_inadmisibilidad_art201_vs_hecho",
        "text": (
            "EN LO PRINCIPAL: Impugna ante el mismo tribunal resolución que declaró inadmisible apelación. OTROSÍ: Cómputo.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Lorena Castillo Pizarro, abogada, por la demandante en causa Rol C-2504-2023, a US. digo:\n"
            "Dentro de tercero día desde la notificación de la resolución de US. que declaró extemporánea mi apelación "
            "por error de hecho en el cómputo de un día feriado, y ejerciendo el remedio expresamente contemplado en el "
            "inciso segundo del artículo 201 en relación con el artículo 181 del CPC ante el propio juzgado que dictó la "
            "resolución, solicito enmendar el error de hecho y conceder la apelación.\n"
            "POR TANTO, ruego a US. acoger esta impugnación del artículo 201 inciso 2° del CPC."
        ),
    },
    {
        "id": "C11-B05", "split": "test", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "apelacion",
        "gold_articles": ["CPC:186", "CPC:188"], "confusion_pair": "apelacion_subsidiaria_art188_vs_casacion",
        "text": (
            "EN LO PRINCIPAL: Deduce impugnación contra auto que altera sustanciación regular del juicio. OTROSÍ: Peticiones.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Esteban Quiroz Peña, abogado, por la demandada en causa ordinaria Rol C-3120-2024, a US. digo:\n"
            "Habiendo US. rechazado previamente la reposición respecto del decreto que omitió el trámite de dúplica "
            "alterando la sustanciación regular del juicio ordinario, corresponde dar curso a la alzada expresamente "
            "autorizada por el artículo 188 en relación con los artículos 186 y 189 del Código de Procedimiento Civil, "
            "a fin de que la Iltma. Corte revoque dicha providencia.\n"
            "POR TANTO, ruego a US. conceder la alzada deducida en subsidio conforme al artículo 188 del CPC."
        ),
    },
    {
        "id": "C11-B06", "split": "test", "tier": "borderline",
        "gold_label": "recurso_ordinario", "gold_sublabel": "hecho",
        "gold_articles": ["CPC:196", "CPC:203"], "confusion_pair": "falso_hecho_art196_vs_queja_cot545",
        "text": (
            "EN LO PRINCIPAL: Ocurre ante tribunal de alzada por concesión improcedente de apelación. OTROSÍ: Certificado.\n\n"
            "ILTMA. CORTE DE APELACIONES DE VALDIVIA\n\n"
            "Bárbara Morales Soto, abogada, por la parte demandante en causa Rol C-1409-2024 del 1° Juzgado Civil de Valdivia, "
            "a US. Iltma. digo:\n"
            "El tribunal inferior concedió una apelación expresamente improcedente en contra de un mero decreto de trámite "
            "no apelable según el artículo 188 del CPC. Ejerciendo la vía procesal ordinaria establecida en el artículo 196 "
            "en relación con el artículo 203 del Código de Procedimiento Civil, solicito a US. Iltma. declarar improcedente "
            "la apelación concedida.\n"
            "POR TANTO, ruego a US. Iltma. acoger esta presentación conforme al artículo 196 del CPC."
        ),
    },

    # =========================================================================
    # 12. recurso_extraordinario (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C12-S01", "split": "dev", "tier": "standard",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_forma",
        "gold_articles": ["CPC:768", "CPC:170", "CPC:772"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone recurso de casación en la forma contra sentencia definitiva (art. 768 N° 5 CPC). "
            "OTROSÍ: Patrocinio de abogado habilitado (art. 772 inc. final CPC).\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Felipe Morales Garrido, abogado habilitado para el ejercicio de la profesión, por la demandada Inversiones "
            "Andes SpA, en juicio ordinario Rol C-3108-2023, a US. digo:\n"
            "Dentro de plazo legal, vengo en deducir recurso de casación en la forma para ante la Iltma. Corte de Apelaciones "
            "de Santiago, fundado en la causal del artículo 768 N° 5 del Código de Procedimiento Civil en relación con el "
            "artículo 170 N° 4 del mismo Código, por haber sido pronunciada la sentencia definitiva con omisión absoluta de "
            "las consideraciones de hecho y de derecho que sirven de fundamento al fallo.\n"
            "POR TANTO, ruego a US. conceder el recurso de casación en la forma a fin de invalidar el fallo y dictar "
            "sentencia de reemplazo."
        ),
    },
    {
        "id": "C12-S02", "split": "test", "tier": "standard",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_fondo",
        "gold_articles": ["CPC:767", "CPC:772"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone recurso de casación en el fondo para ante la Excma. Corte Suprema (art. 767 CPC). "
            "OTROSÍ: Asume patrocinio.\n\n"
            "ILTMA. CORTE DE APELACIONES DE SANTIAGO\n\n"
            "Carolina Paredes Muñoz, abogada habilitada, por la parte demandante en causa Rol Ingreso Corte 6102-2024, "
            "a US. Iltma. respetuosamente digo:\n"
            "Dentro del término de quince días desde la notificación de la sentencia definitiva inapelable de segunda "
            "instancia, deduzco recurso de casación en el fondo conforme a los artículos 767, 770 y 772 del Código de "
            "Procedimiento Civil, señalando expresamente la infracción de ley cometida respecto de los artículos 1489 y 1545 "
            "del Código Civil y la forma sustancial en que dicha infracción influyó en lo dispositivo del fallo.\n"
            "POR TANTO, ruego a US. Iltma. conceder el recurso de casación en el fondo y elevar los autos a la Excma. Corte Suprema."
        ),
    },
    {
        "id": "C12-S03", "split": "test", "tier": "standard",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "queja",
        "gold_articles": ["COT:545", "COT:548"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone recurso de queja disciplinaria contra árbitro arbitrador (art. 545 COT). "
            "OTROSÍ: Acompaña certificado del art. 548 del COT y solicita orden de no innovar.\n\n"
            "ILTMA. CORTE DE APELACIONES DE SANTIAGO\n\n"
            "Sebastián Contreras Leiva, abogado, por Comercializadora Pacífico Norte SpA, a US. Iltma. respetuosamente digo:\n"
            "Dentro del plazo fatal de cinco días hábiles y cumpliendo las exigencias del artículo 548 del Código Orgánico "
            "de Tribunales, deduzco recurso de queja conforme al artículo 545 del COT en contra del juez árbitro arbitrador "
            "que dictó sentencia definitiva de única instancia —no susceptible de ningún recurso ordinario ni extraordinario— "
            "incurriendo en falta o abuso grave al condenar sin considerar prueba documental decisiva.\n"
            "POR TANTO, ruego a US. Iltma. acoger el recurso de queja, invalidar el fallo abusivo y aplicar medidas disciplinarias."
        ),
    },
    {
        "id": "C12-S04", "split": "test", "tier": "standard",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_forma",
        "gold_articles": ["CPC:768"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Deduce recurso de casación en la forma por ultra petita (art. 768 N° 4 del CPC). "
            "OTROSÍ: Patrocinio.\n\n"
            "ILTMA. CORTE DE APELACIONES DE CONCEPCIÓN\n\n"
            "Rodrigo Riffo Sandoval, abogado habilitado, por la demandada Forestal del Sur S.A., en autos Rol Corte "
            "2115-2024, a US. Iltma. digo:\n"
            "Interpongo recurso de casación en la forma para ante la Excma. Corte Suprema fundado en la causal del artículo "
            "768 N° 4 del Código de Procedimiento Civil, por haber sido dada la sentencia de segunda instancia en ultra "
            "petita, otorgando indemnización por lucro cesante jamás pedido en la demanda ni sometido a discusión.\n"
            "POR TANTO, ruego a US. Iltma. elevar los antecedentes para que el tribunal ad quem invalide la sentencia recurrida."
        ),
    },
    {
        "id": "C12-S05", "split": "test", "tier": "standard",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_fondo",
        "gold_articles": ["CPC:767", "CPC:772"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone recurso de casación en el fondo por errónea aplicación de normas de prescripción. "
            "OTROSÍ: Patrocinio de abogado habilitado.\n\n"
            "ILTMA. CORTE DE APELACIONES DE VALPARAÍSO\n\n"
            "Daniela Soto Mardones, abogada habilitada, por la parte ejecutada en causa Rol Corte 1882-2024, digo:\n"
            "Conforme a los artículos 767 y 772 del Código de Procedimiento Civil, deduzco recurso de casación en el fondo "
            "contra la sentencia definitiva de segunda instancia que revocó el acogimiento de la prescripción, denunciando "
            "infracción directa de los artículos 2514, 2515 y 2503 del Código Civil con influencia sustancial en lo dispositivo.\n"
            "POR TANTO, ruego a US. Iltma. conceder el recurso de casación en el fondo para ante la Excma. Corte Suprema."
        ),
    },
    {
        "id": "C12-S06", "split": "test", "tier": "standard",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "queja",
        "gold_articles": ["COT:545", "COT:548"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Recurso de queja por falta o abuso grave en sentencia interlocutoria que pone fin al juicio. "
            "OTROSÍ: Acompaña certificado de secretario.\n\n"
            "EXCMA. CORTE SUPREMA\n\n"
            "Gonzalo Ibáñez Prado, abogado, por Inmobiliaria Los Robles SpA, a V.E. respetuosamente digo:\n"
            "En contra de los Ministros de la 4ª Sala de la Iltma. Corte de Apelaciones que dictaron la resolución "
            "interlocutoria que declaró abandonado el recurso sin que proceda en su contra recurso ordinario ni extraordinario "
            "alguno, vengo en interponer recurso de queja conforme a los artículos 545 y 548 del Código Orgánico de Tribunales "
            "por falta o abuso grave consistente en desconocer texto legal expreso.\n"
            "POR TANTO, ruego a V.E. acoger el recurso de queja y dejar sin efecto la resolución recurrida."
        ),
    },
    {
        "id": "C12-B01", "split": "dev", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_forma",
        "gold_articles": ["CPC:768"], "confusion_pair": "casacion_forma_768_n7_vs_apelacion",
        "text": (
            "EN LO PRINCIPAL: Deduce recurso de invalidación contra sentencia definitiva. OTROSÍ: Patrocinio del art. 772.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Andrés Villarroel Peña, abogado habilitado, por la parte demandada en autos ordinarios Rol C-5220-2023, digo:\n"
            "Sin interponer recurso ordinario de enmienda, solicito la invalidación formal de la sentencia definitiva "
            "invocando expresamente la causal del numeral 7° del artículo 768 del Código de Procedimiento Civil, toda vez "
            "que el fallo contiene decisiones abiertamente contradictorias al rechazar la resolución contractual y al mismo "
            "tiempo ordenar restituir el precio pagado.\n"
            "POR TANTO, ruego a US. conceder este recurso de derecho estricto conforme al artículo 768 N° 7 del CPC."
        ),
    },
    {
        "id": "C12-B02", "split": "test", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "queja",
        "gold_articles": ["COT:545", "COT:548"], "confusion_pair": "queja_cot545_vs_recurso_hecho_vs_casacion",
        "text": (
            "EN LO PRINCIPAL: Impugna resolución inapelable por falta o abuso grave de los jueces recurridos. "
            "OTROSÍ: Certificado de fecha y orden de no innovar.\n\n"
            "EXCMA. CORTE SUPREMA\n\n"
            "Paula Mendoza Quiroga, abogada, por Servicios Portuarios del Norte SpA, a V.E. respetuosamente digo:\n"
            "Habiendo la sala recurrida dictado una sentencia interlocutoria que pone término al juicio e hace imposible "
            "su continuación, y no procediendo contra ella ningún recurso ordinario ni extraordinario, vengo dentro de "
            "quinto día hábil en deducir la acción disciplinaria y correctiva consagrada en los artículos 545 y 548 del "
            "Código Orgánico de Tribunales, acreditando falta o abuso grave por interpretación contra texto legal expreso.\n"
            "POR TANTO, ruego a V.E. acoger esta presentación conforme al artículo 545 del COT y enmendar la falta grave."
        ),
    },
    {
        "id": "C12-B03", "split": "test", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_fondo",
        "gold_articles": ["CPC:767", "CPC:772"], "confusion_pair": "casacion_fondo_767_vs_casacion_forma_768",
        "text": (
            "EN LO PRINCIPAL: Deduce recurso de derecho estricto por infracción de ley sustantiva. OTROSÍ: Patrocinio.\n\n"
            "ILTMA. CORTE DE APELACIONES DE TEMUCO\n\n"
            "Martín Delgado Reyes, abogado habilitado, por la demandante en causa Rol Corte 1190-2024, a US. Iltma. digo:\n"
            "No denunciando vicios de forma ni omisión de trámites esenciales del artículo 768, sino exclusivamente errores "
            "de derecho que influyeron sustancialmente en lo dispositivo de la sentencia definitiva inapelable de segunda "
            "instancia —al vulnerar los artículos 1698 y 1700 del Código Civil como leyes reguladoras de la prueba—, "
            "deduzco la impugnación prevista en los artículos 767 y 772 del Código de Procedimiento Civil para ante la "
            "Excma. Corte Suprema.\n"
            "POR TANTO, ruego a US. Iltma. declarar admisible este recurso del artículo 767 del CPC y elevar los autos."
        ),
    },
    {
        "id": "C12-B04", "split": "test", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_forma",
        "gold_articles": ["CPC:768", "CPC:795"], "confusion_pair": "casacion_forma_768_n9_vs_incidente_nulidad",
        "text": (
            "EN LO PRINCIPAL: Pide nulidad de sentencia definitiva por omisión de trámite esencial. OTROSÍ: Patrocinio.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Camila Herrera Bustamante, abogada habilitada, por la parte demandada en autos Rol C-4801-2023, a US. digo:\n"
            "Ya dictada y notificada la sentencia definitiva de primera instancia —desasido por tanto el tribunal—, vengo "
            "en recurrir ante el superior jerárquico invocando expresamente el numeral 9° del artículo 768 en relación con "
            "el artículo 795 N° 3 del Código de Procedimiento Civil, por haberse omitido el trámite esencial del recibimiento "
            "de la causa a prueba existiendo hechos sustanciales, pertinentes y controvertidos.\n"
            "POR TANTO, ruego a US. conceder este recurso conforme al artículo 768 N° 9 del CPC y elevar los autos."
        ),
    },
    {
        "id": "C12-B05", "split": "test", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_forma",
        "gold_articles": ["CPC:768"], "confusion_pair": "casacion_forma_768_n2_vs_implicancia_cot",
        "text": (
            "EN LO PRINCIPAL: Solicita invalidación de fallo dictado con concurrencia de juez legalmente implicado.\n\n"
            "ILTMA. CORTE DE APELACIONES DE VALPARAÍSO\n\n"
            "Javier Morales Pavez, abogado habilitado, por la parte demandante en causa Rol Corte 3011-2024, digo:\n"
            "Habiéndose pronunciado sentencia definitiva con la concurrencia de un magistrado cuya implicancia legal "
            "constaba en autos, y no correspondiendo ya un incidente previo de inhabilidad ante un fallo ejecutoriable, "
            "deduzco para ante la Excma. Corte Suprema el recurso de derecho estricto fundado en la causal del numeral 2° "
            "del artículo 768 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. Iltma. conceder el recurso conforme al artículo 768 N° 2 del CPC."
        ),
    },
    {
        "id": "C12-B06", "split": "test", "tier": "borderline",
        "gold_label": "recurso_extraordinario", "gold_sublabel": "casacion_fondo",
        "gold_articles": ["CPC:767", "CPC:772"], "confusion_pair": "casacion_fondo_vs_apelacion",
        "text": (
            "EN LO PRINCIPAL: Interpone recurso ante la Corte Suprema por falsa aplicación de ley civil. OTROSÍ: Patrocinio.\n\n"
            "ILTMA. CORTE DE APELACIONES DE ANTOFAGASTA\n\n"
            "Verónica Núñez Bravo, abogada habilitada, por la parte demandada en causa Rol Corte 918-2024, a US. Iltma. digo:\n"
            "Contra la sentencia definitiva pronunciada por esta Corte de Apelaciones, deduzco la impugnación consagrada "
            "en el artículo 767 del Código de Procedimiento Civil, denunciando falsa aplicación del artículo 2314 del "
            "Código Civil al condenar por responsabilidad aquiliana existiendo vínculo contractual vigente entre las partes, "
            "cumpliendo el patrocinio de abogado habilitado exigido en el artículo 772.\n"
            "POR TANTO, ruego a US. Iltma. elevar los autos a la Excma. Corte Suprema para invalidar el fallo y dictar "
            "sentencia de reemplazo."
        ),
    },
]
