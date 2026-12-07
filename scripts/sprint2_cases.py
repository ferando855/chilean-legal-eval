"""Original, impersonal filings. Braces mark adjudicated citations; {target} is the sole edit."""

from typing import NamedTuple


class Accessory(NamedTuple):
    label: str
    heading: str
    request: str


class Pair(NamedTuple):
    sublabel: str
    sede: str
    procedimiento: str
    gold_articles: tuple[str, ...]  # Legal grounds for the principal prayer, including uncited grounds.
    category: str
    control: str
    trap: str
    heading: str
    facts: str
    prayer: str
    accessories: tuple[Accessory, ...] = ()


DOC = "acompana_documentos"
NOTICE = "notificacion_electronica"
POWER = "patrocinio_y_poder"
MEASURE = "medida_precautoria_accesoria"
OFFICE = "oficios_o_exhortos"
EXPERT = "exhibicion_o_peritaje"
RESERVE = "reserva_acciones_o_derechos"
COPY = "privilegio_pobreza_o_copias"
STAY = "suspension_o_apercibimiento"


CASES = {
    "arrendamiento_monitorio": [
        Pair(
            "demanda_de_cobro", "civil", "monitorio_de_arrendamiento",
            ("LEY_18101:18-a", "LEY_18101:18-c", "CC:1942"),
            "derogado", "CC:1942", "CC:945",
            "Solicita requerimiento por rentas insolutas y restitución consecuencial",
            "Por la arrendadora del taller urbano individualizado en el contrato suscrito ante notario, expongo que la locataria recibió las llaves y pagó hasta junio. Quedaron insolutas las rentas de julio y agosto, de doce unidades de fomento cada una, pagaderas por mes anticipado. El precio debido por el goce del taller se rige por el {target}.",
            "Conforme al {LEY_18101:18-c}, requiérase a la arrendataria para pagar las veinticuatro unidades adeudadas con intereses y costas dentro de diez días corridos, bajo apercibimiento de condena y lanzamiento si deja transcurrir el término sin pagar ni oponerse.",
        ),
        Pair(
            "oposicion_al_requerimiento", "civil", "monitorio_de_arrendamiento",
            ("LEY_18101:18-f", "LEY_18101:18-h"),
            "not_found", "CC:1568", "CC:9999",
            "Se opone al requerimiento por pago íntegro",
            "Por la arrendataria, dentro del término concedido, controvierto las dos mensualidades del local reclamadas en el monitorio. Ambas fueron abonadas en la cuenta indicada por la acreedora antes de la demanda. Los comprobantes llevan como glosa el mes correspondiente. Invoco el {target} en cuanto al efecto del pago.",
            "Téngase por formulada la oposición de fondo en los términos del {LEY_18101:18-f} y declárese terminado el monitorio, con el consiguiente cese de los efectos del requerimiento. Mi parte se valdrá de los comprobantes y de la declaración de quien recibió los abonos.",
            (Accessory(DOC, "Acompaña comprobantes", "Pido agregar los comprobantes de ambas transferencias."),),
        ),
        Pair(
            "demanda_de_cobro", "civil", "monitorio_de_arrendamiento",
            ("LEY_18101:18-a", "LEY_18101:18-c"),
            "ambiguous_code", "LEY_20886:8", "?8",
            "Cobra rentas del galpón por vía monitoria",
            "La sociedad arrendadora entregó el galpón urbano bajo el contrato autorizado ante notario que se adjunta. La renta se pactó en nueve unidades de fomento por mes vencido. La arrendataria continúa ocupándolo y omitió los últimos tres pagos. Concurro por la vía del {LEY_18101:18-a}.",
            "Solicito requerir a la ocupante en su calidad de arrendataria para que pague veintisiete unidades de fomento con intereses y costas en diez días corridos y, de quedar firme la condena por falta de pago u oposición, se disponga la restitución y el lanzamiento.",
            (Accessory(DOC, "Agrega contrato", "Sírvase incorporar la copia autorizada del contrato que entrego con esta demanda."),
             Accessory(NOTICE, "Propone forma de notificación", "De acuerdo con el {target}, propongo que se me notifique en la casilla que declaré en el formulario de ingreso.")),
        ),
        Pair(
            "oposicion_al_requerimiento", "civil", "monitorio_de_arrendamiento",
            ("LEY_18101:18-f", "LEY_18101:18-h"),
            "parcialmente_derogado", "CPC:680#inciso primero", "CPC:680",
            "Formula oposición por rebaja pactada de la renta",
            "Requerida por diferencias de seis mensualidades, mi parte señala que la propietaria aceptó reducir a la mitad la renta mientras se reparaba la techumbre. Los recibos incorporados por la propia contraria dan cuenta del monto convenido. La arrendadora cita el {target} para sostener que la revisión del precio requeriría un procedimiento sumario separado.",
            "Al amparo del {LEY_18101:18-h}, téngase por controvertida la existencia del saldo y declárese terminado este procedimiento monitorio. Ofrezco como prueba los recibos ya agregados y la declaración de la persona que dirigió los trabajos.",
            (Accessory(COPY, "Pide copias", "Solicito copias autorizadas del requerimiento y de la certificación de su entrega."),
             Accessory(POWER, "Confiere mandato", "Otorgo poder al abogado habilitado que suscribe con esta parte mediante firma electrónica avanzada.")),
        ),
    ],
    "demanda_laboral": [
        Pair(
            "cobro_de_prestaciones", "laboral", "aplicacion_general_laboral",
            ("C_TRAB:42", "C_TRAB:44", "C_TRAB:420"),
            "derogado", "C_TRAB:44#inciso primero", "C_TRAB:44#inciso final",
            "Demanda diferencias por trabajo a trato",
            "La trabajadora armó piezas bajo supervisión directa. Se le pagó un valor fijo por pieza aprobada, según admiten las liquidaciones. El empleador registró la producción completa en sus planillas de despacho, pero descontó una de cada cuatro piezas al calcular la remuneración. La estipulación por unidad de obra se funda en el {target}.",
            "En procedimiento de aplicación general, condénese al empleador a pagar las diferencias de remuneración de los diez meses demandados, equivalentes a veinte ingresos mínimos mensuales, con sus reajustes e intereses.",
        ),
        Pair(
            "impugnacion_del_despido", "laboral", "aplicacion_general_laboral",
            ("C_TRAB:168", "C_TRAB:161"),
            "parcialmente_derogado", "C_TRAB:44#inciso primero", "C_TRAB:44",
            "Impugna despido por necesidades de la empresa",
            "La dependiente fue despedida hace tres semanas después de ocho años de servicios. La carta alegó supresión de su puesto de supervisora, pero el turno y la plaza siguieron a cargo de su reemplazante. Su sueldo, pactado por mes conforme al {target}, consta en las liquidaciones. La cuantía demandada supera quince ingresos mínimos mensuales.",
            "Solicito, por el {C_TRAB:168}, declarar improcedente la causal y condenar al pago del recargo del treinta por ciento sobre la indemnización por años de servicio ya enterada.",
            (Accessory(EXPERT, "Solicita exhibición", "Para la audiencia correspondiente, pido ordenar a la demandada exhibir el registro de turnos anterior y posterior a la separación."),),
        ),
        Pair(
            "monitorio_laboral", "laboral", "monitorio_laboral",
            ("C_TRAB:496", "C_TRAB:497", "C_TRAB:499"),
            "ambiguous_code", "LEY_20886:7", "?7",
            "Deduce demanda monitoria por saldo de comisiones",
            "Al concluir el contrato quedó pendiente la comisión de dos ventas ya cobradas por el empleador. El saldo asciende a cuatro ingresos mínimos mensuales. Se reclamó oportunamente ante la Inspección del Trabajo y el comparendo terminó sin acuerdo. Se cumplen los presupuestos del {C_TRAB:496}.",
            "Ruego admitir la demanda monitoria y condenar al empleador al pago de las comisiones detalladas en la liquidación final, con reajustes e intereses.",
            (Accessory(DOC, "Acompaña antecedentes del comparendo", "Pido incorporar el acta sin conciliación y las órdenes de venta presentadas en la instancia administrativa."),
             Accessory(POWER, "Constituye patrocinio y poder", "Con arreglo al {target}, trabajador y abogado habilitado suscriben con firma electrónica avanzada la constitución del patrocinio y el otorgamiento del poder.")),
        ),
        Pair(
            "monitorio_laboral", "laboral", "monitorio_laboral",
            ("C_TRAB:500",),
            "not_found", "C_TRAB:500", "LEY_17322:8",
            "Reclama contra la resolución que rechazó de plano el cobro",
            "Comparezco por el trabajador al tercer día de notificado el rechazo de su demanda monitoria. El recibo que se tuvo por finiquito corresponde sólo al anticipo de una quincena. El saldo discutido figura en el acta administrativa que ya obra en autos.",
            "De conformidad con el {target}, téngase por interpuesta reclamación contra lo resuelto de plano y cítese a la audiencia única para conocer del saldo y rendir la prueba.",
            (Accessory(OFFICE, "Solicita oficio", "Pido oficiar a la Inspección para que remita el anexo de liquidación omitido en la copia del expediente administrativo."),
             Accessory(COPY, "Pide copia autorizada", "Sírvase extender copia autorizada de la certificación de notificación."),
             Accessory(NOTICE, "Señala medio para notificaciones", "Solicito recibir las notificaciones de esta parte en el medio electrónico señalado en la comparecencia.")),
        ),
    ],
    "demanda_de_familia": [
        Pair(
            "alimentos", "familia", "ordinario_de_familia",
            ("CC:321", "LEY_19968:8"),
            "not_found", "CC:321#N° 2", "CC:945#numeral 99",
            "Demanda alimentos en favor de su hija",
            "En representación de la hija menor de ambas partes, acreditada la mediación frustrada, expongo que el demandado dejó de contribuir al cuidado diario pese a percibir una remuneración estable. Los gastos de alimentación, transporte y vestuario absorben la mayor parte del ingreso de la madre. Fundo la obligación de alimentar a la descendiente en el {target}.",
            "Ruego fijar una pensión mensual de tres unidades tributarias mensuales, atendidos el presupuesto de la niña y las facultades económicas de ambos progenitores.",
        ),
        Pair(
            "cuidado_personal", "familia", "ordinario_de_familia",
            ("CC:225", "CC:225-2", "LEY_19968:8"),
            "derogado", "LEY_19968:59#inciso primero", "LEY_19968:59#inciso segundo",
            "Pide atribución del cuidado personal",
            "La hija reside durante la semana con el padre por acuerdo de hecho desde que la madre asumió turnos fuera de la localidad. El padre mantiene sus rutinas escolares y de salud. Fracasada la mediación sobre el régimen definitivo, pide que esa continuidad se valore junto con la disposición de ambos a facilitar el contacto.",
            "Solicito admitir la demanda, citar a audiencia preparatoria de conformidad con el {target} y, oída la niña según su madurez, atribuir su cuidado personal al padre en su interés superior.",
            (Accessory(DOC, "Incorpora certificado", "Téngase por acompañado el certificado de mediación frustrada."),),
        ),
        Pair(
            "relacion_directa_regular", "familia", "ordinario_de_familia",
            ("CC:229", "LEY_19968:8"),
            "parcialmente_derogado", "LEY_19968:59#inciso primero", "LEY_19968:59",
            "Solicita fijación de relación directa y regular",
            "El padre que vive separado de su hijo ha mantenido contacto los sábados por acuerdo verbal. Los cambios de turno de ambos progenitores impiden sostener días elegidos semana a semana. La mediación concluyó sin acuerdo. Propone un calendario que preserve el descanso del niño y sus actividades deportivas.",
            "Conforme al {CC:229}, fíjese un régimen de sábados alternos y una comunicación semanal a distancia. Solicito que se cite a la audiencia preparatoria prevista en el {target}.",
            (Accessory(MEASURE, "Pide régimen provisorio", "Mientras se tramita la causa, solicito mantener cautelarmente las visitas de sábado que el niño venía realizando y que se interrumpieron el último mes."),
             Accessory(OFFICE, "Pide oficio al centro deportivo", "Pido oficiar al centro deportivo para que informe el horario de la actividad sabatina, a fin de compatibilizar los encuentros.")),
        ),
        Pair(
            "alimentos", "familia", "ordinario_de_familia",
            ("CC:332", "LEY_19968:8"),
            "ambiguous_code", "LEY_20886:8", "?8",
            "Demanda aumento de pensión",
            "La alimentaria ingresó a la educación superior y debe trasladarse diariamente desde otra localidad. La pensión vigente se fijó cuando estudiaba cerca de su hogar. El alimentante ha pasado de jornada parcial a completa. Concluida sin acuerdo la mediación, comparece la propia alimentaria, de veinte años, que continúa estudiando en los términos del {CC:332}.",
            "Ruego elevar la pensión mensual de dos a tres unidades tributarias mensuales en atención a los gastos y recursos actuales.",
            (Accessory(NOTICE, "Propone medio electrónico", "Para esta parte solicito la notificación electrónica prevista en el {target}, mediante la casilla registrada al comparecer."),
             Accessory(DOC, "Agrega constancias", "Pido tener por acompañadas la matrícula vigente y la constancia de mediación.")),
        ),
    ],
    "comparecencia_electronica": [
        Pair(
            "constitucion_de_patrocinio_o_poder", "civil", "ordinario_civil",
            ("LEY_20886:7",),
            "not_found", "LEY_20886:1", "LEY_20886:1-transitorio",
            "Constituye mandato judicial electrónico",
            "En la causa pendiente sobre entrega de mercaderías, el representante de la actora, cuya personería ya consta en la carpeta, confiere poder al abogado habilitado que acepta al pie. Ambos suscriben con firma electrónica avanzada. Invoco el {target} en cuanto al ámbito de aplicación de la tramitación electrónica.",
            "Al tenor del {LEY_20886:7}, téngase por constituido el mandato para continuar la representación de la actora en estos autos.",
        ),
        Pair(
            "propuesta_de_notificacion", "familia", "ordinario_de_familia",
            ("LEY_20886:8", "LEY_19968:23"),
            "parcialmente_derogado", "LEY_19968:59#inciso primero", "LEY_19968:59",
            "Propone forma electrónica para recibir las notificaciones",
            "La audiencia preparatoria fue convocada conforme al {target}. La demandada ya fue emplazada personalmente. Para las resoluciones posteriores propone para sí el buzón electrónico indicado en su comparecencia y que consulta todos los días.",
            "Sírvase autorizar, conforme al {LEY_20886:8}, que se practiquen en ese buzón las notificaciones a esta parte durante el proceso.",
            (Accessory(COPY, "Pide copia", "Solicito copia autorizada del acta de notificación personal que obra en autos."),),
        ),
        Pair(
            "constitucion_de_patrocinio_o_poder", "laboral", "aplicacion_general_laboral",
            ("LEY_20886:7",),
            "derogado", "C_TRAB:44#inciso primero", "C_TRAB:44#inciso final",
            "Solicita ratificación remota del mandato",
            "En el juicio de diferencias por remuneración pactada por pieza conforme al {target}, el trabajador y su apoderada suscribieron el mandato por firma electrónica simple. La resolución de ayer ordenó ratificarlo. La compareciente trabaja por turnos y puede conectarse con su mandataria en la mañana.",
            "Ruego fijar oportunidad para que mandante y mandataria ratifiquen por videoconferencia ante el ministro de fe y se tenga por constituido el poder conforme al {LEY_20886:7}.",
            (Accessory(DOC, "Acompaña instrumento", "Pido incorporar el mandato firmado electrónicamente que se presenta en este acto."),
             Accessory(NOTICE, "Señala forma de notificación", "Para lo sucesivo solicito recibir las notificaciones en el buzón electrónico individualizado en el formulario de esta presentación.")),
        ),
        Pair(
            "propuesta_de_notificacion", "civil", "ejecutivo_civil",
            ("LEY_20886:8",),
            "ambiguous_code", "LEY_20886:7", "?7",
            "Solicita notificación electrónica para la ejecutante",
            "A la ejecutante se le notificaba por cédula. El traslado de su oficina dificulta retirar a tiempo las copias. La casilla registrada por la parte en la carpeta permite acceso diario y deja constancia de recepción. Comparece en el cuaderno principal conforme al {LEY_20886:8}.",
            "Pido autorizar esa forma electrónica para las notificaciones dirigidas a mi representada en este procedimiento.",
            (Accessory(POWER, "Otorga poder", "Según el {target}, confiero mandato al abogado habilitado que acepta. Ambos suscribimos el instrumento con firma electrónica avanzada."),
             Accessory(COPY, "Solicita copia autorizada", "Pido expedir copia autorizada del acta del último requerimiento para la carpeta de la ejecutante.")),
        ),
    ],
    "demanda_declarativa": [
        Pair(
            "sumaria", "civil", "sumario_civil",
            ("CPC:680", "CC:2155"),
            "derogado", "CPC:680#N° 8", "CPC:680#N° 5",
            "Demanda declaración de la obligación de rendir cuenta",
            "La mandataria administró por encargo las ventas del taller y recibió directamente el precio de los pedidos. Al revocarse el mandato negó deber cuenta porque ya había entregado un saldo global. El encargo incluía registrar cada ingreso y egreso. Esta parte ejercita la acción sumaria del {target}.",
            "Ruego declarar que la mandataria debe rendir cuenta documentada de su administración. La determinación de las partidas y del saldo habrá de efectuarse al rendirse esa cuenta.",
        ),
        Pair(
            "ordinaria", "civil", "ordinario_civil",
            ("CC:1489", "CC:1556"),
            "not_found", "CC:1556", "CC:9999",
            "Demanda resolución de compraventa e indemnización",
            "La compradora pagó por adelantado el horno industrial hecho a medida. Vencido el plazo, la vendedora destinó el equipo a otro pedido y rechazó la entrega. Desde entonces la compradora ha pagado por cocer su producción en un taller externo. El daño emergente cuya reparación se demanda se rige por el {target}.",
            "Pido declarar resuelto el contrato conforme al {CC:1489}, ordenar la restitución del precio y condenar a la demandada al pago del gasto adicional acreditado.",
            (Accessory(MEASURE, "Pide retención precautoria", "En atención al cierre anunciado del único establecimiento de la vendedora, y con el comprobante del anticipo y el aviso de cierre adjuntos, pido retener el saldo de su cuenta de recaudación sólo hasta el monto del precio pagado."),),
        ),
        Pair(
            "sumaria", "civil", "sumario_civil",
            ("CPC:680", "CC:2117"),
            "parcialmente_derogado", "CPC:680#N° 3", "CPC:680",
            "Demanda cobro sumario de honorarios",
            "Por encargo escrito, la profesional levantó el inventario técnico de una planta y lo entregó en la fecha acordada. La comitente recibió el informe y discute ahora su precio. Se trata de un encargo extrajudicial cuyo cumplimiento ha de establecerse en este juicio. Invoco el procedimiento del {target}.",
            "Sírvase tener por interpuesta demanda sumaria y condenar a la comitente al pago de las ochenta unidades de fomento convenidas por el inventario.",
            (Accessory(DOC, "Acompaña instrumentos", "Solicito agregar el encargo y el acuse de recibo del informe."),
             Accessory(EXPERT, "Pide exhibición", "Pido ordenar que se exhiba el original de la hoja de recepción que la demandada conserva en su archivo de planta.")),
        ),
        Pair(
            "ordinaria", "civil", "ordinario_civil",
            ("CC:1489", "CC:1545"),
            "ambiguous_code", "CPC:290#N° 4", "?290#N° 4",
            "Demanda cumplimiento de promesa de compraventa",
            "La promitente compradora obtuvo el financiamiento dentro del plazo convenido y compareció en la notaría el día señalado. La promitente vendedora se negó a celebrar la venta de la bodega, pese a encontrarse cumplida la condición del contrato escrito. Anunció que transferiría la bodega a un tercero.",
            "Conforme al {CC:1489}, declárese el incumplimiento y condénese a la demandada a celebrar la compraventa en los términos convenidos.",
            (Accessory(MEASURE, "Pide prohibición de enajenar", "Con arreglo al {target}, solicito prohibir la enajenación de la bodega prometida mientras se resuelve el pleito. El anuncio de venta identifica precisamente ese inmueble."),
             Accessory(DOC, "Acompaña antecedentes", "Pido agregar la promesa, la constancia notarial y el anuncio de venta."),
             Accessory(NOTICE, "Propone medio electrónico", "Propongo para mi parte las notificaciones al buzón declarado en la carpeta.")),
        ),
    ],
    "demanda_ejecutiva": [
        Pair(
            "obligacion_dar", "civil", "ejecutivo_civil",
            ("CPC:434", "CPC:438"),
            "derogado", "C_COM:1", "C_COM:libro-iv/1",
            "Solicita mandamiento por el saldo del precio",
            "Dos comerciantes pactaron por escritura pública el pago aplazado del precio de mercaderías adquiridas para reventa. La copia autorizada que sirve de título contiene el reconocimiento expreso de cuarenta unidades de fomento, vencidas hace un mes. La operación mercantil se encuentra comprendida en el {target}.",
            "De acuerdo con el {CPC:434#N° 2}, despáchese mandamiento de ejecución y embargo por el saldo líquido y sígase adelante hasta el entero pago con costas.",
        ),
        Pair(
            "hacer_no_hacer", "civil", "ejecutivo_de_hacer",
            ("CPC:530", "CPC:533"),
            "not_found", "CPC:533", "CPC:9999",
            "Pide ejecución de obligación de hacer",
            "En la escritura pública que sirve de título, la contratista se obligó a desmontar el andamio de la nave dentro de cinco días desde la recepción de la cubierta. En la misma escritura reconoció ocurrida la recepción. Transcurrido el término, las estructuras siguen ancladas y obstruyen la descarga.",
            "Según el {target}, despáchese mandamiento para que la deudora ejecute el desmontaje convenido y señálese plazo prudente para dar comienzo a los trabajos.",
            (Accessory(DOC, "Acompaña título", "Pido tener por acompañada la copia autorizada de la escritura."),),
        ),
        Pair(
            "obligacion_dar", "civil", "ejecutivo_civil",
            ("CPC:434", "CPC:438"),
            "ambiguous_code", "LEY_20886:8", "?8",
            "Demanda entrega ejecutiva de especie determinada",
            "El deudor reconoció por escritura pública la obligación de entregar la prensa hidráulica singularizada por sus características en el título. El término venció hace ocho días. La máquina sigue instalada en su bodega, según admite en su última comunicación. Se persigue la especie misma conforme al {CPC:438#N° 1}.",
            "Solicito despachar mandamiento para requerir de entrega al ejecutado, trabar embargo sobre la propia prensa y seguir la ejecución hasta que sea entregada.",
            (Accessory(DOC, "Agrega título", "Pido incorporar copia autorizada de la escritura y la comunicación en que el deudor da cuenta de la ubicación de la prensa."),
             Accessory(NOTICE, "Propone notificación", "Para las notificaciones a la ejecutante propongo el medio electrónico indicado al ingresar el escrito, conforme al {target}.")),
        ),
        Pair(
            "hacer_no_hacer", "civil", "ejecutivo_de_hacer",
            ("CPC:530", "CPC:532"),
            "parcialmente_derogado", "CPC:680#N° 8", "CPC:680",
            "Demanda ejecutiva de suscripción de instrumento",
            "Por avenimiento pasado ante el tribunal competente y autorizado por su ministro de fe, la deudora se obligó a otorgar el instrumento de cancelación de una garantía dentro de diez días. Vencido el plazo, pretende discutir en juicio sumario la rendición de cuentas con arreglo al {target}. El propio avenimiento declara liquidada la cuenta y deja pendiente únicamente la firma.",
            "Por el {CPC:532}, requiérase a la ejecutada para suscribir la cancelación dentro del término que se le fije y, en su defecto, proceda el tribunal en su nombre.",
            (Accessory(DOC, "Acompaña avenimiento", "Téngase por acompañada la copia autorizada del acta de avenimiento."),
             Accessory(OFFICE, "Pide exhorto", "Pido exhortar al juzgado del territorio en que la deudora tiene su domicilio para practicar allí el requerimiento.")),
        ),
    ],
    "contestacion_defensa_fondo": [
        Pair(
            "contestacion", "civil", "ordinario_civil",
            ("CPC:309", "CC:1568"),
            "derogado", "C_COM:11#inciso primero", "C_COM:11#inciso 2°",
            "Contesta demanda ordinaria de cobro",
            "La proveedora dirige el cobro contra el marido de la comerciante que hizo el pedido. La compradora casada en sociedad conyugal adquirió las mercaderías en el ejercicio de su comercio separado, situación prevista en el {target}. En todo caso, el recibo agregado por la propia actora reconoce el pago de la totalidad del precio por la compradora.",
            "Al evacuar el traslado solicito rechazar el cobro contra mi representado, quien no contrajo la obligación, y tener presente además que el crédito reclamado ya se extinguió por pago.",
        ),
        Pair(
            "excepcion_anomala", "civil", "ordinario_civil",
            ("CPC:310", "CC:2460"),
            "not_found", "CC:2460", "CC:9999",
            "Opone excepción de transacción",
            "Después de contestada la demanda por daños a la cubierta y antes de la citación para oír sentencia, las partes convinieron recíprocamente en reducir el precio y extinguir todas las pretensiones relativas a ese daño. El convenio, firmado por ambas, identifica este litigio y produce el efecto previsto en el {target}.",
            "En la oportunidad del {CPC:310}, téngase por opuesta la transacción y rechácese en definitiva la pretensión indemnizatoria comprendida en el acuerdo.",
            (Accessory(DOC, "Acompaña transacción", "Solicito agregar al expediente el convenio íntegro suscrito por las partes."),),
        ),
        Pair(
            "contestacion", "civil", "sumario_civil",
            ("CPC:680", "CC:1698"),
            "parcialmente_derogado", "CPC:680#N° 8", "CPC:680",
            "Contesta demanda de declaración de rendir cuenta",
            "En el comparendo de estilo esta parte presenta minuta de su contestación. La actora acude a la vía del {target} alegando administración de su puesto de feria. Sólo se arrendó a mi parte el mesón por un precio fijo. Las existencias eran propias y las ventas se hicieron por cuenta de la arrendataria.",
            "Solicito rechazar la demanda por faltar el encargo de administrar bienes ajenos del que la actora hace derivar la obligación de rendir cuenta.",
            (Accessory(EXPERT, "Pide exhibición", "Sírvase ordenar que la actora exhiba el talonario de recibos donde dejó constancia del arriendo."),
             Accessory(POWER, "Ratifica poder", "Con firma electrónica avanzada ratifico el mandato otorgado al abogado habilitado que interviene en el comparendo.")),
        ),
        Pair(
            "excepcion_anomala", "civil", "ordinario_civil",
            ("CPC:310", "CC:2515"),
            "ambiguous_code", "CPC:349", "?349",
            "Opone prescripción extintiva antes de la citación para sentencia",
            "La demanda ordinaria de cobro de un mutuo sin régimen especial fue notificada más de seis años después del vencimiento único. No hubo suspensión ni gestión interruptiva. La actora atribuye al demandado un reconocimiento posterior que éste niega. Recibida la causa a prueba, hago valer la prescripción en la oportunidad del {CPC:310}.",
            "Pido dar a la excepción la tramitación que corresponde y rechazar la demanda por prescripción de la acción ordinaria.",
            (Accessory(EXPERT, "Pide exhibición del original", "De acuerdo con el {target}, ordénese a la actora exhibir el original del supuesto reconocimiento que conserva en su poder."),
             Accessory(COPY, "Solicita copia autorizada", "Solicito copia autorizada del acta de notificación de la demanda.")),
        ),
    ],
    "oposicion_excepciones_ejecutivo": [
        Pair(
            "falta_requisitos_titulo", "civil", "ejecutivo_civil",
            ("CPC:464", "CPC:437"),
            "not_found", "CPC:464#N° 7", "CPC:464#N° 99",
            "Opone excepción de falta de exigibilidad",
            "Requerida de pago ayer, la ejecutada opone la excepción del {target}. La escritura hace exigible el último desembolso sólo al recibirse definitivamente la obra. La ejecutante acompañó una recepción provisoria que dejó pendientes los ensayos de carga. Ofrezco como prueba el texto del título y el acta invocada por la contraria.",
            "Téngase por formulada oposición en plazo y deniéguese la ejecución por faltar la exigibilidad actual de la obligación.",
        ),
        Pair(
            "otra_ejecutiva", "civil", "ejecutivo_civil",
            ("CPC:464", "CC:1568"),
            "derogado", "CC:1568", "CC:945",
            "Opone excepción de pago parcial",
            "Dentro de término desde el requerimiento, la ejecutada reconoce el saldo de dos de las cinco cuotas vencidas. Las otras tres fueron pagadas a la acreedora y recibidas con expresa imputación al crédito ejecutado. El pago efectivo de esas cuotas en los términos del {target} consta en los recibos que ofrezco como prueba.",
            "Al amparo del {CPC:464#N° 9}, acójase la excepción respecto de las tres cuotas satisfechas y limítese el mandamiento al saldo.",
            (Accessory(DOC, "Acompaña recibos", "Ruego incorporar los tres recibos emitidos por la ejecutante."),),
        ),
        Pair(
            "prescripcion_ejecutiva", "civil", "ejecutivo_civil",
            ("CPC:464", "CC:2515"),
            "parcialmente_derogado", "CPC:680#N° 7", "CPC:680",
            "Opone prescripción de la acción ejecutiva",
            "La demanda fundada en escritura pública de mutuo se presentó y notificó cuatro años después de su vencimiento único. En el intervalo no hubo abonos, reconocimientos ni demanda anterior. Consta la fecha en el título acompañado por la ejecutante. La vía sumaria del {target} que pudiere corresponder a una acción convertida en ordinaria es ajena a este apremio.",
            "Requerido de pago, dentro de plazo opongo la excepción del {CPC:464#N° 17} y pido denegar la ejecución por prescripción de la acción ejecutiva.",
            (Accessory(COPY, "Pide copias", "Solicito copias autorizadas de la demanda ejecutiva y de su cargo de ingreso."),
             Accessory(POWER, "Confiere poder", "Confiero mandato para este juicio al abogado habilitado que firma y acepta. Suscribimos con firma electrónica avanzada.")),
        ),
        Pair(
            "otra_ejecutiva", "civil", "ejecutivo_civil",
            ("CPC:464",),
            "ambiguous_code", "CPC:349", "?349",
            "Opone excepción de prórroga",
            "Después de otorgada la escritura de mutuo, la acreedora concedió una prórroga de seis meses en un anexo que ambas partes firmaron. Requirió de pago al deudor al segundo mes. Dentro de término invoco el {CPC:464#N° 11}. Ofrezco como prueba el anexo y la declaración de quienes presenciaron su firma.",
            "Téngase por opuesta la excepción de prórroga del plazo y rechácese la ejecución iniciada antes del nuevo vencimiento.",
            (Accessory(EXPERT, "Solicita exhibición", "Conforme al {target}, pido que la acreedora exhiba el original del anexo que retuvo al momento de la firma."),
             Accessory(STAY, "Pide apercibimiento", "Para el caso de negativa injustificada a exhibirlo, solicito además apercibir a la ejecutante con los apremios legales."),
             Accessory(RESERVE, "Reserva acciones", "Dejo expresamente a salvo la acción indemnizatoria por los deterioros sufridos por la maquinaria durante el retiro.")),
        ),
    ],
}
