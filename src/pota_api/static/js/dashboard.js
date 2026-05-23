let desplazamientoRegistros = 0
const limiteRegistros = 50
let cargandoRegistros = false
let todasEmbarcaciones = []
let paginaEmbarcaciones = 1
const embarcacionesPorPagina = 7

function formato(numero, decimales = 2) { return Number(numero || 0).toFixed(decimales) }
function prepararCanvas(canvas) { const ratio = window.devicePixelRatio || 1; const ancho = canvas.clientWidth; const alto = canvas.clientHeight; canvas.width = ancho * ratio; canvas.height = alto * ratio; const ctx = canvas.getContext("2d"); ctx.setTransform(ratio, 0, 0, ratio, 0, 0); return { ctx, ancho, alto } }
function rectRedondeado(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r); ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h); ctx.lineTo(x + r, y + h); ctx.quadraticCurveTo(x, y + h, x, y + h - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath() }
function dibujarBarras(canvas, etiquetas, valores) { const { ctx, ancho, alto } = prepararCanvas(canvas); ctx.clearRect(0, 0, ancho, alto); const maximo = Math.max(...valores, 1); const margen = 36; const espacio = (ancho - margen * 2) / Math.max(valores.length, 1); ctx.font = "13px Segoe UI"; valores.forEach((valor, i) => { const altura = (alto - 90) * valor / maximo; const x = margen + i * espacio + 14; const y = alto - 42 - altura; const grad = ctx.createLinearGradient(0, y, 0, alto - 42); grad.addColorStop(0, "#00a878"); grad.addColorStop(1, "#126782"); ctx.fillStyle = grad; rectRedondeado(ctx, x, y, Math.max(32, espacio - 28), altura, 12); ctx.fill(); ctx.fillStyle = "#0f172a"; ctx.fillText(formato(valor, 1), x, y - 8); ctx.fillStyle = "#64748b"; ctx.fillText((etiquetas[i] || "").slice(0, 16), x, alto - 18) }) }
function dibujarDona(canvas, valores, etiquetas) { const { ctx, ancho, alto } = prepararCanvas(canvas); ctx.clearRect(0, 0, ancho, alto); const total = valores.reduce((a, b) => a + b, 0) || 1; const colores = ["#00a878", "#d1495b", "#f6a04d"]; let inicio = -Math.PI / 2; valores.forEach((valor, i) => { const angulo = valor / total * Math.PI * 2; ctx.beginPath(); ctx.moveTo(ancho / 2, alto / 2); ctx.arc(ancho / 2, alto / 2, 105, inicio, inicio + angulo); ctx.closePath(); ctx.fillStyle = colores[i]; ctx.fill(); inicio += angulo }); ctx.beginPath(); ctx.arc(ancho / 2, alto / 2, 62, 0, Math.PI * 2); ctx.fillStyle = "rgba(255,255,255,.96)"; ctx.fill(); ctx.fillStyle = "#0f172a"; ctx.font = "700 24px Segoe UI"; ctx.textAlign = "center"; ctx.fillText(total, ancho / 2, alto / 2 + 8); ctx.textAlign = "left"; etiquetas.forEach((etiqueta, i) => { ctx.fillStyle = colores[i]; ctx.fillRect(18, 24 + i * 26, 14, 14); ctx.fillStyle = "#334155"; ctx.font = "13px Segoe UI"; ctx.fillText(`${etiqueta}: ${valores[i]}`, 40, 36 + i * 26) }) }
function pintarMatriz(elemento, matriz) { elemento.innerHTML = `<div class="celda"><span>VP mal estado correcto</span><strong>${matriz.vp}</strong></div><div class="celda"><span>FP bueno marcado como malo</span><strong>${matriz.fp}</strong></div><div class="celda"><span>FN mal estado no detectado</span><strong>${matriz.fn}</strong></div><div class="celda"><span>VN buen estado correcto</span><strong>${matriz.vn}</strong></div>` }
function pintarMetricas(elemento, metricas) { const items = [["Accuracy", metricas.accuracy], ["Precisión", metricas.precision], ["Recall", metricas.recall], ["F1-Score", metricas.f1], ["Tasa de error", metricas.tasa_error]]; elemento.innerHTML = items.map(([nombre, valor]) => `<div class="item-metrica"><strong>${nombre}</strong><div class="barra-metrica"><div style="width:${Math.min(valor * 100, 100)}%"></div></div><span>${formato(valor * 100, 1)}%</span></div>`).join("") }
function etiqueta(valor) { if (valor === "buen_estado") return "Buen estado"; if (valor === "mal_estado") return "Mal estado"; if (valor === "objeto_no_reconocido") return "Objeto"; if (valor === "no_pota") return "No pota"; return valor || "" }
function filaRegistro(r) { return `<tr><td>${r.id}</td><td>${(r.fecha_hora || "").replace("T", " ")}</td><td>${etiqueta(r.clase_sistema)}</td><td>${etiqueta(r.clase_final)}</td><td>${etiqueta(r.metodo_manual)}</td><td>${etiqueta(r.gold_standard)}</td><td>${r.estado_revision || ""}</td><td>${r.incidencia || ""}</td></tr>` }
function construirBotonPagina(texto, pagina, activo = false, deshabilitado = false) {
    return `<button class="boton-pagina ${activo ? "activo" : ""}" data-pagina="${pagina}" ${deshabilitado ? "disabled" : ""}>${texto}</button>`
}
function rangoPaginas(paginaActual, totalPaginas) {
    if (totalPaginas <= 10) return Array.from({ length: totalPaginas }, (_, i) => i + 1)
    const paginas = [1]
    const inicio = Math.max(2, paginaActual - 2)
    const fin = Math.min(totalPaginas - 1, paginaActual + 2)
    if (inicio > 2) paginas.push("...")
    for (let i = inicio; i <= fin; i++) paginas.push(i)
    if (fin < totalPaginas - 1) paginas.push("...")
    paginas.push(totalPaginas)
    return paginas
}
function pintarPaginacionEmbarcaciones(totalPaginas) {
    const contenedor = document.getElementById("paginacionEmbarcaciones")
    if (!contenedor) return
    if (totalPaginas <= 1) {
        contenedor.innerHTML = ""
        return
    }
    const piezas = []
    piezas.push(construirBotonPagina("Anterior", Math.max(1, paginaEmbarcaciones - 1), false, paginaEmbarcaciones === 1))
    rangoPaginas(paginaEmbarcaciones, totalPaginas).forEach(pagina => {
        if (pagina === "...") piezas.push(`<span class="puntos-pagina">...</span>`)
        else piezas.push(construirBotonPagina(pagina, pagina, pagina === paginaEmbarcaciones))
    })
    piezas.push(construirBotonPagina("Siguiente", Math.min(totalPaginas, paginaEmbarcaciones + 1), false, paginaEmbarcaciones === totalPaginas))
    contenedor.innerHTML = piezas.join("")
    contenedor.querySelectorAll(".boton-pagina").forEach(boton => {
        boton.addEventListener("click", () => {
            const pagina = Number(boton.dataset.pagina)
            if (!Number.isFinite(pagina)) return
            paginaEmbarcaciones = pagina
            pintarEmbarcaciones(false)
        })
    })
}
function pintarEmbarcaciones(reiniciar = false) {
    if (reiniciar) paginaEmbarcaciones = 1
    const ordenadas = [...todasEmbarcaciones].sort((a, b) => Number(b.id) - Number(a.id))
    const total = ordenadas.length
    const totalPaginas = Math.max(1, Math.ceil(total / embarcacionesPorPagina))
    paginaEmbarcaciones = Math.min(Math.max(1, paginaEmbarcaciones), totalPaginas)
    const inicio = (paginaEmbarcaciones - 1) * embarcacionesPorPagina
    const fin = Math.min(inicio + embarcacionesPorPagina, total)
    const visibles = ordenadas.slice(inicio, fin)
    document.getElementById("tablaEmbarcaciones").innerHTML = visibles.map(e => `
        <tr data-id="${e.id}">
            <td>${e.id}</td>
            <td><input class="entrada-tabla nombre" value="${e.nombre}"></td>
            <td><input class="entrada-tabla fecha" type="date" value="${e.fecha}"></td>
            <td><input class="entrada-tabla maximo" type="number" min="0.01" step="0.01" value="${e.tonelaje_maximo}"></td>
            <td><input class="entrada-tabla efectivas" type="number" min="0.01" step="0.01" value="${e.toneladas}"></td>
            <td>${e.registros}</td>
            <td><button class="boton secundario guardar-embarcacion">Guardar</button></td>
        </tr>
    `).join("")
    document.querySelectorAll(".guardar-embarcacion").forEach(boton => boton.addEventListener("click", guardarEmbarcacion))
    const resumen = document.getElementById("mostradosEmbarcaciones")
    if (resumen) resumen.textContent = total ? `Mostrando ${inicio + 1}-${fin} de ${total} embarcaciones.` : "Mostrando 0 embarcaciones."
    pintarPaginacionEmbarcaciones(totalPaginas)
}
async function guardarEmbarcacion(evento) {
    const fila = evento.target.closest("tr")
    const datos = {
        jornada_id: fila.dataset.id,
        nombre_embarcacion: fila.querySelector(".nombre").value,
        fecha: fila.querySelector(".fecha").value,
        tonelaje_maximo: fila.querySelector(".maximo").value,
        toneladas_efectivas: fila.querySelector(".efectivas").value,
    }
    const respuesta = await fetch("/api/jornada/actualizar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(datos) })
    const salida = await respuesta.json()
    if (!respuesta.ok) { alert(salida.error || "No se pudieron guardar los cambios."); return }
    evento.target.textContent = "Guardado"
    const id = Number(fila.dataset.id)
    const elemento = todasEmbarcaciones.find(e => Number(e.id) === id)
    if (elemento) {
        elemento.nombre = datos.nombre_embarcacion
        elemento.fecha = datos.fecha
        elemento.tonelaje_maximo = Number(datos.tonelaje_maximo)
        elemento.toneladas = Number(datos.toneladas_efectivas)
    }
    setTimeout(() => { evento.target.textContent = "Guardar" }, 1200)
}
async function cargarRegistros(reiniciar = false) {
    if (cargandoRegistros) return
    cargandoRegistros = true
    const boton = document.getElementById("btnMasRegistros")
    if (boton) boton.textContent = "Cargando..."
    if (reiniciar) {
        desplazamientoRegistros = 0
        document.getElementById("tablaRegistros").innerHTML = ""
    }
    const respuesta = await fetch(`/api/dashboard/registros?limite=${limiteRegistros}&desplazamiento=${desplazamientoRegistros}`)
    const datos = await respuesta.json()
    document.getElementById("tablaRegistros").insertAdjacentHTML("beforeend", datos.registros.map(filaRegistro).join(""))
    desplazamientoRegistros = datos.mostrados
    document.getElementById("mostradosRegistros").textContent = `Mostrando ${datos.mostrados} de ${datos.total} registros.`
    if (boton) {
        boton.style.display = datos.hay_mas ? "inline-flex" : "none"
        boton.textContent = "Ver registros anteriores"
    }
    cargandoRegistros = false
}
async function cargarDashboard() {
    const respuesta = await fetch("/api/dashboard")
    const datos = await respuesta.json()
    document.getElementById("toneladasTotal").textContent = formato(datos.toneladas.total, 1)
    document.getElementById("toneladasExportacion").textContent = formato(datos.toneladas.exportacion, 1)
    document.getElementById("toneladasMercado").textContent = formato(datos.toneladas.mercado_descarte, 1)
    document.getElementById("registrosValidos").textContent = datos.conteos.total_validos
    document.getElementById("supervisados").textContent = datos.supervision.supervisados
    document.getElementById("pendientesSupervision").textContent = datos.supervision.pendientes
    document.getElementById("tiempoSistemaPromedio").textContent = formato(datos.tiempos.sistema_promedio, 2)
    document.getElementById("tiempoManualPromedio").textContent = formato(datos.tiempos.manual_promedio, 2)
    dibujarDona(document.getElementById("graficoDistribucion"), [datos.conteos.buenos, datos.conteos.malos, datos.conteos.incidencias], ["Buen estado", "Mal estado", "Incidencias"])
    dibujarBarras(document.getElementById("graficoEmbarcaciones"), datos.embarcaciones.map(e => e.nombre), datos.embarcaciones.map(e => Number(e.toneladas)))
    pintarMatriz(document.getElementById("matrizSistema"), datos.matriz_sistema)
    pintarMatriz(document.getElementById("matrizManual"), datos.matriz_manual)
    pintarMetricas(document.getElementById("metricasSistema"), datos.metricas_sistema)
    pintarMetricas(document.getElementById("metricasManual"), datos.metricas_manual)
    document.getElementById("variabilidadError").innerHTML = `<div class="item-metrica"><strong>Sistema</strong><div class="barra-metrica"><div style="width:${Math.min(datos.supervision.variabilidad_sistema.desviacion * 100, 100)}%"></div></div><span>${formato(datos.supervision.variabilidad_sistema.desviacion, 4)}</span></div><div class="item-metrica"><strong>Manual</strong><div class="barra-metrica"><div style="width:${Math.min(datos.supervision.variabilidad_manual.desviacion * 100, 100)}%"></div></div><span>${formato(datos.supervision.variabilidad_manual.desviacion, 4)}</span></div>`
    document.getElementById("variabilidadDetalle").innerHTML = `<p><strong>Sistema:</strong> ${datos.supervision.jornadas_evaluadas_sistema} jornadas evaluadas, error promedio ${formato(datos.supervision.variabilidad_sistema.error_promedio * 100, 1)}%.</p><p><strong>Manual:</strong> ${datos.supervision.jornadas_evaluadas_manual} jornadas evaluadas, error promedio ${formato(datos.supervision.variabilidad_manual.error_promedio * 100, 1)}%.</p>`
    document.getElementById("comparacionTiempos").innerHTML = `<div class="item-metrica"><strong>Sistema</strong><div class="barra-metrica"><div style="width:${Math.min(datos.tiempos.sistema_promedio * 20, 100)}%"></div></div><span>${formato(datos.tiempos.sistema_promedio, 2)} s</span></div><div class="item-metrica"><strong>Manual</strong><div class="barra-metrica"><div style="width:${Math.min(datos.tiempos.manual_promedio * 20, 100)}%"></div></div><span>${formato(datos.tiempos.manual_promedio, 2)} s</span></div>`
    document.getElementById("tiemposDetalle").innerHTML = `<p><strong>Diferencia promedio:</strong> ${formato(datos.tiempos.diferencia_promedio, 2)} segundos por unidad revisada.</p><p><strong>Lectura:</strong> si el tiempo del sistema es menor que el manual, el prototipo muestra ventaja en eficiencia operativa.</p>`
    document.getElementById("modeloInfo").textContent = `${datos.modelo.nombre}: ${datos.modelo.detalle}`
    todasEmbarcaciones = datos.embarcaciones || []
    pintarEmbarcaciones(true)
    await cargarRegistros(true)
}
document.getElementById("btnMasRegistros").addEventListener("click", () => cargarRegistros(false))
cargarDashboard()
