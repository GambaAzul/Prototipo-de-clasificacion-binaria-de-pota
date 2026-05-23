let desplazamientoSupervision = 0
const limiteSupervision = 120
let cargandoSupervision = false

function etiqueta(valor) {
    if (valor === "buen_estado") return "Buen estado";
    if (valor === "mal_estado") return "Mal estado";
    return "Pendiente";
}
function botonActivo(valor, comparar) { return valor === comparar ? "activo" : "" }
function grupoBotones(nombreGrupo, valorActual) {
    return `
        <div class="grupo-opciones" data-grupo="${nombreGrupo}" data-valor="${valorActual || ""}">
            <button type="button" class="opcion ${botonActivo(valorActual, "buen_estado")}" data-valor="buen_estado">Buen estado</button>
            <button type="button" class="opcion ${botonActivo(valorActual, "mal_estado")}" data-valor="mal_estado">Mal estado</button>
        </div>
    `
}
function filaSupervision(r) {
    return `
        <tr data-id="${r.id}">
            <td>${r.id}</td>
            <td>${r.nombre_embarcacion}</td>
            <td><span class="pill ${r.clase_sistema}">${etiqueta(r.clase_sistema)}</span></td>
            <td>${grupoBotones("manual", r.metodo_manual)}</td>
            <td>${grupoBotones("gold", r.gold_standard)}</td>
            <td class="estado-fila">${r.estado_revision}</td>
            <td><button class="boton secundario guardar">Guardar</button></td>
        </tr>`
}
function activarBotonesFila() {
    document.querySelectorAll(".grupo-opciones .opcion").forEach(boton => {
        if (boton.dataset.activado === "1") return
        boton.dataset.activado = "1"
        boton.addEventListener("click", () => {
            const grupo = boton.parentElement
            grupo.dataset.valor = boton.dataset.valor
            grupo.querySelectorAll(".opcion").forEach(item => item.classList.remove("activo"))
            boton.classList.add("activo")
        })
    })
    document.querySelectorAll(".guardar").forEach(boton => {
        if (boton.dataset.activado === "1") return
        boton.dataset.activado = "1"
        boton.addEventListener("click", guardarFila)
    })
}
async function cargarSupervision(reiniciar = false) {
    if (cargandoSupervision) return
    cargandoSupervision = true
    const boton = document.getElementById("btnMasSupervision")
    if (boton) boton.textContent = "Cargando..."
    if (reiniciar) {
        desplazamientoSupervision = 0
        document.getElementById("tablaSupervision").innerHTML = ""
    }
    const respuesta = await fetch(`/api/supervision/registros?limite=${limiteSupervision}&desplazamiento=${desplazamientoSupervision}`)
    const datos = await respuesta.json()
    document.getElementById("pendientes").textContent = datos.pendientes
    document.getElementById("supervisados").textContent = datos.supervisados
    document.getElementById("mostradosSupervision").textContent = `Mostrando ${datos.mostrados} registros de ${datos.total} registros válidos.`
    document.getElementById("tablaSupervision").insertAdjacentHTML("beforeend", datos.registros.map(filaSupervision).join(""))
    desplazamientoSupervision = datos.mostrados
    activarBotonesFila()
    if (boton) {
        boton.style.display = datos.hay_mas ? "inline-flex" : "none"
        boton.textContent = "Ver registros anteriores"
    }
    cargandoSupervision = false
}
async function guardarFila(evento) {
    const fila = evento.target.closest("tr")
    const registro_id = fila.dataset.id
    const metodo_manual = fila.querySelector('[data-grupo="manual"]').dataset.valor
    const gold_standard = fila.querySelector('[data-grupo="gold"]').dataset.valor
    const respuesta = await fetch("/api/supervision/actualizar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ registro_id, metodo_manual, gold_standard }) })
    const datos = await respuesta.json()
    if (!respuesta.ok) { alert(datos.error || "No se pudo guardar."); return }
    evento.target.textContent = "Guardado"
    fila.querySelector(".estado-fila").textContent = "supervisado"
}
document.getElementById("btnMasSupervision").addEventListener("click", () => cargarSupervision(false))
cargarSupervision(true)
