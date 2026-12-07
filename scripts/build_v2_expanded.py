"""Build the authored, synthetic v2 split against the repository's pinned BCN corpus.

Each case has a subclass, receiving court, procedural stage and competing reading,
followed by the sum, grounds and prayer. Braces bind citations to corpus records.
A leading ! marks contextual citations excluded from the retrieval gold.
Within each class, successive pairs implement the three tiers.
"""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

from legal_eval.bcn_ingest import load_corpus_articles


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/dataset"
TIERS = ("borderline", "adversarial_distractor", "strict_normative")
COURTS = {
    "J": ("juzgado_civil", "S.J.L. EN LO CIVIL"),
    "A": ("corte_apelaciones", "ILTMA. CORTE DE APELACIONES"),
    "S": ("corte_suprema", "EXCMA. CORTE SUPREMA"),
}

CASES = """
@demanda_declarativa
ordinaria|J|inicio|Cumplimiento declarativo frente a ejecución de obligación de hacer
Pide cumplimiento de convenio.
La proveedora recibió íntegro el precio de una cámara de secado industrial. Vencido el plazo de instalación, discute incluso la existencia del acuerdo, que se celebró por intercambio de correos. Deduzco la acción del {CC:1489} por la vía del {CPC:3}.
Solicito que en sentencia definitiva se declare el contrato y se condene a la proveedora a instalar el equipo convenido.
sumaria|J|inicio|Declaración de rendir cuenta frente al juicio de cuentas
Pide declaración sobre administración.
La mandataria entregó un balance consolidado que mezcla dos patrimonios y sostiene que quedó relevada de rendir cuenta. El encargo escrito que acompaño establece expresamente ese deber. Mi pretensión se limita a la declaración prevista en el {CPC:680#8}.
Sírvase citar a comparendo y declarar que la demandada debe rendir cuenta de la administración del molino.
ordinaria|J|inicio|Demanda de resolución frente a desistimiento de demanda
Solicita poner término al vínculo y restituir el precio.
La compradora pagó al contado los hornos que la vendedora nunca entregó. Esta invoca el {!CC:1545} para sostener que el vínculo subsiste pese al incumplimiento. En ejercicio de la opción del {CC:1489} y conforme al {CPC:3}, demando a la vendedora.
Pido declarar resuelta la compraventa y ordenar la restitución de los ochenta millones de pesos pagados.
sumaria|J|inicio|Cobro de honorarios extrajudiciales frente a cobro ejecutivo
Deduce acción de cobro.
Como consultora medí las pérdidas térmicas de una planta y entregué el informe. El mandante rehúsa todo pago por estimarlo inútil e invoca la buena fe del {!CC:1546}. Acompaño el encargo y solicito el procedimiento del {CPC:680#3}.
Pido citar a las partes a audiencia y condenar al mandante a pagar los doce millones convenidos por la medición.
sumaria|J|inicio|Depósito necesario frente a restitución ordinaria
Presentación judicial.
Durante la evacuación del galpón por inundación, mi parte sólo pudo entregar las matrices al taller vecino. Pasada la emergencia, éste se niega a devolverlas. Invoco el {CPC:680#6}.
Pido dar a mi acción la tramitación señalada en esa disposición y condenar al taller a restituir las matrices individualizadas en el inventario.
ordinaria|J|inicio|Regla residual frente a tramitación sumaria por urgencia
Solicita lo que indica.
Dos fabricantes discrepan del alcance de la licencia de uso que pactaron para una matriz. No se ha previsto procedimiento especial. Conforme al {CPC:3}, someto a decisión la extensión de la cláusula cuarta cuya copia acompaño.
Pido declarar que la autorización se limita a una sola línea de producción, como establece el anexo técnico suscrito por ambas partes.

@demanda_ejecutiva
obligacion_dar|J|inicio|Ejecución directa frente a reconocimiento previo
Solicita mandamiento por saldo vencido.
La copia autorizada de la escritura de mutuo fija en quince millones el capital, pagadero en una sola cuota que venció hace dos meses. El deudor pidió informalmente una prórroga que mi parte rechazó. Hago valer el título del {CPC:434#2}.
Pido requerir de pago al mutuario y embargar bienes suficientes para cubrir el capital y las costas.
hacer_no_hacer|J|inicio|Ejecución de obra frente a indemnización por incumplimiento
Persigue prestación convenida.
Por escritura pública cuya copia autorizada acompaño, la contratista se obligó a instalar una compuerta conforme al plano protocolizado. El plazo expiró la semana pasada. Con arreglo al {CPC:530} y al {CPC:533} persigo la obra misma.
Pido se requiera a la contratista y se le señale plazo prudente para iniciar la instalación.
obligacion_dar|J|inicio|Ejecución de avenimiento frente a demanda de cumplimiento
Solicita despacho por cuota insoluta.
Al discutirse los daños del embalaje se invocó el {!CC:1556}. Las partes fijaron luego una suma única de seis millones en acta de avenimiento pasada ante tribunal competente y autorizada por su secretario. Vencida ayer sin pago, presento copia autorizada al amparo del {CPC:434#3}.
Pido despachar mandamiento de ejecución y embargo por esa suma.
hacer_no_hacer|J|inicio|Apremio para construir frente a resolución contractual
Pide requerimiento a la constructora.
La contraria discute la buena fe del mandante citando el {!CC:1546}. La sentencia firme acompañada le ordenó construir el acceso descrito en el plano pericial y ya expiró el plazo para cumplir. Deduzco ejecución conforme al {CPC:434#1}, al {CPC:530} y al {CPC:533}.
Sírvase requerir la construcción del acceso y fijar plazo para comenzar el trabajo.
obligacion_dar|J|inicio|Título perfeccionado frente a diligencia aún preparatoria
Presentación judicial.
Acompaño copia autorizada del acta en que la contraria admitió judicialmente deber nueve millones de pesos, vencidos el mes pasado, y del decreto que tuvo por concluida la diligencia. Invoco el {CPC:434#5}.
Pido librar la orden correspondiente por el capital reconocido, con costas.
hacer_no_hacer|J|inicio|Prestación material frente a entrega de especie
Solicita lo que indica.
Acompaño copia autorizada de la escritura en que la obligada asumió el refuerzo de cuatro pilares según el plano incorporado; el término pactado expiró ayer. Concurre el supuesto del {CPC:530}.
Pido que el mandamiento contenga las dos menciones del {CPC:533} respecto del trabajo descrito en dicho plano.

@gestion_preparatoria
reconocer_firma_confesar_deuda|J|inicio|Reconocimiento para ejecutar frente a exhibición prejudicial
Solicita comparecencia del suscriptor.
El comprador devolvió firmada una liquidación privada de tres millones pagaderos el mes pasado. Careciendo de título ejecutivo, acompaño ese original y solicito se cite al suscriptor en los términos del {CPC:435}.
Pido que reconozca su firma bajo el apercibimiento legal, aun cuando controvierta el saldo, conforme al {CPC:436}.
notificacion_protesto_o_titulo|J|inicio|Notificación a herederos frente a ejecución inmediata
Acompaña escritura y posesión efectiva.
La escritura pública de mutuo daba acción ejecutiva contra el causante por una cuota vencida hace quince días. Falleció antes del cobro. Individualizo en anexo a los dos herederos aceptantes y acompaño copia autorizada.
Pido practicar respecto de ambos la notificación judicial del {CC:1377} para poder iniciar la ejecución una vez transcurrido el término legal.
reconocer_firma_confesar_deuda|J|inicio|Confesión preparatoria frente a absolución de posiciones
Pide citación de la compradora.
La compradora discute la carga de acreditar el pago e invoca el {!CC:1698}. Conservo su correo que acepta la entrega y el saldo líquido de cinco millones, vencido hace dos semanas. Carezco de título ejecutivo y procedo conforme al {CPC:435}.
Pido citarla a confesar la deuda en audiencia dentro de quinto día desde la última notificación, con el apercibimiento legal.
notificacion_protesto_o_titulo|J|inicio|Notificación del protesto frente a demanda cambiaria ejecutiva
Solicita diligencia previa al cobro.
El suscriptor afirma haber pagado conforme al {!CC:1568}. El original del pagaré vencido hace diez días lleva firma sin autorización notarial y el protesto por falta de pago no fue personal.
Pido poner judicialmente el protesto en conocimiento del suscriptor para los efectos del {CPC:434#4}, con entrega de copia del acta.
notificacion_protesto_o_titulo|J|inicio|Actuación previa sucesoria frente a requerimiento de pago
Presentación judicial.
Fallecida la obligada, quedó sin tramitar el cobro de la cuota vencida el mes pasado. Acompaño copia autorizada de la escritura y antecedentes de la única heredera aceptante. Invoco el {CC:1377}.
Pido disponer exclusivamente la comunicación allí exigida y certificar en autos la fecha en que se practique.
reconocer_firma_confesar_deuda|J|inicio|Formación del título frente a despacho por instrumento privado
Solicita lo que indica.
El anexo privado firmado fija en dos millones el flete vencido la semana anterior. Acompaño el original para la diligencia del {CPC:435} y señalo como objeto la rúbrica al pie del anexo.
Ruego fijar día y hora y disponer la comparecencia bajo el apercibimiento del inciso final.

@medida_prejudicial_o_precautoria
prejudicial_preparatoria|J|inicio|Exhibición para demandar frente a secuestro cautelar
Pide exhibir la pieza que se reclamará.
Mi mandante pretende reivindicar una hélice de bronce en poder del futuro demandado. Bajo la pintura se conserva un número de fundición que resulta indispensable para individualizarla. Invoco el {CPC:273#2}.
Pido ordenar su exhibición para cotejar el número con el registro del astillero.
prejudicial_probatoria|J|inicio|Prueba anticipada frente a preparación del libelo
Solicita inspección de las cámaras de frío.
Deduzco esta gestión antes de demandar por daños a la instalación. Mañana se retirará el revestimiento por razones sanitarias y desaparecerán las huellas de filtración. El futuro demandado tiene domicilio en el asiento del tribunal.
Pido que, previo conocimiento de aquél, el tribunal inspeccione las cámaras conforme al {CPC:281} y deje constancia de las marcas de humedad.
precautoria|J|incidental|Retención cautelar frente a embargo ejecutivo
Solicita retener la suma individualizada.
En la causa pendiente se discuten perjuicios conforme al {!CC:1556}. Acompaño contrato y reconocimiento del daño, además del aviso de liquidación del único activo de la demandada. Identifico el saldo del precio que está por pagarle una distribuidora.
Pido que, conforme al {CPC:290#3} y al {CPC:295}, se retengan en poder de ésta sólo los seis millones demandados.
prejudicial_preparatoria|J|inicio|Firma para juicio declarativo frente a firma para cobro ejecutivo
Prepara acción sobre alcance de una autorización.
La futura demandada desconoce la firma de la autorización privada para usar una marca en ciertos envases. La controversia concierne al alcance del permiso según el {!CC:1545}. No se pactó prestación dineraria.
Pido se cite a la otorgante a la diligencia del {CPC:273#5} para preparar la demanda declarativa.
prejudicial_probatoria|J|inicio|Examen previo de testigo frente a declaración de la contraparte
Solicita lo que indica.
Para la futura acción por daños en la descarga, acompaño certificado del impedimento grave que amenaza con privarnos de la declaración del operario que abrió la bodega. Indico como puntos el estado del sello y la posición de los bultos.
Pido calificar esos puntos y practicar la diligencia del {CPC:286} con previo conocimiento de la futura demandada, domiciliada en esta ciudad.
precautoria|J|incidental|Restricción cautelar frente a nulidad de enajenación
Presentación judicial.
En el juicio sobre dominio del lote industrial, acompaño la inscripción y una oferta de venta del mismo predio firmada por la demandada ayer. Solicito la medida del {CPC:290#4} en relación con el {CPC:296}.
Pido decretarla sólo respecto del lote singularizado en la inscripción acompañada y oficiar al conservador para su inscripción.

@contestacion_defensa_fondo
contestacion|J|discusion|Negación de la obligación frente a ineptitud del libelo
Evacúa traslado sobre cobro de comisión.
La actora identifica con precisión la venta pero atribuye su celebración a una intermediación que jamás encargué. El único mensaje acompañado contiene una oferta unilateral sin aceptación. Contesto en los términos del {CPC:309}.
Pido rechazar la demanda por no haberse acreditado el acuerdo del que nacería la comisión, conforme al {CC:1698}.
excepcion_anomala|J|incidental|Pago posterior a la contestación frente a oposición ejecutiva
Acompaña recibo sobreviniente.
Ya recibida a prueba la causa ordinaria por cobro de bodegaje, y antes de la citación para sentencia, la actora recibió el total y otorgó finiquito escrito. Acompaño su original e invoco el {CPC:310}.
Pido tramitar esta defensa incidentalmente y reservar para definitiva el rechazo del cobro por pago efectivo.
contestacion|J|discusion|Defensa sobre cumplimiento frente a reconvención de perjuicios
Contesta traslado conferido.
La demanda cifra el daño emergente con apoyo en el {!CC:1556}. El propio registro de recepción acredita que entregamos la partida íntegra y a tiempo. Esta parte controvierte la existencia del incumplimiento imputado.
Pido tener por evacuada la contestación del {CPC:309} y absolver a mi parte de la condena solicitada.
excepcion_anomala|A|impugnacion|Transacción en alzada frente a desistimiento del recurso
Acompaña convenio y solicita pronunciamiento.
Antes de la vista de esta causa ordinaria, las partes pusieron término al litigio por concesiones recíprocas escritas. Aunque la demanda original invocó el {!CC:1489}, opongo la transacción acompañada en la oportunidad del {CPC:310}.
Pido conferir traslado y resolver en única instancia esta excepción, conforme al inciso final.
excepcion_anomala|J|incidental|Cosa juzgada tardía frente a litispendencia previa
Presentación judicial.
La causa ya fue recibida a prueba. Antes de la citación para sentencia acompaño fallo firme recaído entre las mismas partes, sobre la misma cosa y por idéntica causa de pedir. Hago valer la facultad del {CPC:310}.
Pido dar al antecedente el trámite de su inciso segundo y rechazar en definitiva la pretensión reiterada.
contestacion|J|discusion|Defensa en el período de discusión frente a petición incidental
Solicita lo que indica.
Dentro del traslado inicial, mi parte admite haber recibido las muestras pero niega que recibiera el lote facturado. La guía acompañada sólo enumera las muestras gratuitas. Comparezco en la oportunidad del {CPC:309}.
Pido tener por evacuado el traslado y rechazar íntegramente el cobro del lote.

@excepcion_dilatoria
incompetencia|J|discusion|Declinatoria previa frente a prevención orgánica
Cuestión previa al traslado de fondo.
La acción personal de cobro se dedujo fuera del domicilio de mi representada. No se estipuló lugar de cumplimiento ni prórroga; ésta es nuestra primera actuación dentro del emplazamiento. Invoco el {CPC:303#1}.
Pido que el tribunal se abstenga de conocer por corresponder el negocio al juez del domicilio de la demandada.
ineptitud_libelo|J|discusion|Defecto del petitorio frente a insuficiencia de prueba
Pide subsanar el libelo.
La narración describe tres equipos con distintos precios, pero la conclusión exige devolver «el equipo vendido» sin señalar cuál. En el término de emplazamiento opongo la excepción del {CPC:303#4} en relación con el {CPC:254#5}.
Solicito se ordene precisar el objeto de la pretensión para poder contestarla.
litispendencia|J|discusion|Pleito pendiente frente a cosa juzgada
Formula cuestión previa.
El actor funda su demanda de cumplimiento en el {!CC:1545}. Acompaño copias de otra causa aún en discusión entre las mismas partes, por el mismo suministro y con el mismo petitorio. Ambas demandas fueron notificadas.
Antes de contestar y dentro de término, pido acoger la excepción del {CPC:303#3} respecto de este segundo proceso.
otra_dilatoria|J|discusion|Personería del compareciente frente a inexistencia de mandato sustantivo
Objeta comparecencia.
El escrito inicial discute obligaciones contraídas por mandatario e invoca el {!CC:2160}. Distinto es el poder judicial exhibido por quien demanda a nombre de la sociedad: el instrumento corresponde a otra persona jurídica.
Dentro de emplazamiento, pido acoger la excepción del {CPC:303#2} y ordenar que se subsane la representación antes de contestar.
otra_dilatoria|J|discusion|Beneficio previo del fiador frente a defensa de fondo
Presentación judicial.
Me emplazan como fiador simple de una deuda civil. La fianza no contiene renuncia y el deudor principal, plenamente identificable, tiene bienes libres suficientes en Chile que individualizo con sus avalúos. En mi primera gestión invoco el {CPC:303#5}.
Pido dar curso a la defensa en el orden que prescribe esa disposición.
ineptitud_libelo|J|discusion|Vicio formal en juicio ordinario frente a excepción homónima en ejecución
Solicita lo que indica.
La demanda ordinaria transcribe dos convenios pero omite indicar de cuál derivaría el saldo y cómo se compone. Antes de responder al fondo y dentro del emplazamiento invoco el {CPC:303#4}.
Pido se disponga la corrección de aquella omisión y se dé luego el traslado correspondiente.

@oposicion_excepciones_ejecutivo
falta_requisitos_titulo|J|apremio|Fuerza ejecutiva frente a inexistencia de obligación
Opone excepción al cobro compulsivo.
Requerida de pago, mi parte acompaña el propio calendario inserto en la escritura: la única cuota vence el próximo año y no existe cláusula de aceleración. El capital puede estar determinado, pero hoy no es exigible.
En plazo, pido acoger la excepción del {CPC:464#7} y rechazar esta ejecución.
prescripcion_ejecutiva|J|apremio|Prescripción de la vía ejecutiva frente a extinción de toda acción
Opone excepción al mandamiento.
La escritura de mutuo ordinario fija un vencimiento único. Entre éste y la presentación de la demanda transcurrieron cuatro años completos sin suspensión, interrupción ni reconocimiento. Requerida mi parte, opone dentro de plazo el {CPC:464#17} en relación con el {CC:2515}.
Pido rechazar el cobro por esta vía por haber transcurrido el término propio de la acción ejecutiva.
otra_ejecutiva|J|apremio|Pago en ejecución frente a excepción anómala declarativa
Acompaña comprobante de transferencia.
El libelo invoca la fuerza del contrato conforme al {!CC:1545}. Requerida ayer, acompaño el recibo por el total firmado por la ejecutante antes de demandar, con identificación de la cuota y del comprobante bancario.
Solicito acoger por todo el capital la excepción del {CPC:464#9} y rechazar la ejecución.
falta_requisitos_titulo|J|apremio|Mérito contra el ejecutado frente a nulidad del contrato
Cuestiona alcance subjetivo del instrumento.
El ejecutante invoca la buena fe del {!CC:1546} y exhibe escritura suscrita sólo por la sociedad matriz. Se requirió de pago a su filial, persona jurídica distinta, que no figura como deudora ni garante y a la que no se atribuye sucesión.
En plazo pido acoger el {CPC:464#7} por carecer el título de fuerza contra esta ejecutada.
otra_ejecutiva|J|apremio|Espera convencional frente a inexigibilidad originaria
Presentación judicial.
Dentro del término contado desde el requerimiento, acompaño carta posterior al vencimiento en que la ejecutante me concede noventa días adicionales, aún pendientes. Invoco específicamente el {CPC:464#11}.
Pido recibir el instrumento y denegar la ejecución promovida durante dicho término.
prescripcion_ejecutiva|J|apremio|Excepción temporal ejecutiva frente a abandono del apremio
Solicita lo que indica.
La única cuota del mutuo escriturado fue exigible tres años y ocho meses antes de presentarse la demanda. En el intervalo no hubo reconocimiento ni actuación interruptiva ni causal de suspensión. Comparezco dentro del término posterior al requerimiento.
Pido aplicar el {CPC:464#17}, en su segunda hipótesis, según los plazos del {CC:2515}, y rechazar la ejecución.

@incidente_nulidad_procesal
vicio_procedimiento|J|incidental|Rescisión por fuerza mayor frente a abandono
Solicita rescindir actuaciones practicadas en rebeldía.
Una crecida aisló completamente al litigante que comparece personalmente con autorización del tribunal e impidió toda comunicación durante el traslado. Ayer se restableció el acceso. Ofrezco acreditar con el parte de emergencia tanto el impedimento absoluto como su cese.
Pido rescindir conforme al {CPC:79} lo obrado en mi rebeldía durante ese lapso y renovar el traslado.
falta_emplazamiento|J|incidental|Falta de noticia personal frente a mera disconformidad con el fallo
Promueve incidente con ofrecimiento de prueba.
Ninguna providencia se me hizo saber en persona. Las copias dejadas en portería fueron destruidas por una anegación antes de su entrega, sin intervención mía. Supe personalmente del juicio ayer al consultar por una retención.
Ofrezco el registro de la emergencia y pido rescindir lo obrado en mi rebeldía conforme al {CPC:80}.
vicio_procedimiento|J|incidental|Invalidación de diligencia frente a nulidad contractual
Reclama defecto de audiencia.
La actora atribuye al contrato fuerza obligatoria según el {!CC:1545}. Mi reclamo se refiere a la recepción de la única testimonial de cargo en audiencia adelantada sin noticia de esta parte. El testigo ya salió del país. Conocí el acta hoy y en esta primera gestión denuncio el perjuicio de no haber podido contrainterrogar.
Pido conforme al {CPC:83} anular la diligencia y los actos que dependan de ella, para que se reciba con intervención de ambas partes.
falta_emplazamiento|J|incidental|Rescisión del rebelde frente a excepción de pago
Pide retrotraer actuaciones.
El requerimiento extrajudicial mencionaba el {!CC:1568}, pero sólo ayer conocí personalmente estos autos declarativos. Ninguna providencia me fue comunicada en persona. Las copias subsidiarias omitían las páginas del petitorio, como acredita el juego foliado que acompaño; esa omisión me es ajena.
Pido la rescisión del {CPC:80} a fin de poder responder a la pretensión completa.
vicio_procedimiento|J|incidental|Rescisión por impedimento frente a defecto de notificación
Presentación judicial.
Fui personalmente notificado y estaba autorizado para litigar sin apoderado. Una hospitalización de urgencia, con pérdida de conciencia durante todo el término, me impidió actuar. Acompaño certificado y ofrezco prueba sobre el impedimento, que cesó ayer.
Pido se dé lugar a la petición del {CPC:79} respecto de lo actuado durante ese término.
falta_emplazamiento|J|incidental|Rescisión especial frente a nulidad procesal general
Solicita lo que indica.
El registro del edificio consigna que un tercero retiró por error el sobre destinado a mi unidad. Ofrezco el libro de entregas y la declaración del conserje. Ninguna resolución me fue comunicada personalmente y recién anteayer conocí el proceso seguido en mi rebeldía.
Ruego aplicar el {CPC:80} y ordenar la renovación de las actuaciones comprendidas en dicha disposición.

@incidente_termino_anormal
abandono_procedimiento|J|incidental|Inactividad en declarativo frente a prescripción de la acción
Pide término del procedimiento.
En el ordinario correspondía a las partes notificar la interlocutoria de prueba. Desde la resolución recaída en la última gestión útil transcurrieron ocho meses íntegros sin actividad de ninguna parte. Comparezco por la demandada, como primera gestión posterior.
Pido declarar el abandono conforme al {CPC:152} y al {CPC:153}.
desistimiento_demanda|J|incidental|Desistimiento después del emplazamiento frente a retiro
Formula petición respecto de la demanda notificada.
El receptor certificó la notificación de la demanda de entrega, aunque la contraria todavía no ha contestado. Con facultad especial expresa, por la actora manifiesto su voluntad de desistirse íntegramente de la demanda.
Pido tramitar la solicitud como incidente conforme al {CPC:148} y acogerla con el efecto del {CPC:150}.
abandono_procedimiento|J|apremio|Abandono ejecutivo posterior al fallo frente al plazo general de seis meses
Cuestión previa a nueva subasta.
La ejecutante invocó el {!CC:2515} al discutir la antigüedad de la deuda. Ejecutoriada la sentencia de remate, la última gestión útil del apremio fue la subasta desierta de hace tres años y dos meses. Sólo ahora se pidió nuevo día.
Como primera actuación del ejecutado tras la reanudación, solicito declarar el abandono conforme al inciso segundo del {CPC:153}.
desistimiento_demanda|J|incidental|Renuncia procesal de la actora frente a resolución del contrato
Solicita término de la causa.
Mi representada demandó la resolución del suministro al amparo del {!CC:1489}. Notificada y contestada la demanda, instruye desistirse de ella en su totalidad. Acompaño mandato con facultad especial expresa.
Pido conferir traslado de esta declaración según el {CPC:148} y aceptar el desistimiento.
abandono_procedimiento|J|incidental|Cómputo desde resolución útil frente a actuación inocua
Solicita lo que indica.
En la causa pendiente de notificación de la interlocutoria de prueba han pasado siete meses desde la resolución que la dictó. La única presentación intermedia pidió copia simple para archivo, sin impulsar la tramitación. Por la demandada hago valer el {CPC:152} en esta primera comparecencia posterior.
Pido tener presente el certificado de fechas y declarar la consecuencia prevista por dicha norma.
desistimiento_demanda|J|incidental|Extinción de la acción frente a retiro sin efectos
Presentación judicial.
Ya consta el emplazamiento de la única demandada. Por la actora, con poder especial acompañado en autos, formulo respecto de la totalidad del petitorio la solicitud de la segunda parte del {CPC:148}.
Pido dar traslado y, en su oportunidad, disponer el efecto previsto en el {CPC:150} respecto de ambas litigantes.

@inhabilidad_o_competencia_organica
implicancia|J|incidental|Antiguo abogado en la misma causa frente a asesoría ajena
Pide apartamiento del juez.
Recién notificada la designación del nuevo titular, acompaño escrito de esta misma causa en que patrocinó a la demandada antes de ingresar a la judicatura. Promuevo la causal del {COT:195#5} ante el propio tribunal unipersonal conforme al {COT:202}.
Pido declarar la inhabilidad y disponer que conozca quien legalmente lo subrogue.
recusacion|A|incidental|Hermano del patrocinante frente a ascendiente del abogado
Promueve inhabilidad de juez de letras.
Apenas conocida la designación y antes de gestionar en el fondo, acompaño certificados que acreditan que el juez civil es hermano de la abogada patrocinante de la actora. Invoco el {COT:196#2} ante esta Corte competente según el {COT:204}.
Pido declarar que el magistrado debe abstenerse de seguir conociendo.
competencia_organica|J|incidental|Radicación frente a incompetencia territorial originaria
Solicita se mantenga la radicación.
La contraparte invoca el {!CC:1545} y un acuerdo posterior para sostener que corresponde enviar el expediente a otro territorio. La causa ingresó y quedó legalmente radicada aquí antes del cambio de domicilio que motivó ese acuerdo.
Pido conservar el conocimiento del asunto conforme al {COT:109} y denegar la remisión.
recusacion|S|incidental|Testigo que integra la sala frente a opinión anticipada
Objeta integración anunciada.
El debate sobre el pago conforme al {!CC:1568} dio lugar a la declaración testimonial de quien ahora figura como ministro integrante de la sala de alzada. Acompaño el acta de su declaración sobre esta misma cuestión y la constancia de integración recién publicada.
Ante esta Corte, conforme al {COT:204}, pido acoger la causal del {COT:196#9} antes de la vista.
implicancia|J|incidental|Asignación testamentaria al juez frente a institución hecha por el juez
Presentación judicial.
Al tomar conocimiento hoy del testamento acompañado por la demandante, advertimos que ésta instituyó heredero al propio juez de letras que conoce del pleito. Acompañamos copia autorizada y promovemos la cuestión ante el titular.
Sírvase resolver conforme al {COT:195#9} y al {COT:202}, disponiendo la subrogación que proceda.
competencia_organica|J|incidental|Prevención entre tribunales frente a radicación por hecho sobreviniente
Solicita lo que indica.
La ley permitía ocurrir a cualquiera de dos juzgados. Este tribunal conoció primero según la certificación acompañada, pero propone excusarse porque el otro también habría podido intervenir desde un principio.
Pido aplicar la primera regla del {COT:112} y proveer la gestión pendiente.

@recurso_ordinario
hecho|A|impugnacion|Denegación del acceso a la alzada frente a apelación del fondo
Reclama negativa del inferior.
El juzgado denegó por extemporánea mi apelación de la sentencia definitiva ordinaria. El cargo electrónico acredita ingreso al octavo día hábil desde la notificación, dentro del término del {CPC:189}. La negativa me fue notificada ayer.
Conforme al {CPC:203}, pido que esta Corte declare admisible la apelación y requiera los antecedentes.
reposicion|J|impugnacion|Reconsideración de decreto firme frente a nulidad
Acompaña antecedente nuevo.
El decreto firme ordenó archivar los antecedentes por carecer el legajo de una pieza. Después del archivo apareció en custodia del tribunal el anexo original, según certificación que acompaño. Invoco el inciso primero del {CPC:181}.
Pido al mismo tribunal modificar su decreto, desarchivar y agregar la pieza recuperada.
apelacion|J|impugnacion|Enmienda en segunda instancia frente a casación por infracción de ley
Impugna sentencia definitiva.
Dentro de diez días desde la notificación, recurro del fallo ordinario de primera instancia que tuvo por impaga la última cuota. Invocó el {!CC:1698} pero omitió ponderar el recibo firmado agregado al folio de prueba. Fundo el recurso en el {CPC:186} y el {CPC:189}.
Solicito concederlo para que el superior revoque la condena respecto de esa cuota y mantenga lo demás.
reposicion|J|impugnacion|Corrección del decreto frente a oposición de fondo
Pide revisar decreto de agregación.
El debate principal versa sobre el {!CC:1556}. El decreto de ayer mandó agregar nuestro informe al cuaderno de costas cuando su carátula identifica el principal. Dentro de quinto día ocurro ante el tribunal que lo dictó.
Pido, conforme al {CPC:181}, modificar el decreto para que se agregue el informe al cuaderno principal.
hecho|A|impugnacion|Rectificación de efectos frente a denegación completa de la apelación
Presentación judicial.
En el ordinario se concedió únicamente en lo devolutivo la impugnación de la sentencia definitiva de primera instancia, sin que exista regla especial que excluya el efecto suspensivo. La certificación de ingreso al superior es de ayer.
Pido a esta Corte efectuar la declaración prevista en el inciso primero del {CPC:196} y comunicarla al inferior.
apelacion|J|impugnacion|Revisión de hechos por el superior frente a invalidación formal
Solicita lo que indica.
La sentencia definitiva de primera instancia tomó el presupuesto inicial como costo efectivo de reparación, pese a que la factura definitiva acredita la mitad. Notificada hace cuatro días, esta parte deduce la impugnación del {CPC:186}.
Ruego concederla para que el superior reduzca la condena de ocho a cuatro millones, según la factura incorporada al proceso.

@recurso_extraordinario
casacion_forma|A|impugnacion|Ultra petita frente a error sustantivo al cuantificar
Impugna fallo por exceso sobre el petitorio.
La sentencia de alzada añadió la restitución de una prensa cuando sólo se había demandado el precio de su uso. Ninguna norma autorizaba esa restitución de oficio. El vicio nació en el fallo y el perjuicio sólo se remedia invalidándolo.
Por la parte agraviada, con patrocinio habilitado, interpongo ante esta Corte para ante la Suprema el recurso fundado en el {CPC:768#4} y pido fallo de reemplazo ceñido al petitorio.
queja|A|impugnacion|Falta grave de arbitrador frente a casación formal arbitral
Recurre contra arbitrador.
La sentencia definitiva de única instancia ordenó por segunda vez el pago de la consignación que el propio arbitrador había entregado al acreedor en estos autos, pese a reconocer expresamente ese hecho. Acompaño copia de la entrega y certificado del expediente arbitral.
Dentro de quinto día pido a esta Corte corregir el abuso grave por la vía excepcional del {COT:545} y adoptar las medidas disciplinarias correspondientes.
casacion_forma|A|impugnacion|Decisiones incompatibles frente a interpretación del contrato
Deduce recurso de invalidación.
La sentencia definitiva de alzada razona sobre el {!CC:1546}. Su parte resolutiva ordena simultáneamente devolver la máquina y conservarla definitivamente en pago de la misma deuda. La incompatibilidad, nacida en el fallo, impide cumplirlo.
Al amparo del {CPC:768#7}, interpongo recurso para ante la Corte Suprema y pido invalidar el fallo y dictar reemplazo con una decisión ejecutable.
casacion_fondo|A|impugnacion|Error de derecho decisivo frente a revaloración de prueba
Solicita invalidación de sentencia de segunda instancia.
El fallo inapelable alude al {!CC:1546}, tiene por probado el incumplimiento de la vendedora y el cumplimiento íntegro de la compradora, pero rechaza la resolución sólo porque el contrato bilateral no contiene cláusula resolutoria expresa. Tal exigencia infringe el {CC:1489} y determinó el rechazo.
Sin alterar los hechos asentados, interpongo el recurso del {CPC:767} para ante la Suprema y pido fallo de reemplazo que acoja la resolución demandada.
casacion_forma|A|impugnacion|Defecto de integración frente a inhabilidad preventiva
Presentación judicial.
La copia autorizada de la definitiva de alzada lleva la firma de un ministro que no asistió a la vista, como consta en el acta. La discordancia sólo pudo conocerse al notificarse el fallo; su voto integró la mayoría.
Por la parte agraviada solicito para ante la Suprema aplicar el {CPC:768#3}, invalidar la sentencia y reponer la causa al estado de nueva vista ante sala legalmente integrada.
casacion_fondo|A|impugnacion|Aplicación de plazo equivocado frente a prescripción opuesta por primera vez
Solicita lo que indica.
La definitiva inapelable de esta Corte fijó en cuatro años el tiempo desde la exigibilidad hasta la notificación del cobro ordinario del mutuo, sin estatuto especial. Rechazó la demanda por aplicar a dicha acción el plazo de tres años. Acepto los hechos establecidos. La infracción del {CC:2515} decidió por sí sola el rechazo.
Conforme al {CPC:767}, pido que la Suprema invalide el fallo y dicte reemplazo desestimando la excepción y acogiendo el cobro cuya procedencia quedó asentada.
"""


CITATION = re.compile(r"\{(!?)(CC|CPC|COT):(\d+)(?:#(\d+))?\}")
NUMBERED_ITEM = re.compile(r"^\s*(\d+)(?:[°ºªa])?[.)]?\s*(.*)$")
STAGES = {"inicio", "discusion", "incidental", "apremio", "impugnacion"}


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def normalize(text):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def render_citations(text, corpus, articles, tags):
    def replace(match):
        context, code, number, item = match.groups()
        uid = f"{code}:{number}"
        provision = corpus[uid]["text"]
        if not provision.strip() or re.match(r"^.*?\.\s*Derogad[oa]\b", provision, re.I):
            raise ValueError(f"Missing or repealed provision: {uid}")
        suffix = ""
        if item:
            items = [NUMBERED_ITEM.match(line) for line in provision.splitlines()[1:]]
            if not any(m and m[1] == item and "derogad" not in m[2].lower() for m in items):
                raise ValueError(f"Missing or repealed numeral: {uid} #{item}")
            suffix = f" N° {item}"
            tags.add("numeral_especifico")
            if uid in {"COT:195", "COT:196"}:
                tags.add("causal_numerica_cot")
        if context:
            tags.add("distractor_" + code.lower())
        elif uid not in articles:
            articles.append(uid)
        return f"artículo {number}{suffix} del {code}"

    rendered = CITATION.sub(replace, text)
    if "{" in rendered or "}" in rendered:
        raise ValueError(f"Unresolved citation in {text}")
    return rendered


def build():
    taxonomy = yaml.safe_load((ROOT / "configs/taxonomy.yaml").read_text(encoding="utf-8"))
    classes = taxonomy["classes"]
    corpus = {r["uid"]: r for r in load_corpus_articles(ROOT / "data/codes")}
    seen = {
        normalize(row["text"])
        for name in ("dev", "test", "hard_normative")
        for row in read_rows(DATA / f"{name}.jsonl")
    }
    cases = []
    groups = CASES.strip().removeprefix("@").split("\n@")
    if len(groups) != 12 or len(classes) != 12:
        raise ValueError("Expected twelve classes")
    for class_idx, (group, spec) in enumerate(zip(groups, classes, strict=True), 1):
        label, *lines = group.strip().splitlines()
        if label != spec["id"] or len(lines) != 24:
            raise ValueError(f"Invalid class or case count: {label}")
        for i in range(6):
            meta, heading, grounds, prayer = lines[4*i:4*i+4]
            sub, court, stage, pair = meta.split("|")
            if sub not in spec["subclasses"] or stage not in STAGES or not pair.strip():
                raise ValueError(meta)
            level, address = COURTS[court]
            tier = TIERS[i // 2]
            tags = set()
            if tier == "borderline":
                tags.add("frontera_procesal")
            if tier == "strict_normative":
                if heading not in {"Presentación judicial.", "Solicita lo que indica."}:
                    raise ValueError(heading)
                tags.update(("suma_generica", "distincion_subclase"))
            articles = []
            text = render_citations(
                f"EN LO PRINCIPAL: {heading}\n\n{address}\n\n{grounds}\n\n{prayer}",
                corpus, articles, tags,
            )
            if not articles or (tier == "adversarial_distractor") != ("distractor_cc" in tags):
                raise ValueError(meta)
            key = normalize(text)
            if key in seen:
                raise ValueError(f"Duplicate: {meta}")
            seen.add(key)
            cases.append(dict(
                id=f"V2-C{class_idx:02}-{i+1:02}", split="v2_expanded", tier=tier,
                gold_label=label, gold_sublabel=sub, gold_articles=articles,
                confusion_pair=pair, difficulty_tags=sorted(tags), court_level=level,
                procedural_stage=stage, text=text,
            ))
        if {r["gold_sublabel"] for r in cases[-6:]} != set(spec["subclasses"]):
            raise ValueError(f"Missing subclass in {label}")
    return cases


if __name__ == "__main__":
    rows = build()
    destination = DATA / "v2_expanded.jsonl"
    destination.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
    )
    if read_rows(destination) != rows:
        raise ValueError("Dataset readback mismatch")
    print(f"{len(rows)} validated cases in {destination.name}")
    print(Counter(r["tier"] for r in rows))
    print(Counter(tag for r in rows for tag in r["difficulty_tags"]))
