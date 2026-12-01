"""Hand-crafted synthetic Chilean judicial filings (Classes 1-6, 12 cases each = 72 cases).
Zero real PII. Split deterministically: 2 dev (1 standard + 1 borderline) + 10 test (5 standard + 5 borderline) per class.
"""

from __future__ import annotations

CASES_PART_1: list[dict] = [
    # =========================================================================
    # 1. demanda_declarativa (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C01-S01", "split": "dev", "tier": "standard",
        "gold_label": "demanda_declarativa", "gold_sublabel": "ordinaria",
        "gold_articles": ["CPC:254", "CC:1489", "CC:1556"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda en juicio ordinario de resolución de contrato con indemnización de perjuicios. "
            "PRIMER OTROSÍ: Acompaña documentos. SEGUNDO OTROSÍ: Patrocinio y poder.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Matías Valdivia Contreras, abogado, en representación de Inversiones Araucanía SpA, ambos domiciliados en "
            "Av. Apoquindo N° 4100, oficina 802, Las Condes, a US. respetuosamente digo:\n"
            "Que vengo en interponer demanda en juicio ordinario de mayor cuantía de resolución de contrato de compraventa "
            "de maquinaria industrial con indemnización de perjuicios, en contra de Maestranza del Maule Ltda., representada "
            "por don Sergio Alarcón Peña, domiciliados en Av. Vicuña Mackenna N° 2340, San Joaquín. Con fecha 12 de marzo "
            "de 2024 celebramos contrato bilateral de compraventa por $48.000.000, habiendo mi representada pagado el 70% "
            "del precio sin que la demandada entregara el bien en el plazo pactado. Conforme a los artículos 1489 y 1556 "
            "del Código Civil y 254 del Código de Procedimiento Civil, corresponde declarar resuelto el contrato y condenar "
            "al pago de daño emergente y lucro cesante.\n"
            "POR TANTO, ruego a US. tener por interpuesta demanda en juicio ordinario, acogerla en todas sus partes y "
            "declarar la resolución del contrato con costas."
        ),
    },
    {
        "id": "C01-S02", "split": "test", "tier": "standard",
        "gold_label": "demanda_declarativa", "gold_sublabel": "ordinaria",
        "gold_articles": ["CPC:254", "CC:2314", "CC:2329"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda de indemnización de perjuicios en juicio ordinario de mayor cuantía. "
            "OTROSÍ: Acompaña documentos.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Paula Mendoza Quiroga, enfermera, domiciliada en calle Blanco N° 915, Valparaíso, a US. respetuosamente digo:\n"
            "Deduzco demanda civil de indemnización de perjuicios por responsabilidad extracontractual en contra de "
            "Transportes Litoral S.A., representada por don Rodrigo Ibáñez Soto, domiciliados en Av. España N° 1820. "
            "El 4 de agosto de 2024 un vehículo de la demandada colisionó mi automóvil estacionado por conducción imprudente "
            "de su dependiente, causando daños avaluados en $11.400.000 más daño moral por $6.000.000. Fundo esta acción "
            "en los artículos 2314, 2320 y 2329 del Código Civil y en el artículo 254 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. tener por interpuesta demanda ordinaria de indemnización de perjuicios y acogerla con costas."
        ),
    },
    {
        "id": "C01-S03", "split": "test", "tier": "standard",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680", "CPC:254"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda en procedimiento sumario sobre constitución de servidumbre legal de tránsito. "
            "OTROSÍ: Acompaña plano e inscripción de dominio.\n\n"
            "S.J.L. EN LO CIVIL DE TALCA\n\n"
            "Héctor Riquelme Saavedra, agricultor, domiciliado en Parcela 14, sector San Clemente, Talca, a US. digo:\n"
            "Que en conformidad al artículo 680 N° 2 del Código de Procedimiento Civil, interpongo demanda en juicio sumario "
            "de constitución de servidumbre legal de tránsito en contra de Agrícola Las Encinas Ltda., propietaria del predio "
            "sirviente colindante. Mi inmueble carece de toda comunicación con el camino público indispensable para su "
            "explotación agrícola, cumpliéndose los presupuestos del artículo 847 del Código Civil.\n"
            "POR TANTO, ruego a US. citar a las partes a comparendo de estilo bajo procedimiento sumario y constituir la "
            "servidumbre solicitada, con costas."
        ),
    },
    {
        "id": "C01-S04", "split": "test", "tier": "standard",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda de cobro de honorarios profesionales en juicio sumario. "
            "OTROSÍ: Acompaña boletas e informes.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Javiera Espinoza Leal, arquitecta, domiciliada en calle O'Higgins N° 640, Concepción, a US. respetuosamente digo:\n"
            "Vengo en deducir demanda en juicio sumario de cobro de honorarios en contra de Inmobiliaria Sur Austral SpA, "
            "representada por don Marcelo Cárdenas Vera, por la suma de $9.800.000 correspondientes al diseño estructural "
            "y tramitación de permiso de edificación del proyecto Mirador del Parque, servicios íntegramente prestados fuera "
            "de juicio. De conformidad con el artículo 680 N° 3 del Código de Procedimiento Civil, corresponde tramitar esta "
            "acción conforme a las reglas del procedimiento sumario.\n"
            "POR TANTO, ruego a US. tener por interpuesta la demanda sumaria, citar a audiencia de contestación y conciliación "
            "y condenar a la demandada al pago de los honorarios adeudados con reajustes, intereses y costas."
        ),
    },
    {
        "id": "C01-S05", "split": "test", "tier": "standard",
        "gold_label": "demanda_declarativa", "gold_sublabel": "ordinaria",
        "gold_articles": ["CPC:254", "CC:889"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda reivindicatoria en juicio ordinario de mayor cuantía. "
            "OTROSÍ: Acompaña copia de inscripción de dominio vigente.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Claudia Araya Morales, comerciante, domiciliada en Av. Balmaceda N° 1550, La Serena, a US. digo:\n"
            "Interpongo demanda ordinaria reivindicatoria en contra de don Esteban Cortés Fuentes, actual poseedor sin título "
            "del inmueble ubicado en Pasaje Los Aromos N° 212, inscrito a mi nombre a fojas 1420 N° 980 del Registro de "
            "Propiedad del Conservador de Bienes Raíces de La Serena del año 2019. Conforme a los artículos 889 y siguientes "
            "del Código Civil y artículo 254 del CPC, corresponde ordenar la restitución del predio singularizado.\n"
            "POR TANTO, ruego a US. acoger la demanda reivindicatoria y condenar al demandado a restituir el inmueble."
        ),
    },
    {
        "id": "C01-S06", "split": "test", "tier": "standard",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda en juicio sumario de declaración de obligación de rendir cuenta. "
            "OTROSÍ: Acompaña contrato de mandato.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Rodrigo Navarrete Pino, médico, domiciliado en Av. Alemania N° 780, Temuco, a US. respetuosamente digo:\n"
            "Que deduzco demanda en procedimiento sumario en contra de don Luis Felipe Jara Gómez, a fin de que se declare "
            "su obligación legal y contractual de rendir cuenta documentada de la administración de mi cartera de arriendos "
            "ejercida entre 2021 y 2024 en virtud de mandato general. Al tenor del artículo 680 N° 8 del Código de Procedimiento "
            "Civil, persiguiéndose únicamente la declaración de la obligación de rendir cuenta, rige el procedimiento sumario.\n"
            "POR TANTO, ruego a US. tener por deducida la demanda, citar a comparendo y declarar la obligación de rendir cuenta."
        ),
    },
    {
        "id": "C01-B01", "split": "dev", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "ordinaria",
        "gold_articles": ["CC:1682", "CC:1683", "CPC:254"], "confusion_pair": "nulidad_sustantiva_vs_nulidad_procesal",
        "text": (
            "EN LO PRINCIPAL: Solicita declaración de nulidad absoluta. OTROSÍ: Acompaña escritura pública.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Fernanda Lagos Retamal, contadora, domiciliada en calle Huérfanos N° 1117, Santiago, a US. respetuosamente digo:\n"
            "Comparezco solicitando se declare la nulidad absoluta del contrato de compraventa de bien raíz celebrado por "
            "escritura pública de 15 de octubre de 2023 entre mi padre fallecido y Comercializadora Norte Sur SpA, por "
            "concurrir objeto ilícito y falta de solemnidad esencial en la autorización notarial. Siendo parte con interés "
            "actual en la herencia, invoco expresamente los artículos 1681, 1682 y 1683 del Código Civil, cumpliendo con "
            "todas las menciones del artículo 254 del CPC para que se tramite conforme al procedimiento declarativo general "
            "y se ordene cancelar la inscripción conservatoria vigente.\n"
            "POR TANTO, ruego a US. dar traslado a la contraparte y en definitiva declarar la nulidad absoluta del referido contrato."
        ),
    },
    {
        "id": "C01-B02", "split": "test", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680", "CC:2515"], "confusion_pair": "accion_ordinaria_convertida_vs_ejecutiva",
        "text": (
            "EN LO PRINCIPAL: Deduce acción judicial de cobro de pagaré. OTROSÍ: Acompaña documento original.\n\n"
            "S.J.L. EN LO CIVIL DE VIÑA DEL MAR\n\n"
            "Andrés Salgado Peñailillo, abogado, en representación de Cooperativa Financiera del Pacífico, domiciliado en "
            "Av. Libertad N° 1050, Viña del Mar, a US. digo:\n"
            "Don Ignacio Palma Herrera suscribió el 10 de enero de 2021 un pagaré por $18.500.000 con vencimiento el 10 de "
            "enero de 2022, el cual se encuentra íntegramente impago. Habiendo transcurrido más de tres años desde que la "
            "obligación se hizo exigible, pero menos de cinco años, mi parte deduce expresamente la acción contemplada en el "
            "numeral 7° del artículo 680 del Código de Procedimiento Civil, en relación directa con el inciso segundo del "
            "artículo 2515 del Código Civil, a fin de que se declare la existencia de la deuda y se condene al demandado a "
            "su pago íntegro, sin solicitar mandamiento de ejecución ni embargo.\n"
            "POR TANTO, ruego a US. tener por deducida la demanda, citar a audiencia conforme a la regla del citado artículo 680 "
            "y condenar al demandado al pago de $18.500.000 más reajustes e intereses."
        ),
    },
    {
        "id": "C01-B03", "split": "test", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "ordinaria",
        "gold_articles": ["CC:1682", "CC:1684", "CPC:254"], "confusion_pair": "nulidad_sustantiva_vs_nulidad_procesal",
        "text": (
            "EN LO PRINCIPAL: Pide rescisión y nulidad de acto que indica. OTROSÍ: Acompaña antecedentes.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Marcela Villalobos Tapia, profesora, domiciliada en Av. Argentina N° 1420, Antofagasta, a US. respetuosamente digo:\n"
            "Vengo en solicitar que se declare rescindido y nulo el contrato de cesión de derechos hereditarios suscrito el "
            "20 de mayo de 2024 con don Patricio Herrera Díaz, por haber mediado dolo determinante en el consentimiento al "
            "ocultarse dos inmuebles del acervo partible. Conforme a los artículos 1458, 1682 inciso final y 1684 del Código "
            "Civil, ejerzo la acción rescisoria dentro del cuadrienio legal en sede declarativa ordinaria (art. 254 CPC), "
            "contra el cesionario ya individualizado.\n"
            "POR TANTO, ruego a US. tener por interpuesta esta acción rescisoria, conferir traslado para contestar y declarar "
            "la nulidad relativa del contrato."
        ),
    },
    {
        "id": "C01-B04", "split": "test", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680", "CC:2236"], "confusion_pair": "sumaria_deposito_vs_ejecutiva",
        "text": (
            "EN LO PRINCIPAL: Solicita restitución e indemnización por vía rápida. OTROSÍ: Acompaña recibos.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Cristián Ojeda Barrientos, comerciante, domiciliado en calle Varas N° 510, Puerto Montt, a US. digo:\n"
            "Con ocasión del incendio que afectó mi bodega el 2 de febrero de 2025, debí entregar de urgencia 120 cajas de "
            "insumos médicos en custodia a Bodegajes Australes Ltda., sin posibilidad de elegir libremente al depositario. "
            "Habiendo requerido su devolución sin éxito, vengo en iniciar el procedimiento contemplado en el artículo 680 "
            "N° 6 del CPC en relación con el artículo 2236 del CC, solicitando se cite a las partes a comparendo y se condene "
            "a la demandada a restituir las especies o su valor de $14.200.000.\n"
            "POR TANTO, ruego a US. tramitar la presente acción conforme a las normas invocadas y acogerla con costas."
        ),
    },
    {
        "id": "C01-B05", "split": "test", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "ordinaria",
        "gold_articles": ["CC:1489", "CC:1545", "CPC:254"], "confusion_pair": "cumplimiento_forzado_ordinario_vs_ejecutiva",
        "text": (
            "EN LO PRINCIPAL: Solicita cumplimiento forzado de contrato de promesa. OTROSÍ: Acompaña instrumento privado.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Diego Fuentes Bustos, ingeniero, domiciliado en Av. Millán N° 330, Rancagua, a US. respetuosamente digo:\n"
            "Por instrumento privado de 8 de abril de 2024 celebré promesa de compraventa de parcela con don Tomás Muñoz "
            "Céspedes, cumpliendo todos los requisitos del artículo 1554 del Código Civil. Habiendo vencido el plazo para "
            "otorgar la escritura definitiva sin que el promitente vendedor concurra a notaría, y no constando la obligación "
            "en título ejecutivo, vengo en demandar el cumplimiento forzado del contrato con indemnización de perjuicios al "
            "tenor de los artículos 1489 y 1553 del Código Civil, sujeto a las reglas del Libro Segundo del CPC (art. 254).\n"
            "POR TANTO, ruego a US. tener por interpuesta la demanda y condenar al demandado a suscribir el contrato prometido."
        ),
    },
    {
        "id": "C01-B06", "split": "test", "tier": "borderline",
        "gold_label": "demanda_declarativa", "gold_sublabel": "sumaria",
        "gold_articles": ["CPC:680", "CC:945"], "confusion_pair": "sumaria_pozo_vs_medida_precautoria",
        "text": (
            "EN LO PRINCIPAL: Acciona para hacer cegar obra subterránea en predio vecino. OTROSÍ: Acompaña peritaje.\n\n"
            "S.J.L. EN LO CIVIL DE OVALLE\n\n"
            "Lorena Castillo Pizarro, agricultora, domiciliada en Camino a Sotaquí Km 6, Ovalle, a US. digo:\n"
            "Mi vecino don Mario Vega Santander excavó un pozo profundo a tres metros del deslinde sin utilidad agrícola "
            "alguna para su predio, con el solo efecto de mermar el caudal de mi noria inscrita. Al tenor expreso del "
            "artículo 680 N° 9 del Código de Procedimiento Civil y del artículo 945 del Código Civil, deduzco la acción "
            "declarativa correspondiente para que, previa audiencia de estilo, se ordene cegar definitivamente dicho pozo.\n"
            "POR TANTO, ruego a US. dar curso a esta demanda y ordenar al demandado cegar el pozo a su costa."
        ),
    },

    # =========================================================================
    # 2. demanda_ejecutiva (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C02-S01", "split": "dev", "tier": "standard",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437", "CPC:441"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda ejecutiva de obligación de dar y solicita mandamiento de ejecución y embargo. "
            "PRIMER OTROSÍ: Acompaña pagaré y custodia. SEGUNDO OTROSÍ: Señala bienes para la traba del embargo.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Felipe Morales Garrido, abogado, en representación de Banco del Sur S.A., domiciliado en calle Bandera N° 200, "
            "Santiago, a US. respetuosamente digo:\n"
            "Consta del pagaré N° 884210 suscrito ante notario por don Alejandro Tapia Ruz el 15 de junio de 2024 que éste "
            "se obligó a pagar $24.500.000 en 24 cuotas mensuales, pactándose cláusula de aceleración. El deudor incurrió "
            "en mora desde la cuota N° 5, adeudando un capital líquido y actualmente exigible de $19.800.000. El instrumento "
            "trae aparejada ejecución conforme al artículo 434 N° 4 inciso 2° del CPC y la acción no está prescrita.\n"
            "POR TANTO, con arreglo a los artículos 434, 437 y 441 del Código de Procedimiento Civil, ruego a US. despachar "
            "mandamiento de ejecución y embargo por $19.800.000 más intereses y costas."
        ),
    },
    {
        "id": "C02-S02", "split": "test", "tier": "standard",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda ejecutiva fundada en copia autorizada de escritura pública. "
            "OTROSÍ: Acompaña escritura y designa depositario provisional.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Carolina Paredes Muñoz, abogada, por Financiera Biobío S.A., domiciliada en calle Colo-Colo N° 379, Concepción, "
            "a US. digo:\n"
            "Por escritura pública de mutuo otorgada el 3 de noviembre de 2023 ante el Notario Público de Concepción, "
            "Inversiones Penco Ltda. reconoció adeudar UF 1.250 pagaderas en cuotas trimestrales. Encontrarse vencida e "
            "impaga la obligación, y constituyendo la copia autorizada de escritura pública título ejecutivo perfecto según "
            "el artículo 434 N° 2 del CPC, deduzco demanda ejecutiva de obligación de dar.\n"
            "POR TANTO, ruego a US. despachar mandamiento de ejecución y embargo contra la ejecutada por el equivalente en "
            "pesos de UF 1.250 más intereses y costas."
        ),
    },
    {
        "id": "C02-S03", "split": "test", "tier": "standard",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "hacer_no_hacer",
        "gold_articles": ["CPC:530", "CPC:531", "CPC:532"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda ejecutiva de obligación de hacer (suscripción de escritura pública). "
            "OTROSÍ: Acompaña sentencia ejecutoriada.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Sebastián Contreras Leiva, abogado, en representación de doña Rosa Elena Vidal, domiciliado en Moneda N° 970, "
            "piso 9, Santiago, a US. digo:\n"
            "Por sentencia definitiva firme y ejecutoriada dictada en causa Rol C-4120-2023, se condenó a Inmobiliaria "
            "Los Andes SpA a suscribir la escritura pública definitiva de compraventa del departamento 402 dentro de décimo "
            "día, sin que haya cumplido. Fundado en título ejecutivo perfecto (art. 434 N° 1 CPC) y en los artículos 530, "
            "531 y 532 del CPC, deduzco demanda ejecutiva de obligación de hacer.\n"
            "POR TANTO, ruego a US. despachar mandamiento de ejecución apercibiendo a la ejecutada para suscribir la escritura "
            "dentro del plazo que US. fije, bajo apercibimiento de suscribirla el tribunal en su representación."
        ),
    },
    {
        "id": "C02-S04", "split": "test", "tier": "standard",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437", "CPC:438"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda ejecutiva basada en acta de avenimiento aprobada judicialmente. "
            "OTROSÍ: Acompaña copia autorizada y pide embargo.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Gonzalo Riffo Sandoval, abogado, por Distribuidora Arauco Ltda., domiciliado en calle Claro Solar N° 835, Temuco, "
            "a US. digo:\n"
            "En causa anterior Rol C-901-2024 las partes suscribieron acta de avenimiento pasada ante tribunal competente y "
            "autorizada por ministro de fe, obligándose Comercializadora Villarrica SpA a pagar $12.000.000 el 15 de enero "
            "de 2025. Habiéndose incumplido el pago y teniendo dicho instrumento mérito ejecutivo conforme al artículo 434 "
            "N° 3 del CPC, vengo en demandar ejecutivamente.\n"
            "POR TANTO, ruego a US. ordenar se despache mandamiento de ejecución y embargo por $12.000.000 con costas."
        ),
    },
    {
        "id": "C02-S05", "split": "test", "tier": "standard",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "hacer_no_hacer",
        "gold_articles": ["CPC:530", "CPC:544"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Demanda ejecutiva de obligación de no hacer (destrucción de obra ejecutada en contravención). "
            "OTROSÍ: Acompaña escritura pública de servidumbre.\n\n"
            "S.J.L. EN LO CIVIL DE VIÑA DEL MAR\n\n"
            "Verónica Núñez Bravo, abogada, por don Guillermo Rojas Silva, domiciliada en calle Arlegui N° 440, Viña del Mar, "
            "a US. digo:\n"
            "Consta en escritura pública inscrita de 14 de julio de 2022 que Sociedad Constructora Costa Verde SpA se obligó "
            "a no construir muros de más de dos metros en la franja poniente del lote B. Pese a ello, levantó un cierro de "
            "cuatro metros cuya demolición es perfectamente factible. Conforme a los artículos 434 N° 2, 530 y 544 del CPC "
            "y artículo 1555 del CC, deduzco demanda ejecutiva de obligación de no hacer.\n"
            "POR TANTO, ruego a US. despachar mandamiento de ejecución ordenando destruir la obra construida en contravención."
        ),
    },
    {
        "id": "C02-S06", "split": "test", "tier": "standard",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Interpone demanda ejecutiva por cobro de cheque protestado notificado judicialmente. "
            "OTROSÍ: Señala bienes y depositario.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Renato Alvayay Flores, abogado, en representación de Ferretería Industrial del Norte S.A., a US. digo:\n"
            "En gestión preparatoria ya concluida y ejecutoriada, se notificó judicialmente el protesto del cheque serie "
            "AB N° 442190 por $8.750.000 girado por don Nelson Pizarro Vera, sin que el girador consignara fondos ni tachara "
            "de falsa su firma dentro de tercero día. Perfeccionado así el título ejecutivo conforme al artículo 434 N° 4 "
            "del CPC, deduzco demanda ejecutiva de obligación de dar.\n"
            "POR TANTO, ruego a US. despachar mandamiento de ejecución y embargo por $8.750.000 más intereses y costas."
        ),
    },
    {
        "id": "C02-B01", "split": "dev", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437", "CPC:438"], "confusion_pair": "demanda_ejecutiva_vs_gestion_preparatoria",
        "text": (
            "EN LO PRINCIPAL: Deduce acción judicial de cobro de suma de dinero. OTROSÍ: Custodia título.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Camila Herrera Bustamante, abogada, en representación de Factoring Cordillera S.A., domiciliada en Nueva Tajamar "
            "N° 481, Las Condes, a US. respetuosamente digo:\n"
            "Con fecha 19 de septiembre de 2024, Logística Central Ltda. aceptó ante notario público —quien autorizó la firma "
            "del representante legal— la letra de cambio N° 3310 por $16.400.000 con vencimiento el 19 de noviembre de 2024. "
            "Siendo actualmente exigible, líquida y no prescrita, y concurriendo el supuesto del inciso segundo del número 4° "
            "del artículo 434 del CPC, no se requiere diligencia previa alguna para iniciar apremio directo conforme al "
            "artículo 437 del mismo cuerpo legal.\n"
            "POR TANTO, ruego a US. ordenar el requerimiento de pago inmediato y, no verificándose en el acto, trabar embargo "
            "sobre bienes suficientes de la deudora por $16.400.000 más reajustes, intereses y costas."
        ),
    },
    {
        "id": "C02-B02", "split": "test", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "hacer_no_hacer",
        "gold_articles": ["CPC:530", "CPC:531", "CPC:532"], "confusion_pair": "ejecutiva_hacer_vs_demanda_declarativa",
        "text": (
            "EN LO PRINCIPAL: Solicita cumplimiento forzado de contrato de promesa. OTROSÍ: Acompaña escritura pública.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Cristóbal Vera Santibáñez, abogado, por Inmobiliaria Altamira SpA, domiciliado en Isidora Goyenechea N° 3000, "
            "Las Condes, a US. digo:\n"
            "Por escritura pública de promesa de compraventa otorgada el 5 de mayo de 2024 ante la 18ª Notaría de Santiago, "
            "Inversiones El Roble Ltda. se obligó pura y simplemente a otorgar la compraventa definitiva del Lote 3 el día "
            "5 de noviembre de 2024, constando en la misma escritura todos los elementos esenciales del contrato prometido. "
            "Constando la obligación de hacer en copia autorizada de escritura pública (art. 434 N° 2 CPC) y siendo determinada "
            "y actualmente exigible, invoco expresamente los artículos 530, 531 y 532 del CPC para que se despache "
            "mandamiento ordenando al deudor suscribir el contrato dentro de 10 días, bajo apercibimiento de hacerlo el juez.\n"
            "POR TANTO, ruego a US. despachar el mandamiento referido conforme al Título II del Libro Tercero del CPC."
        ),
    },
    {
        "id": "C02-B03", "split": "test", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437", "CPC:438"], "confusion_pair": "ejecutiva_especie_vs_reivindicatoria",
        "text": (
            "EN LO PRINCIPAL: Solicita entrega forzada de especie mueble determinada. OTROSÍ: Acompaña sentencia firme.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Patricio Ahumada Rojas, abogado, por Maquinarias Elqui SpA, domiciliado en calle Prat N° 420, La Serena, digo:\n"
            "Por sentencia definitiva ejecutoriada en causa Rol C-1988-2023 se condenó a don Héctor Salinas a entregar a mi "
            "representada la retroexcavadora marca Komatsu serie K-99210 que obra actualmente en su poder. Habiendo "
            "transcurrido más de un año desde que la prestación se hizo exigible, deduzco apremio directo conforme a los "
            "artículos 434 N° 1, 437 y 438 N° 1 del Código de Procedimiento Civil para que se requiera la entrega inmediata "
            "de la especie debida o se proceda a su incautación y embargo.\n"
            "POR TANTO, ruego a US. despachar mandamiento conforme al artículo 438 N° 1 del CPC, con costas."
        ),
    },
    {
        "id": "C02-B04", "split": "test", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437"], "confusion_pair": "ejecutiva_confesion_previa_vs_gestion_preparatoria",
        "text": (
            "EN LO PRINCIPAL: Pide apremio por deuda confesada judicialmente. OTROSÍ: Designa bienes.\n\n"
            "S.J.L. EN LO CIVIL DE VALDIVIA\n\n"
            "Daniela Oyarzún Mancilla, abogada, por Comercial Los Ríos S.A., domiciliada en calle Picarte N° 412, Valdivia, "
            "a US. respetuosamente digo:\n"
            "Por resolución firme de fecha 12 de octubre de 2024 dictada en la gestión previa seguida ante este mismo tribunal, "
            "se tuvo por confesada la deuda de $11.200.000 respecto de don Claudio Barria Soto al no haber comparecido a la "
            "audiencia de rigor. Existiendo así confesión judicial perfecta según el artículo 434 N° 5 del Código de "
            "Procedimiento Civil, vengo en iniciar el procedimiento compulsivo del artículo 437 y siguientes del mismo Código.\n"
            "POR TANTO, ruego a US. despachar mandamiento de ejecución y embargo por $11.200.000 más intereses y costas."
        ),
    },
    {
        "id": "C02-B05", "split": "test", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "hacer_no_hacer",
        "gold_articles": ["CPC:530", "CPC:536", "CPC:544"], "confusion_pair": "ejecutiva_no_hacer_vs_precautoria",
        "text": (
            "EN LO PRINCIPAL: Solicita ejecución de prohibición pactada en escritura pública. OTROSÍ: Acompaña título.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Álvaro Soto Domínguez, abogado, por Edificio Parque Oriente, domiciliado en Av. Providencia N° 1650, digo:\n"
            "En escritura pública de transacción de 4 de abril de 2024, el propietario del local 1 se obligó a no instalar "
            "ductos de ventilación en el muro común norte. Habiendo vulnerado dicha obligación de abstención y siendo posible "
            "destruir la obra ejecutada, solicito a US. dar aplicación al artículo 544 en relación con los artículos 530 y "
            "536 del Código de Procedimiento Civil, despachando mandamiento para que el ejecutado retire el ducto dentro de "
            "quinto día o se autorice a mi parte a destruirlo a sus expensas.\n"
            "POR TANTO, ruego a US. despachar el mandamiento correspondiente con costas."
        ),
    },
    {
        "id": "C02-B06", "split": "test", "tier": "borderline",
        "gold_label": "demanda_ejecutiva", "gold_sublabel": "obligacion_dar",
        "gold_articles": ["CPC:434", "CPC:437", "CPC:441"], "confusion_pair": "ejecutiva_escritura_vs_ordinaria",
        "text": (
            "EN LO PRINCIPAL: Deduce cobro de saldo de precio adeudado. OTROSÍ: Acompaña copia autorizada.\n\n"
            "S.J.L. EN LO CIVIL DE CHILLÁN\n\n"
            "Sofía Sandoval Vergara, abogada, en representación de Agrícola Ñuble S.A., domiciliada en calle 18 de Septiembre "
            "N° 520, Chillán, a US. digo:\n"
            "Consta en la cláusula tercera de la escritura pública de compraventa de 10 de enero de 2024 que la compradora "
            "Comercializadora del Valle SpA quedó adeudando un saldo de precio líquido de $32.000.000 pagadero el 10 de "
            "enero de 2025, obligación actualmente vencida y no prescrita. Sin perjuicio de las normas del Código Civil sobre "
            "compraventa (art. 1871 CC), mi representada opta por la vía compulsiva del Libro Tercero del CPC conforme a los "
            "artículos 434 N° 2, 437 y 441, requiriéndose el embargo inmediato de los inmuebles que se indican en el otrosí.\n"
            "POR TANTO, ruego a US. despachar mandamiento de ejecución y embargo por $32.000.000, intereses y costas."
        ),
    },

    # =========================================================================
    # 3. gestion_preparatoria (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C03-S01", "split": "dev", "tier": "standard",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "reconocer_firma_confesar_deuda",
        "gold_articles": ["CPC:435", "CPC:436"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita gestión preparatoria de la vía ejecutiva de citación a reconocer firma y confesar deuda. "
            "OTROSÍ: Acompaña instrumento privado.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Nicolás Bravo Cisternas, abogado, por Servicios Industriales Andes Ltda., domiciliado en calle Agustinas N° 1022, "
            "Santiago, a US. respetuosamente digo:\n"
            "Don Mauricio León Gallardo suscribió instrumento privado de reconocimiento de deuda el 18 de julio de 2024 por "
            "$6.400.000 sin autorización notarial de firma. Careciendo mi representada de título ejecutivo perfecto, vengo en "
            "solicitar conforme al artículo 435 del Código de Procedimiento Civil que se cite a la presencia judicial al "
            "deudor para que reconozca su firma y confiese la deuda, bajo el apercibimiento legal de tenerla por reconocida "
            "y confesada si no compareciere o diere respuestas evasivas.\n"
            "POR TANTO, ruego a US. fijar audiencia para la diligencia de reconocimiento de firma y confesión de deuda."
        ),
    },
    {
        "id": "C03-S02", "split": "test", "tier": "standard",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CPC:434"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita notificación judicial de protesto de cheque como gestión preparatoria de la vía ejecutiva. "
            "OTROSÍ: Acompaña cheque y acta de protesto.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Valentina Rojas Cortés, abogada, por Proveedora Marítima SpA, domiciliada en calle Prat N° 827, Valparaíso, digo:\n"
            "Don Raúl Espinoza Vera giró el cheque serie C-112045 del Banco Estado por $4.950.000, el cual fue protestado "
            "por falta de fondos el 22 de octubre de 2024. A fin de preparar la vía ejecutiva conforme al artículo 434 N° 4 "
            "del Código de Procedimiento Civil, vengo en solicitar se ordene notificar judicialmente el protesto del cheque "
            "al girador, bajo apercibimiento de quedar preparada la ejecución si no tacha de falsa su firma en el acto o "
            "dentro de tercero día.\n"
            "POR TANTO, ruego a US. ordenar la notificación judicial del protesto solicitada."
        ),
    },
    {
        "id": "C03-S03", "split": "test", "tier": "standard",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "reconocer_firma_confesar_deuda",
        "gold_articles": ["CPC:435"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Gestión preparatoria de citación a confesar deuda. OTROSÍ: Patrocinio y poder.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Ignacio Guzmán Orellana, comerciante, domiciliado en calle Barros Arana N° 780, Concepción, a US. digo:\n"
            "Entregué en préstamo a don Eduardo Pino Morales la suma de $5.000.000 transferidos a su cuenta corriente el "
            "10 de mayo de 2024, sin haberse suscrito pagaré ni escritura pública. Con el objeto de crear título ejecutivo "
            "conforme al artículo 435 del Código de Procedimiento Civil, solicito a US. citar a don Eduardo Pino Morales a "
            "la presencia judicial para que confiese adeudarme dicha suma, bajo el apercibimiento legal de tenerla por "
            "confesada en caso de inasistencia o respuestas evasivas.\n"
            "POR TANTO, ruego a US. acceder a la citación a confesar deuda y fijar día y hora de audiencia."
        ),
    },
    {
        "id": "C03-S04", "split": "test", "tier": "standard",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CPC:434"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Gestión preparatoria de notificación judicial de protesto de pagaré. "
            "OTROSÍ: Acompaña pagaré y acta de protesto notarial.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Daniela Soto Mardones, abogada, en representación de Leasing Nacional S.A., domiciliada en Huérfanos N° 835, "
            "Santiago, a US. digo:\n"
            "El pagaré N° 5012 por $9.200.000 suscrito por Transportes Cordillera Ltda. sin firma autorizada ante notario "
            "fue protestado por falta de pago mediante acta notarial de 5 de noviembre de 2024. Conforme al artículo 434 "
            "N° 4 del Código de Procedimiento Civil, vengo en solicitar se notifique judicialmente el protesto al representante "
            "legal de la suscriptora para preparar la vía ejecutiva.\n"
            "POR TANTO, ruego a US. ordenar la notificación judicial del protesto del pagaré acompañado."
        ),
    },
    {
        "id": "C03-S05", "split": "test", "tier": "standard",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CC:1377", "CPC:434"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita notificación judicial de títulos ejecutivos a los herederos del deudor difunto "
            "(art. 1377 del Código Civil). OTROSÍ: Acompaña escritura y certificado de defunción.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Esteban Valenzuela Reyes, abogado, por Cooperativa Agrícola Cachapoal, a US. respetuosamente digo:\n"
            "Don Jorge Morales Silva, deudor de mi representada en virtud de escritura pública de mutuo por $21.000.000, "
            "falleció el 4 de agosto de 2024 antes de iniciarse ejecución en su contra. En cumplimiento estricto del artículo "
            "1377 del Código Civil, solicito a US. ordenar la notificación judicial del título ejecutivo a sus herederos "
            "declarados en posesión efectiva, a fin de poder entablar la ejecución una vez transcurridos ocho días.\n"
            "POR TANTO, ruego a US. decretar la notificación judicial del título a los herederos individualizados."
        ),
    },
    {
        "id": "C03-S06", "split": "test", "tier": "standard",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CPC:438"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Gestión preparatoria de avaluación de especie debida (art. 438 N° 2 del CPC). "
            "OTROSÍ: Acompaña escritura pública de mutuo de especies.\n\n"
            "S.J.L. EN LO CIVIL DE TALCA\n\n"
            "Javiera Contreras Pizarro, abogada, por Molino del Centro S.A., domiciliada en 1 Sur N° 890, Talca, digo:\n"
            "Por escritura pública de 20 de marzo de 2024, Agrícola San Javier Ltda. se obligó a entregar 400 quintales de "
            "trigo candeal que hoy no existen en poder de la deudora. Conforme a los artículos 438 N° 2 y 438 inciso 2° "
            "del Código de Procedimiento Civil, solicito como gestión preparatoria de la ejecución que US. designe un perito "
            "para practicar la avaluación del valor en dinero de la especie debida.\n"
            "POR TANTO, ruego a US. designar perito avaluador para liquidar el título y habilitar la ejecución posterior."
        ),
    },
    {
        "id": "C03-B01", "split": "dev", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "reconocer_firma_confesar_deuda",
        "gold_articles": ["CPC:435", "CPC:436"], "confusion_pair": "cpc435_vs_cpc273_n5",
        "text": (
            "EN LO PRINCIPAL: Solicita citación judicial previa para reconocimiento de firma. OTROSÍ: Acompaña documento.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Tomás Alarcón Sepúlveda, abogado, por Comercializadora Pacífico Norte SpA, domiciliado en Estado N° 215, digo:\n"
            "Mi representada posee un pagaré privado sin autorización notarial por $7.800.000 suscrito por don Ricardo Núñez "
            "Poblete. No contando aún con título suficiente para iniciar ejecución, ocurro ante US. invocando expresamente "
            "los artículos 435 y 436 del Código de Procedimiento Civil para que se cite personalmente al suscriptor a la "
            "audiencia que el tribunal fije, bajo el apercibimiento de tener por reconocida la firma y preparada la ejecución "
            "si no comparece o entrega respuestas evasivas.\n"
            "POR TANTO, ruego a US. acceder a la citación solicitada con el apercibimiento del artículo 435 del CPC."
        ),
    },
    {
        "id": "C03-B02", "split": "test", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "reconocer_firma_confesar_deuda",
        "gold_articles": ["CPC:435", "CPC:436"], "confusion_pair": "cpc435_vs_cpc273_n5",
        "text": (
            "EN LO PRINCIPAL: Pide diligencia previa de reconocimiento de firma en instrumento privado. OTROSÍ: Custodia.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Andrea Muñoz Carrasco, abogada, por Ferretería Cautín Ltda., domiciliada en calle Bulnes N° 510, Temuco, digo:\n"
            "Solicito a US. ordenar la comparecencia de don Gabriel Sáez Orellana a objeto de reconocer la firma estampada "
            "en el documento privado de reconocimiento de saldo de cuenta mercantil por $4.300.000 de fecha 12 de septiembre "
            "de 2024. Fundamento esta petición exclusivamente en el artículo 435 del CPC, advirtiendo que de reconocerse la "
            "firma quedará preparada la ejecución aun cuando el citado niegue la deuda, al tenor del artículo 436 del CPC.\n"
            "POR TANTO, ruego a US. fijar día y hora de audiencia bajo el apercibimiento del artículo 435 del CPC."
        ),
    },
    {
        "id": "C03-B03", "split": "test", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CPC:434"], "confusion_pair": "gestion_protesto_vs_demanda_ejecutiva",
        "text": (
            "EN LO PRINCIPAL: Solicita actuación judicial previa respecto de letra de cambio impaga. OTROSÍ: Acompaña letra.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Leonardo Chávez Villegas, abogado, por Insumos Mineros Atacama SpA, a US. digo:\n"
            "La letra de cambio por $13.600.000 aceptada por Maestranza Calama Ltda. fue protestada por falta de pago sin "
            "protesto personal y sin firma autorizada ante notario. Aún no se solicita mandamiento de ejecución ni embargo; "
            "previamente, y conforme al inciso primero del numeral 4° del artículo 434 del CPC, solicito se ponga el protesto "
            "en conocimiento judicial del obligado para que dentro de tercero día pueda oponer tacha de falsedad de su firma.\n"
            "POR TANTO, ruego a US. disponer la notificación judicial del protesto al representante legal de la aceptante."
        ),
    },
    {
        "id": "C03-B04", "split": "test", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CC:1377"], "confusion_pair": "notificacion_herederos_cc1377_vs_demanda_ejecutiva",
        "text": (
            "EN LO PRINCIPAL: Solicita notificación judicial previa a sucesión hereditaria. OTROSÍ: Acompaña pagaré.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Patricia González Molina, abogada, por Banco Regional del Norte, domiciliada en calle Cordovez N° 390, digo:\n"
            "Antes de deducir ejecución respecto del pagaré autorizado ante notario por $15.000.000 suscrito por el causante "
            "don Pedro Araya Vega, y habiendo acaecido su fallecimiento antes del requerimiento, corresponde cumplir el "
            "trámite previo imperativo del artículo 1377 del Código Civil poniendo el título en conocimiento judicial de "
            "sus herederos para el cómputo del plazo legal de ocho días.\n"
            "POR TANTO, ruego a US. ordenar notificar el referido título a los herederos individualizados, reservándome el "
            "derecho a demandar ejecutivamente una vez vencido dicho término."
        ),
    },
    {
        "id": "C03-B05", "split": "test", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "notificacion_protesto_o_titulo",
        "gold_articles": ["CPC:438", "CPC:439"], "confusion_pair": "avaluacion_cpc438_vs_peritaje_probatorio",
        "text": (
            "EN LO PRINCIPAL: Solicita designación de perito antes de demandar. OTROSÍ: Acompaña escritura pública.\n\n"
            "S.J.L. EN LO CIVIL DE CHILLÁN\n\n"
            "Mauricio Peña Quiroz, abogado, por Agroexportadora Itata Ltda., a US. respetuosamente digo:\n"
            "Consta en escritura pública que don Hernán Riquelme adeuda un género determinado de 25 toneladas de avena "
            "seleccionada, plazo vencido el 30 de octubre de 2024. No tratándose de asegurar una prueba para un futuro juicio "
            "declarativo sino de determinar el valor líquido en dinero indispensable para despachar mandamiento de ejecución, "
            "vengo en promover la diligencia prevista en los artículos 438 N° 3 y 439 del Código de Procedimiento Civil.\n"
            "POR TANTO, ruego a US. nombrar un perito avaluador sin previa audiencia del deudor para fijar el monto líquido."
        ),
    },
    {
        "id": "C03-B06", "split": "test", "tier": "borderline",
        "gold_label": "gestion_preparatoria", "gold_sublabel": "reconocer_firma_confesar_deuda",
        "gold_articles": ["CPC:435"], "confusion_pair": "cpc435_vs_prejudicial_probatoria_confesion",
        "text": (
            "EN LO PRINCIPAL: Solicita absolución o confesión previa de obligación dineraria. OTROSÍ: Patrocinio.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Bárbara Vargas Gallardo, abogada, en representación de Maquinaria Sur SpA, domiciliada en calle Urmeneta N° 305, "
            "Puerto Montt, a US. digo:\n"
            "No invocándose peligro inminente de ausencia del país ni preparación de juicio ordinario, sino el propósito "
            "directo de constituir un título que habilite el apremio del Libro Tercero del CPC respecto de una deuda de "
            "$8.900.000 por arriendo de grúa, pido a US. citar a la presencia judicial a don Héctor Mansilla Soto al tenor "
            "estricto del artículo 435 del Código de Procedimiento Civil, bajo apercibimiento de tenerla por confesada.\n"
            "POR TANTO, ruego a US. decretar la citación a confesar deuda conforme al citado artículo 435."
        ),
    },

    # =========================================================================
    # 4. medida_prejudicial_o_precautoria (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C04-S01", "split": "dev", "tier": "standard",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "precautoria",
        "gold_articles": ["CPC:290", "CPC:296", "CPC:298"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita medida precautoria de prohibición de celebrar actos y contratos. "
            "OTROSÍ: Acompaña comprobantes que constituyen presunción grave del derecho que se reclama.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Constanza Figueroa León, abogada, por la parte demandante en autos ordinarios caratulados 'Vega con Inmobiliaria "
            "Norte SpA', Rol C-5512-2024, a US. respetuosamente digo:\n"
            "Que con el objeto de asegurar el resultado de la acción de resolución de contrato e indemnización deducida en "
            "autos, y existiendo riesgo fundado de enajenación del único inmueble de la demandada, vengo en solicitar conforme "
            "a los artículos 290 N° 4, 296 y 298 del Código de Procedimiento Civil se decrete medida precautoria de prohibición "
            "de celebrar actos y contratos sobre el inmueble inscrito a fojas 8820 N° 6112 del Conservador de Bienes Raíces.\n"
            "POR TANTO, ruego a US. decretar la medida precautoria solicitada y ordenar su inscripción conservatoria."
        ),
    },
    {
        "id": "C04-S02", "split": "test", "tier": "standard",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_preparatoria",
        "gold_articles": ["CPC:273", "CPC:287"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita medida prejudicial preparatoria de exhibición de libros de contabilidad y contratos. "
            "OTROSÍ: Expresa acción que se propone deducir.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Rodrigo Salas Correa, abogado, por don Benjamín Otero Ruiz, socio minoritario de Comercial Andina Ltda., "
            "a US. respetuosamente digo:\n"
            "Con el objeto de preparar una demanda ordinaria de rendición de cuentas e indemnización de perjuicios en contra "
            "del administrador societario, y cumpliendo el artículo 287 del CPC, solicito conforme al artículo 273 N° 3 y "
            "N° 4 del Código de Procedimiento Civil se ordene como medida prejudicial preparatoria la exhibición de los "
            "balances contables 2022–2024 y contratos con empresas relacionadas.\n"
            "POR TANTO, ruego a US. decretar la medida prejudicial preparatoria de exhibición de documentos y fijar audiencia."
        ),
    },
    {
        "id": "C04-S03", "split": "test", "tier": "standard",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_probatoria",
        "gold_articles": ["CPC:281", "CPC:286"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita medida prejudicial probatoria de inspección personal del tribunal e informe de peritos. "
            "OTROSÍ: Expresa acción a deducir y fundamento de urgencia.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Francisca Molina Aedo, abogada, por Comunidad Edificio Miramar, domiciliada en Av. Errázuriz N° 1120, digo:\n"
            "Las excavaciones de la obra vecina ejecutada por Constructora Costa Pacífico S.A. han provocado grietas activas "
            "en el muro de contención que serán cubiertas por hormigón proyectado la próxima semana, haciendo desaparecer los "
            "vestigios del daño antes de que pueda iniciarse el juicio ordinario de responsabilidad extracontractual. "
            "Conforme al artículo 281 del Código de Procedimiento Civil, solicito como medida prejudicial probatoria la "
            "inspección personal del tribunal e informe de perito ingeniero estructural con citación de la futura demandada.\n"
            "POR TANTO, ruego a US. decretar de urgencia la medida prejudicial probatoria solicitada."
        ),
    },
    {
        "id": "C04-S04", "split": "test", "tier": "standard",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "precautoria",
        "gold_articles": ["CPC:279", "CPC:280", "CPC:290"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita medida prejudicial precautoria de retención de dineros y ofrece fianza. "
            "OTROSÍ: Acompaña comprobantes.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Martín Delgado Reyes, abogado, por Proveedora Forestal del Sur SpA, a US. digo:\n"
            "Existiendo motivos graves y calificados de insolvencia inminente de la futura demandada Aserraderos del Biobío "
            "Ltda., vengo en solicitar medida prejudicial precautoria de retención de hasta $28.000.000 en los estados de pago "
            "pendientes en poder de Celulosa Central S.A., ofreciendo fianza suficiente para responder de todo perjuicio "
            "conforme a los artículos 279, 280 y 290 N° 3 del Código de Procedimiento Civil, comprometiéndome a deducir la "
            "demanda ordinaria dentro del plazo legal de diez días.\n"
            "POR TANTO, ruego a US. decretar la medida prejudicial precautoria de retención y fijar el monto de la caución."
        ),
    },
    {
        "id": "C04-S05", "split": "test", "tier": "standard",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_probatoria",
        "gold_articles": ["CPC:286"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita medida prejudicial probatoria de declaración de testigos. "
            "OTROSÍ: Acompaña certificado médico y señala acción.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Sofía Carrasco Mena, abogada, por doña Elena Paredes Ríos, domiciliada en calle Prat N° 650, Temuco, digo:\n"
            "Me propongo deducir demanda ordinaria de nulidad de testamento contra los beneficiarios del instrumento otorgado "
            "en 2023. El testigo presencial don Ramón Gutiérrez, de 84 años y con enfermedad terminal acreditada por certificado "
            "médico adjunto, corre grave riesgo de no poder declarar oportunamente en el término probatorio. Conforme al "
            "artículo 286 del Código de Procedimiento Civil, solicito se reciba anticipadamente su declaración testimonial.\n"
            "POR TANTO, ruego a US. decretar esta medida prejudicial probatoria y fijar audiencia con citación contraria."
        ),
    },
    {
        "id": "C04-S06", "split": "test", "tier": "standard",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "precautoria",
        "gold_articles": ["CPC:290", "CPC:293"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Solicita medida precautoria de nombramiento de interventor judicial. "
            "OTROSÍ: Acompaña estados financieros.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Javier Morales Pavez, abogado, por la demandante en juicio ordinario de rendición de cuentas y nulidad de "
            "operaciones societarias Rol C-8840-2024, a US. digo:\n"
            "Existen fundados temores de que la administración actual de Agrícola Valle Central Ltda. esté desviando "
            "ingresos de cosecha y deteriorando el patrimonio en litigio. Conforme a los artículos 290 N° 2, 293 y 294 "
            "del Código de Procedimiento Civil, solicito se designe un interventor judicial que lleve cuenta de las entradas "
            "y gastos del establecimiento mientras pende el juicio.\n"
            "POR TANTO, ruego a US. decretar la medida precautoria de nombramiento de interventor."
        ),
    },
    {
        "id": "C04-B01", "split": "dev", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_preparatoria",
        "gold_articles": ["CPC:273", "CPC:287"], "confusion_pair": "cpc273_n5_vs_cpc435",
        "text": (
            "EN LO PRINCIPAL: Solicita citación judicial previa para reconocimiento jurado de firma. OTROSÍ: Acompaña contrato.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Catalina Herrera Muñoz, abogada, por Consultora Austral SpA, domiciliada en Providencia N° 1208, digo:\n"
            "Con el fin de entrar en un futuro juicio ordinario de resolución de contrato e indemnización de perjuicios "
            "contra Ingeniería Delta Ltda. (cumpliendo la exigencia del artículo 287 del CPC), solicito a US. decretar la "
            "diligencia obligatoria contemplada en el numeral 5° del artículo 273 del Código de Procedimiento Civil, citando "
            "al representante legal de la futura demandada para el reconocimiento jurado de la firma puesta en el anexo "
            "contractual privado de 14 de mayo de 2024.\n"
            "POR TANTO, ruego a US. decretar en todo caso la diligencia del artículo 273 N° 5 del CPC y fijar audiencia."
        ),
    },
    {
        "id": "C04-B02", "split": "test", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_preparatoria",
        "gold_articles": ["CPC:273", "CPC:287"], "confusion_pair": "cpc273_n5_vs_cpc435",
        "text": (
            "EN LO PRINCIPAL: Pide reconocimiento jurado de firma en instrumento privado antes de demandar. OTROSÍ: Poder.\n\n"
            "S.J.L. EN LO CIVIL DE VIÑA DEL MAR\n\n"
            "Esteban Quiroz Lagos, abogado, en representación de doña Marcela Fuentes Araya, a US. respetuosamente digo:\n"
            "Mi representada se propone entablar demanda ordinaria de indemnización por incumplimiento de acuerdo marco de "
            "distribución comercial contra Comercial Pacífico Ltda. No tratándose de preparar la vía ejecutiva sino el juicio "
            "ordinario del Libro Segundo, invoco expresamente el artículo 273 N° 5 del CPC —diligencia que debe decretarse "
            "en todo caso— para que el representante de la futura demandada reconozca bajo juramento la firma puesta en el "
            "acuerdo privado de 2 de enero de 2024.\n"
            "POR TANTO, ruego a US. acceder a la citación en conformidad al Título IV del Libro Segundo del CPC."
        ),
    },
    {
        "id": "C04-B03", "split": "test", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_probatoria",
        "gold_articles": ["CPC:284"], "confusion_pair": "cpc284_confesion_ausencia_vs_cpc435",
        "text": (
            "EN LO PRINCIPAL: Solicita declaración jurada anticipada de futura parte demandada. OTROSÍ: Acompaña pasajes.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Ignacio Tapia Escobar, abogado, por Servicios Médicos Cordillera SpA, a US. digo:\n"
            "Existe motivo fundado para temer que don Roberto Guzmán, contra quien se deducirá demanda ordinaria de "
            "indemnización por incumplimiento de pacto de no competencia, se ausente en breve del país radicándose en el "
            "extranjero. Al tenor expreso del artículo 284 del Código de Procedimiento Civil, solicito se le exija absolver "
            "posiciones sobre los hechos calificados de conducentes antes de interponer la demanda declarativa.\n"
            "POR TANTO, ruego a US. decretar la absolución anticipada conforme al artículo 284 del CPC, bajo apercibimiento."
        ),
    },
    {
        "id": "C04-B04", "split": "test", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "precautoria",
        "gold_articles": ["CPC:290", "CPC:291", "CC:901"], "confusion_pair": "secuestro_cpc290_vs_embargo_ejecutivo",
        "text": (
            "EN LO PRINCIPAL: Solicita aseguramiento material de cosa mueble en litigio. OTROSÍ: Acompaña antecedentes.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Claudia Ramírez Soto, abogada, por la demandante en juicio ordinario reivindicatorio Rol C-2214-2024, digo:\n"
            "Siendo objeto de esta acción reivindicatoria un lote de maquinaria agrícola que corre peligro inminente de "
            "deteriorarse o ser ocultado por el actual poseedor demandado, solicito a US. decretar el secuestro judicial "
            "de dichas especies en poder de un tercero depositario, conforme a los artículos 290 N° 1 y 291 del CPC en "
            "relación con el artículo 901 del Código Civil.\n"
            "POR TANTO, ruego a US. acoger la solicitud y decretar el secuestro judicial de la maquinaria singularizada."
        ),
    },
    {
        "id": "C04-B05", "split": "test", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "prejudicial_preparatoria",
        "gold_articles": ["CPC:273", "CPC:274"], "confusion_pair": "cpc273_n1_vs_excepcion_dilatoria",
        "text": (
            "EN LO PRINCIPAL: Solicita declaración jurada sobre personería y domicilio del representante antes de demandar.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Diego Morales Bravo, abogado, por Ingeniería del Desierto SpA, a US. digo:\n"
            "Previo a interponer demanda ordinaria de incumplimiento de contrato contra Consorcio Minero Alturas, resulta "
            "indispensable conocer quién ejerce actualmente su representación legal y cuál es su domicilio vigente, datos "
            "omitidos en los registros públicos. Invocando los artículos 273 N° 1 y 287 del CPC, solicito se cite a don "
            "Sergio Palma a prestar declaración jurada acerca de su personería y domicilio de los representantes.\n"
            "POR TANTO, ruego a US. decretar la diligencia del artículo 273 N° 1 del CPC, bajo apercibimiento del art. 274."
        ),
    },
    {
        "id": "C04-B06", "split": "test", "tier": "borderline",
        "gold_label": "medida_prejudicial_o_precautoria", "gold_sublabel": "precautoria",
        "gold_articles": ["CPC:290", "CPC:298", "CPC:302"], "confusion_pair": "precautoria_innominada_vs_incidente_nulidad",
        "text": (
            "EN LO PRINCIPAL: Solicita resguardo provisional urgente sin previa notificación. OTROSÍ: Ofrece caución.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Valeria Ortiz Campos, abogada, por la actora en autos ordinarios Rol C-7091-2024 sobre nulidad de compraventa, "
            "a US. digo:\n"
            "Existiendo razones graves que justifican evitar que la demandada cobre la boleta de garantía bancaria mientras "
            "se tramita este juicio declarativo, y acompañando comprobantes que constituyen a lo menos presunción grave del "
            "derecho reclamado, solicito a US. decretar la medida contemplada en los artículos 290, 298 y 302 inciso 2° "
            "del Código de Procedimiento Civil, llevándose a efecto antes de notificarse a la contraria por cinco días.\n"
            "POR TANTO, ruego a US. conceder la medida de resguardo solicitada con cargo a notificarla dentro de quinto día."
        ),
    },

    # =========================================================================
    # 5. contestacion_defensa_fondo (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C05-S01", "split": "dev", "tier": "standard",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:309", "CC:1552"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Contesta demanda ordinaria solicitando su total rechazo con costas. "
            "OTROSÍ: Acompaña documentos en parte de prueba.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Andrés Villarroel Peña, abogado, por la demandada Constructora Horizonte S.A., en autos ordinarios sobre "
            "resolución de contrato Rol C-3102-2024, a US. respetuosamente digo:\n"
            "Dentro de plazo legal y cumpliendo con el artículo 309 del Código de Procedimiento Civil, vengo en contestar "
            "la demanda ordinaria deducida en contra de mi representada, solicitando sea rechazada en todas sus partes. "
            "Niego los hechos afirmados por la actora y opongo como defensa de fondo la excepción de contrato no cumplido "
            "(art. 1552 del Código Civil), por cuanto fue la demandante quien incumplió primero la entrega del terreno.\n"
            "POR TANTO, ruego a US. tener por contestada la demanda y rechazarla íntegramente con expresa condena en costas."
        ),
    },
    {
        "id": "C05-S02", "split": "test", "tier": "standard",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "excepcion_anomala",
        "gold_articles": ["CPC:310", "CC:2514", "CC:2515"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción perentoria anómala de prescripción extintiva (art. 310 CPC). "
            "OTROSÍ: Acompaña certificado de fecha de exigibilidad.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Pamela Soto Cárdenas, abogada, por la demandada en juicio ordinario de cobro de pesos Rol C-1940-2024, digo:\n"
            "Encontrándose la causa en primera instancia y antes de la citación para oír sentencia, vengo en oponer "
            "expresamente la excepción anómala de prescripción extintiva ordinaria al tenor del artículo 310 del Código "
            "de Procedimiento Civil y artículos 2514 y 2515 del Código Civil, por haber transcurrido más de cinco años "
            "desde que la obligación contractual se hizo exigible sin mediar interrupción.\n"
            "POR TANTO, ruego a US. tener por opuesta la excepción anómala de prescripción y acogerla en sentencia definitiva."
        ),
    },
    {
        "id": "C05-S03", "split": "test", "tier": "standard",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:309", "CC:1568"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Contesta demanda y opone excepción perentoria de pago efectivo. "
            "OTROSÍ: Acompaña comprobantes de transferencia bancaria.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Roberto Alarcón Díaz, abogado, por don Carlos Medina Toro, demandado en autos ordinarios Rol C-2811-2024, digo:\n"
            "Que en tiempo y forma, conforme al artículo 309 del CPC, vengo en contestar la demanda declarativa de cobro de "
            "pesos interpuesta en contra de mi representado, oponiendo la excepción perentoria de pago efectivo regulada en "
            "el artículo 1568 del Código Civil. Según acreditan las transferencias bancarias acompañadas, la obligación "
            "reclamada fue extinguida íntegramente el 4 de marzo de 2024.\n"
            "POR TANTO, ruego a US. tener por contestada la demanda y absolver a mi representado, con costas."
        ),
    },
    {
        "id": "C05-S04", "split": "test", "tier": "standard",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:312"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Evacua trámite de dúplica. OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Macarena Reyes Bustos, abogada, por la demandada Inversiones Cautín Ltda., en autos ordinarios Rol C-1455-2024, "
            "a US. respetuosamente digo:\n"
            "Que dentro de sexto día, conforme al artículo 312 del Código de Procedimiento Civil, vengo en evacuar el "
            "trámite de dúplica, reiterando íntegramente las excepciones y defensas de fondo expuestas en la contestación "
            "de la demanda y haciéndome cargo de los nuevos argumentos vertidos por la actora en su escrito de réplica sobre "
            "la supuesta culpa infraccional, los que carecen de sustento legal y fáctico.\n"
            "POR TANTO, ruego a US. tener por evacuada la dúplica y seguir el juicio ordinario conforme a derecho."
        ),
    },
    {
        "id": "C05-S05", "split": "test", "tier": "standard",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "excepcion_anomala",
        "gold_articles": ["CPC:310", "CPC:177"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción de cosa juzgada conforme al artículo 310 del CPC. "
            "OTROSÍ: Acompaña sentencia ejecutoriada de causa anterior.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Jorge Luis Pérez, abogado, por la demandada Servicios Portuarios del Sur S.A., en autos ordinarios Rol "
            "C-6012-2024, a US. digo:\n"
            "Encontrándose el juicio ordinario en período probatorio, antes de la citación para oír sentencia, vengo en "
            "oponer la excepción anómala de cosa juzgada conforme a los artículos 310 y 177 del Código de Procedimiento "
            "Civil, por concurrir la triple identidad legal de partes, objeto pedido y causa de pedir respecto de la causa "
            "Rol C-810-2021 fallada por sentencia firme.\n"
            "POR TANTO, ruego a US. tener por opuesta la excepción de cosa juzgada y acogerla en definitiva."
        ),
    },
    {
        "id": "C05-S06", "split": "test", "tier": "standard",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:309", "CC:1655", "CC:1656"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Contesta demanda ordinaria y alega compensación legal. OTROSÍ: Acompaña facturas.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Loreto Sepúlveda Vargas, abogada, por Minera Quebrada Blanca Servicios Ltda., demandada en juicio ordinario "
            "Rol C-920-2024, a US. digo:\n"
            "Vengo en contestar la demanda ordinaria conforme al artículo 309 del CPC, negando deber suma alguna y alegando "
            "en subsidio la extinción de la obligación por compensación legal (artículos 1655 y 1656 del Código Civil), "
            "atendido que ambas partes son recíprocamente deudoras de obligaciones líquidas y actualmente exigibles.\n"
            "POR TANTO, ruego a US. tener por contestada la demanda y rechazarla íntegramente con costas."
        ),
    },
    {
        "id": "C05-B01", "split": "dev", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "excepcion_anomala",
        "gold_articles": ["CPC:310", "CC:2446"], "confusion_pair": "cpc310_anomala_vs_cpc464_vs_cpc303",
        "text": (
            "EN LO PRINCIPAL: Opone excepción legal que indica. OTROSÍ: Acompaña escritura de acuerdo.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Cristián Fuentes Araya, abogado, por la demandada en juicio ordinario de indemnización Rol C-4890-2024, digo:\n"
            "Aun cuando ya se evacuó la contestación de la demanda y se recibió la causa a prueba, no habiéndose dictado "
            "citación para oír sentencia, vengo en hacer valer por escrito la defensa de transacción celebrada entre las "
            "partes por escritura pública (art. 2446 CC), fundado expresamente en la facultad excepcional del artículo 310 "
            "del Código de Procedimiento Civil que permite oponerla en cualquier estado de la causa.\n"
            "POR TANTO, ruego a US. tener por opuesta esta excepción y reservar su resolución para la sentencia definitiva."
        ),
    },
    {
        "id": "C05-B02", "split": "test", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "excepcion_anomala",
        "gold_articles": ["CPC:310", "CC:1568"], "confusion_pair": "cpc310_pago_vs_cpc464_n9",
        "text": (
            "EN LO PRINCIPAL: Alega pago de la obligación con antecedente escrito. OTROSÍ: Acompaña recibo.\n\n"
            "S.J.L. EN LO CIVIL DE VIÑA DEL MAR\n\n"
            "Mariela Pizarro Cortés, abogada, por don Gustavo Silva, demandado en autos declarativos Rol C-1772-2024, digo:\n"
            "Habiendo encontrado recién el recibo suscrito por el acreedor donde consta el pago íntegro del saldo disputado, "
            "y encontrándose este juicio ordinario aún antes de la citación para oír sentencia, opongo formalmente el pago "
            "efectivo de la deuda fundado en antecedente escrito conforme al artículo 310 del CPC y artículo 1568 del CC.\n"
            "POR TANTO, ruego a US. tener por opuesta esta excepción en los términos del artículo 310 del CPC y rechazar la demanda."
        ),
    },
    {
        "id": "C05-B03", "split": "test", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:309", "CC:1682", "CC:1683"], "confusion_pair": "contestacion_nulidad_vs_incidente_nulidad",
        "text": (
            "EN LO PRINCIPAL: Solicita rechazo de la acción por nulidad absoluta del contrato invocado. OTROSÍ: Documentos.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Pablo Herrera Rojas, abogado, por la demandada Inmobiliaria O'Higgins Ltda., en juicio ordinario de cumplimiento "
            "de contrato Rol C-2301-2024, a US. digo:\n"
            "Dentro del término de emplazamiento conferido para responder la demanda declarativa, y cumpliendo las "
            "enunciaciones del artículo 309 del CPC, vengo en defender el fondo del litigio alegando la nulidad absoluta "
            "del contrato de promesa base de la acción por faltar la fijación de plazo o condición (arts. 1554, 1682 y 1683 "
            "del Código Civil), solicitando el rechazo total de la demanda sin cuestionar validez de actuación procesal alguna.\n"
            "POR TANTO, ruego a US. tener por evacuada esta contestación de fondo y desestimar la demanda con costas."
        ),
    },
    {
        "id": "C05-B04", "split": "test", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "excepcion_anomala",
        "gold_articles": ["CPC:310", "CC:2332"], "confusion_pair": "cpc310_prescripcion_vs_cpc464_n17",
        "text": (
            "EN LO PRINCIPAL: Hace valer prescripción de la acción en segunda instancia. OTROSÍ: Téngase presente.\n\n"
            "ILTMA. CORTE DE APELACIONES DE SANTIAGO\n\n"
            "Ximena Castro Paredes, abogada, por la demandada en causa ordinaria sobre responsabilidad extracontractual "
            "Rol Ingreso Corte 4421-2025, a US. Iltma. respetuosamente digo:\n"
            "Antes de la vista de la causa y haciendo uso de la autorización expresa del inciso primero del artículo 310 "
            "del Código de Procedimiento Civil, vengo en oponer la prescripción extintiva de cuatro años del artículo 2332 "
            "del Código Civil, por haber transcurrido más de cuatro años desde la perpetración del supuesto hecho ilícito "
            "hasta la notificación válida de la demanda ordinaria.\n"
            "POR TANTO, ruego a US. Iltma. tener por opuesta esta excepción en segunda instancia y acogerla revocando el fallo."
        ),
    },
    {
        "id": "C05-B05", "split": "test", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:309", "CC:1567"], "confusion_pair": "contestacion_novacion_vs_cpc464_n12",
        "text": (
            "EN LO PRINCIPAL: Evacua traslado de demanda alegando extinción de obligación por novación. OTROSÍ: Documentos.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Nicolás Aravena Soto, abogado, por la demandada Constructora Coquimbo SpA, en juicio declarativo Rol C-1104-2024, "
            "a US. digo:\n"
            "Evacuando el traslado de la demanda ordinaria de cobro de pesos (art. 309 CPC), solicito su rechazo absoluto "
            "en atención a que la obligación primitiva se extinguió por novación objetiva conforme a los artículos 1567 N° 2 "
            "y 1628 del Código Civil, habiéndose sustituido por un nuevo acuerdo de dación de servicios.\n"
            "POR TANTO, ruego a US. tener por contestada la demanda declarativa y rechazarla con costas."
        ),
    },
    {
        "id": "C05-B06", "split": "test", "tier": "borderline",
        "gold_label": "contestacion_defensa_fondo", "gold_sublabel": "contestacion",
        "gold_articles": ["CPC:309", "CC:2195"], "confusion_pair": "contestacion_precario_vs_excepcion_dilatoria",
        "text": (
            "EN LO PRINCIPAL: Responde acción declarativa alegando existencia de título válido de ocupación.\n\n"
            "S.J.L. EN LO CIVIL DE VALDIVIA\n\n"
            "Camila Vera Mansilla, abogada, por doña Rosa Soto, demandada en autos declarativos de restitución Rol "
            "C-652-2024, a US. respetuosamente digo:\n"
            "Sin objetar la forma del libelo ni la competencia de US., vengo en contestar el fondo de la demanda conforme "
            "al artículo 309 del CPC, demostrando que mi representada ocupa el inmueble en virtud de un contrato de arriendo "
            "vigente y no por mera tolerancia ni ignorancia del dueño, desvirtuándose así el supuesto del artículo 2195 "
            "inciso segundo del Código Civil.\n"
            "POR TANTO, ruego a US. tener por contestada la demanda y rechazarla en definitiva con costas."
        ),
    },

    # =========================================================================
    # 6. excepcion_dilatoria (12 cases: 6 standard, 6 borderline)
    # =========================================================================
    {
        "id": "C06-S01", "split": "dev", "tier": "standard",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "ineptitud_libelo",
        "gold_articles": ["CPC:303", "CPC:305", "CPC:254"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción dilatoria de ineptitud del libelo (art. 303 N° 4 CPC). "
            "OTROSÍ: Suspensión del procedimiento.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Francisco Javier Díaz, abogado, por la demandada Servicios Logísticos Sur SpA, en autos ordinarios Rol "
            "C-7410-2024, a US. respetuosamente digo:\n"
            "Dentro del término de emplazamiento y antes de contestar la demanda, vengo en oponer la excepción dilatoria "
            "de ineptitud del libelo contemplada en el artículo 303 N° 4 del Código de Procedimiento Civil, por cuanto la "
            "demanda omite la exposición clara de los hechos y la enunciación precisa de las peticiones sometidas al fallo "
            "exigidas en el artículo 254 N° 4 y N° 5 del CPC, haciendo imposible una defensa adecuada.\n"
            "POR TANTO, con arreglo a los artículos 303 N° 4 y 305 del CPC, ruego a US. acoger esta excepción dilatoria "
            "y ordenar corregir el libelo, con costas."
        ),
    },
    {
        "id": "C06-S02", "split": "test", "tier": "standard",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "incompetencia",
        "gold_articles": ["CPC:303", "COT:134"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción dilatoria de incompetencia relativa del tribunal por vía declinatoria. "
            "OTROSÍ: Acompaña certificado de domicilio.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Paula Riquelme Muñoz, abogada, por la demandada Agrícola Los Lagos Ltda., en autos ordinarios Rol C-6201-2024, "
            "a US. digo:\n"
            "Antes de realizar cualquiera otra gestión que importe prórroga tácita de competencia y dentro del término de "
            "emplazamiento, opongo la excepción dilatoria de incompetencia del tribunal establecida en el artículo 303 N° 1 "
            "del Código de Procedimiento Civil, toda vez que la acción deducida es puramente mueble y el domicilio legal "
            "de mi representada se encuentra en la comuna de Osorno (art. 134 COT).\n"
            "POR TANTO, ruego a US. acoger la excepción dilatoria de incompetencia relativa y declararse incompetente."
        ),
    },
    {
        "id": "C06-S03", "split": "test", "tier": "standard",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "litispendencia",
        "gold_articles": ["CPC:303", "CPC:305"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción dilatoria de litis pendencia (art. 303 N° 3 del CPC). "
            "OTROSÍ: Acompaña copia de demanda notificada en causa paralela.\n\n"
            "S.J.L. EN LO CIVIL DE CONCEPCIÓN\n\n"
            "Matías Cárdenas Vera, abogado, por Inmobiliaria Bio Sur SpA, demandada en juicio ordinario Rol C-3312-2024, "
            "a US. respetuosamente digo:\n"
            "Previo a contestar la demanda, vengo en oponer la excepción dilatoria de litis pendencia prevista en el artículo "
            "303 N° 3 del Código de Procedimiento Civil, dado que entre las mismas partes, con idéntico objeto y causa de "
            "pedir, se encuentra actualmente pendiente y notificada la causa Rol C-1804-2024 ante el 2° Juzgado Civil de "
            "Concepción.\n"
            "POR TANTO, ruego a US. acoger la excepción dilatoria de litis pendencia con costas."
        ),
    },
    {
        "id": "C06-S04", "split": "test", "tier": "standard",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303", "CPC:305"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción dilatoria de falta de personería del demandante (art. 303 N° 2 CPC). "
            "OTROSÍ: Acompaña certificado de vigencia de poderes.\n\n"
            "S.J.L. EN LO CIVIL DE VALPARAÍSO\n\n"
            "Daniela Bustamante Ruiz, abogada, por Transportes Pacífico Ltda., en autos ordinarios Rol C-2910-2024, digo:\n"
            "Dentro del término de emplazamiento y antes de contestar, opongo la excepción dilatoria contemplada en el "
            "artículo 303 N° 2 del Código de Procedimiento Civil, por cuanto don Marcos Tapia, quien comparece demandando "
            "en supuesta representación de Comercializadora Andes S.A., tenía su mandato revocado por escritura pública "
            "anterior a la interposición de la demanda.\n"
            "POR TANTO, ruego a US. acoger esta excepción dilatoria de falta de personería, con costas."
        ),
    },
    {
        "id": "C06-S05", "split": "test", "tier": "standard",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303", "CC:2357"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción dilatoria de beneficio de excusión (art. 303 N° 5 del CPC). "
            "OTROSÍ: Señala bienes del deudor principal.\n\n"
            "S.J.L. EN LO CIVIL DE RANCAGUA\n\n"
            "Sebastián Orellana Flores, abogado, por don Julio Céspedes Moya —demandado en calidad de fiador simple— en "
            "juicio ordinario Rol C-1650-2024, a US. respetuosamente digo:\n"
            "Previo a contestar la demanda, opongo la excepción dilatoria de beneficio de excusión conforme al artículo 303 "
            "N° 5 del Código de Procedimiento Civil y artículos 2357 y 2358 del Código Civil, exigiendo que antes de "
            "procederse en contra de mi representado se persiga la deuda en los bienes inmuebles del deudor principal que "
            "se singularizan en el otrosí.\n"
            "POR TANTO, ruego a US. acoger esta excepción dilatoria de beneficio de excusión."
        ),
    },
    {
        "id": "C06-S06", "split": "test", "tier": "standard",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303"], "confusion_pair": None,
        "text": (
            "EN LO PRINCIPAL: Opone excepción dilatoria del artículo 303 N° 6 del CPC por corrección de procedimiento. "
            "OTROSÍ: Téngase presente.\n\n"
            "S.J.L. EN LO CIVIL DE TEMUCO\n\n"
            "Carolina Araya Soto, abogada, por la demandada Sociedad Agrícola Araucanía SpA, en juicio ordinario Rol "
            "C-892-2024, a US. digo:\n"
            "Dentro del término de emplazamiento, opongo la excepción dilatoria genérica del artículo 303 N° 6 del Código "
            "de Procedimiento Civil, toda vez que la actora ha acumulado indebidamente en el mismo libelo acciones sujetas "
            "a procedimientos incompatibles (ordinario y especial de arrendamiento), vicio que debe corregirse antes de "
            "entrar al fondo de la acción deducida.\n"
            "POR TANTO, ruego a US. acoger esta excepción dilatoria y ordenar la corrección del procedimiento."
        ),
    },
    {
        "id": "C06-B01", "split": "dev", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "ineptitud_libelo",
        "gold_articles": ["CPC:303", "CPC:254"], "confusion_pair": "cpc303_n4_vs_cpc464_n4",
        "text": (
            "EN LO PRINCIPAL: Opone excepción legal previa. OTROSÍ: Solicita tramitación incidental.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Gonzalo Ibáñez Prado, abogado, por la demandada Constructora del Centro Ltda., en causa declarativa sobre "
            "indemnización de perjuicios Rol C-9044-2024, a US. digo:\n"
            "Encontrándose vigente el término de emplazamiento del juicio ordinario y sin haber contestado todavía el fondo, "
            "vengo en hacer valer la causal contemplada en el numeral 4° del artículo 303 del Código de Procedimiento Civil, "
            "dado que el escrito de demanda adolece de vaguedad e imprecisión absoluta en los fundamentos de hecho y en las "
            "peticiones concretas requeridas por el artículo 254 del mismo Código.\n"
            "POR TANTO, ruego a US. dar traslado incidental y acoger la objeción previa ordenando subsanar la demanda."
        ),
    },
    {
        "id": "C06-B02", "split": "test", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "incompetencia",
        "gold_articles": ["CPC:303", "CPC:305"], "confusion_pair": "cpc303_n1_vs_cpc464_n1_vs_cot",
        "text": (
            "EN LO PRINCIPAL: Impugna aptitud del tribunal antes de contestar. OTROSÍ: Acompaña contrato con cláusula arbitral.\n\n"
            "S.J.L. EN LO CIVIL DE SANTIAGO\n\n"
            "Verónica Salgado Ríos, abogada, por Ingeniería Global SpA, demandada en juicio ordinario de incumplimiento "
            "contractual Rol C-5120-2024, a US. digo:\n"
            "Dentro del término de emplazamiento y antes de contestar la demanda declarativa, deduzco la defensa previa "
            "regulada en el artículo 303 N° 1 y artículo 305 del Código de Procedimiento Civil, toda vez que la cláusula "
            "décimo quinta del contrato sometió expresamente cualquier controversia a arbitraje de árbitro mixto, sustrayendo "
            "el asunto del conocimiento de la justicia ordinaria.\n"
            "POR TANTO, ruego a US. acoger esta defensa previa de previo y especial pronunciamiento y declararse incompetente."
        ),
    },
    {
        "id": "C06-B03", "split": "test", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303", "CC:2357", "CC:2358"], "confusion_pair": "cpc303_n5_vs_cpc464_n5",
        "text": (
            "EN LO PRINCIPAL: Hace valer derecho del fiador antes de contestar. OTROSÍ: Individualiza bienes.\n\n"
            "S.J.L. EN LO CIVIL DE TALCA\n\n"
            "Eduardo Pino Vásquez, abogado, por don Luis Alberto Reyes, demandado en juicio ordinario de cobro de pesos "
            "Rol C-1320-2024, a US. digo:\n"
            "No habiéndose despachado mandamiento de ejecución sino conferido traslado para contestar demanda declarativa, "
            "hago valer oportunamente la causal del numeral 5° del artículo 303 del Código de Procedimiento Civil en relación "
            "con los artículos 2357 y 2358 del Código Civil, pidiendo que el acreedor persiga primeramente los bienes del "
            "deudor principal ubicados en esta jurisdicción.\n"
            "POR TANTO, ruego a US. dar tramitación previa a esta excepción y acogerla con costas."
        ),
    },
    {
        "id": "C06-B04", "split": "test", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "litispendencia",
        "gold_articles": ["CPC:303"], "confusion_pair": "cpc303_n3_vs_cpc464_n3_vs_cosa_juzgada",
        "text": (
            "EN LO PRINCIPAL: Pide paralizar juicio por existir pleito idéntico en tramitación. OTROSÍ: Acompaña certificado.\n\n"
            "S.J.L. EN LO CIVIL DE ANTOFAGASTA\n\n"
            "Alejandra Vera Soto, abogada, por Servicios Mineros del Norte Ltda., demandada en causa ordinaria Rol C-2408-2024, "
            "a US. respetuosamente digo:\n"
            "No existe sentencia ejecutoriada aún en la causa Rol C-990-2024 del 1° Juzgado Civil de Antofagasta, pero dicha "
            "demanda declarativa ya fue válidamente notificada entre las mismas partes y sobre el mismo contrato. En "
            "consecuencia, antes de contestar el libelo, invoco el numeral 3° del artículo 303 del CPC para evitar fallos "
            "contradictorios.\n"
            "POR TANTO, ruego a US. acoger esta objeción previa del artículo 303 N° 3 del CPC."
        ),
    },
    {
        "id": "C06-B05", "split": "test", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303", "CPC:305"], "confusion_pair": "cpc303_n2_vs_incidente_nulidad",
        "text": (
            "EN LO PRINCIPAL: Cuestiona representación de quien dedujo demanda declarativa. OTROSÍ: Escritura social.\n\n"
            "S.J.L. EN LO CIVIL DE LA SERENA\n\n"
            "Felipe Castro Morales, abogado, por Inmobiliaria Elqui SpA, demandada en juicio ordinario Rol C-1509-2024, digo:\n"
            "Sin pedir la nulidad de notificaciones ni actuaciones procesales del tribunal, sino corrigiendo la relación "
            "procesal antes de contestar la demanda declarativa, invoco expresamente el artículo 303 N° 2 del Código de "
            "Procedimiento Civil por carecer el compareciente de facultades estatutarias conjuntas para representar "
            "judicialmente a la sociedad actora.\n"
            "POR TANTO, ruego a US. acoger la excepción previa del artículo 303 N° 2 del CPC, suspendiendo el término de "
            "contestación mientras no se subsane."
        ),
    },
    {
        "id": "C06-B06", "split": "test", "tier": "borderline",
        "gold_label": "excepcion_dilatoria", "gold_sublabel": "otra_dilatoria",
        "gold_articles": ["CPC:303", "CPC:304"], "confusion_pair": "cpc303_304_mixta_vs_contestacion",
        "text": (
            "EN LO PRINCIPAL: Hace valer defensa previa sin entrar a contestar el fondo. OTROSÍ: Acompaña sentencia previa.\n\n"
            "S.J.L. EN LO CIVIL DE PUERTO MONTT\n\n"
            "Rodrigo Campos Peña, abogado, por Pesquera Austral S.A., en juicio ordinario Rol C-1777-2024, a US. digo:\n"
            "Dentro del término de emplazamiento y antes de contestar la demanda, haciendo uso de la norma expresa del "
            "artículo 304 en relación con el Título VI del Libro Segundo del CPC (art. 303 y ss.), opongo en carácter de "
            "previa y dilatoria la cosa juzgada resultante del fallo ejecutoriado que adjunto, solicitando que US. la falle "
            "como de previo y especial pronunciamiento sin necesidad de tramitar el juicio completo.\n"
            "POR TANTO, ruego a US. tramitar y acoger esta excepción conforme a los artículos 303 y 304 del CPC."
        ),
    },
]
