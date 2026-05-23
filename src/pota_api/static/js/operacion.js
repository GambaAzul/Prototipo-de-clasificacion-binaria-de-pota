let transmision = null
let temporizador = null
let capturando = false
const intervalo = 3000
const video = document.getElementById("video")
const canvas = document.getElementById("canvas")
const estadoCaptura = document.getElementById("estadoCaptura")
const formJornada = document.getElementById("formJornada")
const btnCamara = document.getElementById("btnCamara")
const btnDetener = document.getElementById("btnDetener")
const btnFinalizar = document.getElementById("btnFinalizar")
const formImagenUnidad = document.getElementById("formImagenUnidad")
const formImagenLote = document.getElementById("formImagenLote")
const estadoImagenUnidad = document.getElementById("estadoImagenUnidad")
const estadoImagenLote = document.getElementById("estadoImagenLote")

function fechaActual() {
    return new Date().toISOString().slice(0, 10)
}

document.querySelector("input[name='fecha']").value = fechaActual()

async function actualizarEstado() {
    const respuesta = await fetch("/api/jornada/activa")
    const datos = await respuesta.json()
    const caja = document.getElementById("estadoJornada")
    if (!datos.jornada) {
        caja.querySelector("strong").textContent = "Sin jornada activa"
        caja.querySelector("p").textContent = "Complete los datos iniciales para iniciar."
        return
    }
    caja.querySelector("strong").textContent = datos.jornada.nombre_embarcacion
    caja.querySelector("p").textContent = `${datos.jornada.toneladas_efectivas} toneladas efectivas | modo normal`
    await actualizarConteos()
}

async function actualizarConteos() {
    const respuesta = await fetch("/api/dashboard")
    const datos = await respuesta.json()
    document.getElementById("buenas").textContent = datos.conteos.buenos
    document.getElementById("malas").textContent = datos.conteos.malos
    document.getElementById("incidencias").textContent = datos.conteos.incidencias
}

formJornada.addEventListener("submit", async evento => {
    evento.preventDefault()
    const formulario = new FormData(formJornada)
    const datos = Object.fromEntries(formulario.entries())
    datos.modo = "normal"
    const respuesta = await fetch("/api/jornada", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos)
    })
    const salida = await respuesta.json()
    if (!respuesta.ok) {
        alert(salida.error || "No se pudo crear la jornada.")
        return
    }
    await actualizarEstado()
    estadoCaptura.textContent = "Jornada creada. Active la cámara o cargue imágenes."
})

async function activarCamara() {
    await actualizarEstado()
    transmision = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false })
    video.srcObject = transmision
    capturando = true
    estadoCaptura.textContent = "Cámara activa. Clasificación cada 3 segundos."
    temporizador = setInterval(capturar, intervalo)
}

async function capturar() {
    if (!capturando) return
    const contexto = canvas.getContext("2d")
    canvas.width = video.videoWidth || 640
    canvas.height = video.videoHeight || 480
    contexto.drawImage(video, 0, 0, canvas.width, canvas.height)
    const imagen = canvas.toDataURL("image/jpeg", 0.85)
    estadoCaptura.textContent = "Procesando captura..."
    const respuesta = await fetch("/api/captura", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ imagen })
    })
    const salida = await respuesta.json()
    if (!respuesta.ok) {
        estadoCaptura.textContent = salida.error || "Error de captura."
        return
    }
    const clase = salida.prediccion.clase === "buen_estado" ? "Pota buen estado" : "Pota mal estado"
    estadoCaptura.textContent = `${clase} | confianza ${Math.round(salida.prediccion.confianza * 100)}%`
    actualizarConteos()
}

function detenerCamara() {
    capturando = false
    if (temporizador) clearInterval(temporizador)
    if (transmision) transmision.getTracks().forEach(pista => pista.stop())
    estadoCaptura.textContent = "Cámara detenida."
}

async function enviarImagenUnidad(evento) {
    evento.preventDefault()
    const formulario = new FormData(formImagenUnidad)
    estadoImagenUnidad.textContent = "Procesando imagen individual..."
    const respuesta = await fetch("/api/imagen/unidad", { method: "POST", body: formulario })
    const salida = await respuesta.json()
    if (!respuesta.ok) {
        estadoImagenUnidad.textContent = salida.error || "No se pudo procesar la imagen."
        return
    }
    estadoImagenUnidad.textContent = `Resultado: ${salida.prediccion.clase} | confianza ${Math.round(salida.prediccion.confianza * 100)}%`
    formImagenUnidad.reset()
    await actualizarConteos()
}

async function enviarImagenLote(evento) {
    evento.preventDefault()
    const formulario = new FormData(formImagenLote)
    estadoImagenLote.textContent = "Procesando lote de imágenes..."
    const respuesta = await fetch("/api/imagen/lote", { method: "POST", body: formulario })
    const salida = await respuesta.json()
    if (!respuesta.ok) {
        estadoImagenLote.textContent = salida.error || "No se pudo procesar el lote."
        return
    }
    estadoImagenLote.textContent = `Lote procesado: ${salida.clasificados} imágenes clasificadas automáticamente.`
    formImagenLote.reset()
    await actualizarConteos()
}

btnCamara.addEventListener("click", activarCamara)
btnDetener.addEventListener("click", detenerCamara)
btnFinalizar.addEventListener("click", async () => {
    detenerCamara()
    await fetch("/api/jornada/finalizar", { method: "POST" })
    await actualizarEstado()
    estadoCaptura.textContent = "Jornada finalizada. Revise el dashboard."
})
formImagenUnidad.addEventListener("submit", enviarImagenUnidad)
formImagenLote.addEventListener("submit", enviarImagenLote)
actualizarEstado()
setInterval(actualizarConteos, 3500)
