function formato(numero, decimales = 2) { return Number(numero || 0).toFixed(decimales) }
function porcentaje(numero) { return `${formato(Number(numero || 0) * 100, 2)}%` }
function valorKappa(valor) { return valor === null || valor === undefined ? "Pendiente" : formato(valor, 4) }
function totalMatriz(matriz) { return (matriz.vp || 0) + (matriz.vn || 0) + (matriz.fp || 0) + (matriz.fn || 0) }
function tablaHTML(filas) {
    return `<div class="tabla-contenedor"><table>${filas.map((fila, indice) => `<tr>${fila.map(celda => indice === 0 ? `<th>${celda}</th>` : `<td>${celda}</td>`).join("")}</tr>`).join("")}</table></div>`
}
function matrizFilas(titulo, matriz) {
    const vp = matriz.vp || 0
    const fp = matriz.fp || 0
    const fn = matriz.fn || 0
    const vn = matriz.vn || 0
    return [
        [titulo, "Mal estado", "Buen estado", "Total"],
        ["Mal estado", vp, fp, vp + fp],
        ["Buen estado", fn, vn, fn + vn],
        ["Total", vp + fn, fp + vn, vp + fp + fn + vn],
        ["Fuente", "Elaboración propia con datos del estudio.", "", ""]
    ]
}
function filasEficacia(datos) {
    const sistema = datos.tabla_5.sistema
    const manual = datos.tabla_5.manual
    return [
        ["Método", "Accuracy", "Precisión", "Recall", "F1-Score", "Tasa de error"],
        ["Sistema de visión computacional", porcentaje(sistema.accuracy), porcentaje(sistema.precision), porcentaje(sistema.recall), porcentaje(sistema.f1), porcentaje(sistema.tasa_error)],
        ["Método manual tradicional", porcentaje(manual.accuracy), porcentaje(manual.precision), porcentaje(manual.recall), porcentaje(manual.f1), porcentaje(manual.tasa_error)],
        ["Fuente", "Elaboración propia con datos del estudio.", "", "", "", ""]
    ]
}
function filasEficiencia(datos) {
    const sistema = datos.tabla_6.sistema
    const manual = datos.tabla_6.manual
    return [
        ["Método", "N de lotes", "Tiempo mínimo", "Tiempo máximo", "Tiempo promedio", "Desviación estándar"],
        ["Sistema de visión computacional", sistema.n_lotes, `${formato(sistema.minimo, 3)} s`, `${formato(sistema.maximo, 3)} s`, `${formato(sistema.promedio, 3)} s`, `${formato(sistema.desviacion, 3)} s`],
        ["Método manual tradicional", manual.n_lotes, `${formato(manual.minimo, 3)} s`, `${formato(manual.maximo, 3)} s`, `${formato(manual.promedio, 3)} s`, `${formato(manual.desviacion, 3)} s`],
        ["Fuente", "Elaboración propia con datos del estudio.", "", "", "", ""]
    ]
}
function filasVariabilidad(datos) {
    const sistema = datos.tabla_7.sistema
    const manual = datos.tabla_7.manual
    return [
        ["Método", "N de lotes", "Error promedio", "Desviación estándar del error"],
        ["Sistema de visión computacional", sistema.lotes, porcentaje(sistema.error_promedio), formato(sistema.desviacion, 4)],
        ["Método manual tradicional", manual.lotes, porcentaje(manual.error_promedio), formato(manual.desviacion, 4)],
        ["Fuente", "Elaboración propia con datos del estudio.", "", ""]
    ]
}
function textoTabla(filas) { return filas.map(fila => fila.join("\t")).join("\n") }
async function copiarTexto(texto) { await navigator.clipboard.writeText(texto); alert("Copiado al portapapeles.") }
function textoMatrizSistema(datos) {
    const m = datos.tabla_3
    const total = totalMatriz(m)
    return `<p><strong>Descripción:</strong> La Tabla 3 organiza ${total} unidades supervisadas comparando la clasificación del sistema frente al Gold Standard. VP=${m.vp} indica potas en mal estado detectadas correctamente; FP=${m.fp} indica potas buenas marcadas como mal estado; FN=${m.fn} indica potas en mal estado no detectadas; VN=${m.vn} indica potas buenas clasificadas correctamente.</p>`
}
function textoMatrizManual(datos) {
    const m = datos.tabla_4
    const total = totalMatriz(m)
    return `<p><strong>Descripción:</strong> La Tabla 4 organiza ${total} unidades supervisadas comparando el método manual tradicional frente al Gold Standard. Permite evaluar si el clasificador humano coincide con la misma referencia usada para el sistema de visión computacional.</p>`
}
function textoEficacia(datos) {
    const s = datos.tabla_5.sistema
    const m = datos.tabla_5.manual
    const lectura = s.f1 > m.f1 ? "el sistema presenta mejor equilibrio entre precisión y recall" : "el método manual presenta un resultado igual o superior en F1-Score"
    return `<p><strong>Descripción:</strong> La Tabla 5 resume la eficacia de ambos métodos. El Accuracy mide aciertos totales, la precisión mide cuántas potas marcadas como mal estado realmente lo eran, el recall mide cuántas potas malas fueron detectadas y el F1-Score resume precisión y recall. Según los datos actuales, ${lectura}.</p>`
}
function textoEficiencia(datos) {
    const s = datos.tabla_6.sistema
    const m = datos.tabla_6.manual
    const diferencia = Number(m.promedio || 0) - Number(s.promedio || 0)
    const lectura = diferencia > 0 ? `el sistema reduce el tiempo promedio en ${formato(diferencia, 3)} segundos por lote o volumen evaluado` : "no se observa una reducción descriptiva del tiempo promedio del sistema frente al método manual"
    return `<p><strong>Descripción:</strong> La Tabla 6 compara los tiempos de clasificación. Esta tabla solo corresponde al proceso de clasificación binaria; no incluye descarga, traslado, carga al camión, acondicionamiento con hielo ni transporte. Según los datos actuales, ${lectura}.</p>`
}
function textoVariabilidad(datos) {
    const s = datos.tabla_7.sistema
    const m = datos.tabla_7.manual
    const lectura = Number(s.desviacion || 0) < Number(m.desviacion || 0) ? "el sistema presenta menor variabilidad del error" : "el método manual presenta igual o menor variabilidad del error"
    return `<p><strong>Descripción:</strong> La Tabla 7 evalúa la consistencia. Una menor desviación estándar del error indica que el método mantiene un comportamiento más estable entre lotes. Según los datos actuales, ${lectura}.</p>`
}
function textoGeneral(datos) {
    const s = datos.tabla_5.sistema
    const m = datos.tabla_5.manual
    const es = datos.tabla_6.sistema
    const em = datos.tabla_6.manual
    const vs = datos.tabla_7.sistema
    const vm = datos.tabla_7.manual
    return `Con los registros actualmente cargados en el software, se evaluaron ${datos.resumen.lotes_con_registros} lotes o volúmenes evaluados y ${datos.resumen.unidades_supervisadas} unidades supervisadas frente al Gold Standard. La matriz de confusión del sistema de visión computacional presentó VP=${datos.tabla_3.vp}, FP=${datos.tabla_3.fp}, FN=${datos.tabla_3.fn} y VN=${datos.tabla_3.vn}. A partir de ello, el sistema obtuvo Accuracy=${porcentaje(s.accuracy)}, precisión=${porcentaje(s.precision)}, recall=${porcentaje(s.recall)}, F1-Score=${porcentaje(s.f1)} y tasa de error=${porcentaje(s.tasa_error)}.\n\nEl método manual tradicional presentó VP=${datos.tabla_4.vp}, FP=${datos.tabla_4.fp}, FN=${datos.tabla_4.fn} y VN=${datos.tabla_4.vn}. Sus métricas fueron Accuracy=${porcentaje(m.accuracy)}, precisión=${porcentaje(m.precision)}, recall=${porcentaje(m.recall)}, F1-Score=${porcentaje(m.f1)} y tasa de error=${porcentaje(m.tasa_error)}.\n\nRespecto a la eficiencia operativa, el sistema de visión computacional registró un tiempo promedio de ${formato(es.promedio, 3)} segundos por lote o volumen evaluado, mientras que el método manual tradicional registró ${formato(em.promedio, 3)} segundos. En cuanto a la consistencia, el sistema presentó una desviación estándar del error de ${formato(vs.desviacion, 4)}, mientras que el método manual presentó ${formato(vm.desviacion, 4)}. La concordancia del Gold Standard mediante Kappa de Fleiss fue ${valorKappa(datos.kappa_fleiss.valor)}.`
}
function pintar(datos) {
    const pendientes = Math.max(0, Number(datos.resumen.unidades_validas || 0) - Number(datos.resumen.unidades_supervisadas || 0))
    document.getElementById("resLotes").textContent = datos.resumen.lotes_con_registros
    document.getElementById("resUnidades").textContent = datos.resumen.unidades_supervisadas
    document.getElementById("resPendientes").textContent = pendientes
    document.getElementById("resKappa").textContent = valorKappa(datos.kappa_fleiss.valor)
    const tablaSistema = matrizFilas("Clasificación del sistema / Gold Standard", datos.tabla_3)
    const tablaManual = matrizFilas("Clasificación manual / Gold Standard", datos.tabla_4)
    const tablaEficacia = filasEficacia(datos)
    const tablaEficiencia = filasEficiencia(datos)
    const tablaVariabilidad = filasVariabilidad(datos)
    document.getElementById("tablaSistema").innerHTML = tablaHTML(tablaSistema)
    document.getElementById("tablaManual").innerHTML = tablaHTML(tablaManual)
    document.getElementById("tablaEficacia").innerHTML = tablaHTML(tablaEficacia)
    document.getElementById("tablaEficiencia").innerHTML = tablaHTML(tablaEficiencia)
    document.getElementById("tablaVariabilidad").innerHTML = tablaHTML(tablaVariabilidad)
    document.getElementById("textoTablaSistema").innerHTML = textoMatrizSistema(datos)
    document.getElementById("textoTablaManual").innerHTML = textoMatrizManual(datos)
    document.getElementById("textoTablaEficacia").innerHTML = textoEficacia(datos)
    document.getElementById("textoTablaEficiencia").innerHTML = textoEficiencia(datos)
    document.getElementById("textoTablaVariabilidad").innerHTML = textoVariabilidad(datos)
    document.getElementById("textoResultados").value = textoGeneral(datos)
    window.tablasResultados = { tablaSistema, tablaManual, tablaEficacia, tablaEficiencia, tablaVariabilidad }
    window.textoCompletoResultados = [
        "Tabla 3. Matriz de confusión del sistema de visión computacional frente al Gold Standard.",
        textoTabla(tablaSistema),
        document.getElementById("textoTablaSistema").innerText,
        "",
        "Tabla 4. Matriz de confusión del método manual tradicional frente al Gold Standard.",
        textoTabla(tablaManual),
        document.getElementById("textoTablaManual").innerText,
        "",
        "Tabla 5. Comparación descriptiva de eficacia de clasificación.",
        textoTabla(tablaEficacia),
        document.getElementById("textoTablaEficacia").innerText,
        "",
        "Tabla 6. Comparación descriptiva de eficiencia operativa.",
        textoTabla(tablaEficiencia),
        document.getElementById("textoTablaEficiencia").innerText,
        "",
        "Tabla 7. Comparación descriptiva de variabilidad del error.",
        textoTabla(tablaVariabilidad),
        document.getElementById("textoTablaVariabilidad").innerText,
        "",
        document.getElementById("textoResultados").value
    ].join("\n")
}
async function cargarResultados() {
    const respuesta = await fetch("/api/resultados")
    const datos = await respuesta.json()
    pintar(datos)
}
document.querySelectorAll(".copiar-tabla").forEach(boton => boton.addEventListener("click", () => copiarTexto(textoTabla(window.tablasResultados[boton.dataset.tabla] || []))))
document.getElementById("btnCopiarTexto").addEventListener("click", () => copiarTexto(document.getElementById("textoResultados").value))
document.getElementById("btnCopiarTodo").addEventListener("click", () => copiarTexto(window.textoCompletoResultados || ""))
document.getElementById("btnActualizarResultados").addEventListener("click", cargarResultados)
cargarResultados()
setInterval(cargarResultados, 5000)
