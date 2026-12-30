(() => {
  const appEl = document.getElementById("app")
  const controlsEl = document.getElementById("controls")
  const clockEl = document.getElementById("clock")
  const CONTROLS_IDLE_MS = 8000
  let controlsTimer = null
  const faceEl = document.getElementById("face")
  const stateLabelEl = document.getElementById("state-label")
  const nextEl = document.getElementById("next-reminder")
  const alertPanel = document.getElementById("alert-panel")
  const alertTitle = document.getElementById("alert-title")
  const btnConfirm = document.getElementById("btn-confirm")
  const btnSnooze = document.getElementById("btn-snooze")
  const form = document.getElementById("form-create")
  const formMsg = document.getElementById("form-msg")
  const btnTalk = document.getElementById("btn-talk")
  const btnTalkLabel = document.getElementById("btn-talk-label")
  const btnPreview = document.getElementById("btn-preview")
  const heardEl = document.getElementById("heard")
  const spokenHintEl = document.getElementById("spoken-hint")
  const libraryWidget = document.getElementById("library-widget")
  const libraryList = document.getElementById("library-list")
  const widgetTitle = document.getElementById("widget-title")
  const libraryButtons = Array.from(document.querySelectorAll(".btn-lib"))
  const debugHud = document.getElementById("debug-hud")
  const btnDebugToggle = document.getElementById("btn-debug-toggle")
  const btnDebugClose = document.getElementById("btn-debug-close")
  const previewPhrases = [
    "Atenção, é a hora de beber água.",
    "Olá, eu sou o RIC.",
    "Não te esqueças do teu lembrete.",
    "Boa noite, descansa bem.",
  ]
  let previewIndex = 0
  let activeLibrary = null

  const LIBRARY_COPY = {
    musica: {
      title: "Biblioteca de músicas",
      items: ["Fado clássico (local)", "Canções antigas (MP3)", "Pasta: ric/musica/"],
    },
    historias: {
      title: "Coleção de histórias",
      items: ["Histórias locais em breve", "Pasta: ric/historias/"],
    },
    livros: {
      title: "Audiolivros locais",
      items: ["Audiolivros em breve", "Pasta: ric/livros/"],
    },
  }

  let activeAlertId = null
  let ws = null
  let lastPlayedKey = null
  let pendingAudioMsg = null
  let recording = false
  let mediaStream = null
  let audioContext = null
  let processor = null
  let pcmChunks = []
  let sampleRate = 16000
  let speechHeard = false
  let silenceSamples = 0
  let speechSamples = 0
  const AUTO_SILENCE_SEC = 0.9
  const MIN_SPEECH_SEC = 0.35
  const AUTO_MIN_SPEECH_SEC = 0.35
  const MAX_RECORD_SEC = 15
  const SILENCE_RMS = 0.012
  const TRIM_PAD_SEC = 0.16
  // Conversa contínua: depois da resposta falada, ouvir sem wake word.
  let followUp = null // { playId, seconds } da resposta que está a tocar
  let followUpNoSpeechSec = 0 // >0 = gravação de escuta contínua (cancela se ninguém falar)
  const FOLLOW_UP_DELAY_MS = 250 // depois do fim do áudio (evita apanhar o eco)
  // Resposta falada a um alerta («já fiz» / «adia»), sem LLM.
  let alertListen = null // { playId, reminderId } do alerta que está a tocar
  let alertReplyId = null // >0 = a gravação actual é resposta a este alerta
  const ALERT_REPLY_SEC = 8
  const ttsPlayer = document.getElementById("tts-player")
  ttsPlayer.volume = 0.85

  const stopAlertAudio = () => {
    pendingAudioMsg = null
    try {
      ttsPlayer.pause()
      ttsPlayer.removeAttribute("src")
      ttsPlayer.load()
    } catch {
      /* ignore */
    }
  }

  const startTts = (msg) => {
    if (!msg.audio_url) return
    const key = msg.play_id || `${msg.reminder && msg.reminder.id}-${msg.reminder && msg.reminder.avisos_feitos}`
    lastPlayedKey = key
    ttsPlayer.src = `${msg.audio_url}?t=${Date.now()}`
    ttsPlayer.currentTime = 0
    ttsPlayer.play().catch(() => {})
  }

  const playAlertAudio = (msg) => {
    try {
      const key = msg.play_id || `${msg.reminder && msg.reminder.id}-${msg.reminder && msg.reminder.avisos_feitos}`
      if (key === lastPlayedKey) return
      const busy = !ttsPlayer.paused && !ttsPlayer.ended && ttsPlayer.currentTime > 0
      if (busy) {
        // Guardar o mais recente — nunca dois ao mesmo tempo (eco)
        pendingAudioMsg = msg
        return
      }
      startTts(msg)
    } catch {
      /* ignore */
    }
  }

  // Bip curto e suave: «estou à escuta» (sem ficheiro de áudio).
  const playBeep = () =>
    new Promise((resolve) => {
      try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)()
        const osc = ctx.createOscillator()
        const gain = ctx.createGain()
        osc.type = "sine"
        osc.frequency.value = 880
        gain.gain.setValueAtTime(0.0001, ctx.currentTime)
        gain.gain.exponentialRampToValueAtTime(0.15, ctx.currentTime + 0.02)
        gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.14)
        osc.connect(gain)
        gain.connect(ctx.destination)
        osc.start()
        osc.stop(ctx.currentTime + 0.15)
        // Esperar o bip acabar antes de abrir o micro (não gravar o bip).
        setTimeout(() => {
          ctx.close().catch(() => {})
          resolve()
        }, 220)
      } catch {
        resolve()
      }
    })

  const maybeStartFollowUp = () => {
    const al = alertListen
    alertListen = null
    if (al && al.playId === lastPlayedKey && activeAlertId === al.reminderId) {
      setTimeout(async () => {
        if (recording || activeAlertId !== al.reminderId) return
        await playBeep()
        if (recording || activeAlertId !== al.reminderId) return
        startRecording({ alertReplyId: al.reminderId, noSpeechSec: ALERT_REPLY_SEC })
      }, FOLLOW_UP_DELAY_MS)
      return
    }
    const fu = followUp
    followUp = null
    if (!fu || fu.playId !== lastPlayedKey || !(fu.seconds > 0)) return
    setTimeout(async () => {
      if (recording || activeAlertId) return
      await playBeep()
      if (recording || activeAlertId) return
      startRecording({ followUp: true, noSpeechSec: fu.seconds })
    }, FOLLOW_UP_DELAY_MS)
  }

  ttsPlayer.addEventListener("ended", () => {
    if (!pendingAudioMsg) {
      maybeStartFollowUp()
      return
    }
    const next = pendingAudioMsg
    pendingAudioMsg = null
    startTts(next)
  })

  const stateLabels = {
    idle: "À espera",
    listening: "A ouvir",
    thinking: "A pensar",
    speaking: "A falar",
    alert: "Aviso",
    music: "Música",
    story: "História",
  }

  const stateToExpression = {
    idle: "calm",
    listening: "curious",
    thinking: "think",
    speaking: "talk",
    alert: "alert",
    music: "happy",
    story: "sleepy",
  }

  const expressionLabels = {
    calm: "Calmo",
    hello: "Olá",
    curious: "A ouvir",
    think: "A pensar",
    talk: "A falar",
    focus: "Focado",
    happy: "Contente",
    laugh: "A rir",
    wink: "A piscar o olho",
    tender: "Ternura",
    music: "A ouvir música",
    surprised: "Surpreso",
    confused: "Confuso",
    sad: "Triste",
    sleepy: "Com sono",
    alert: "Alerta",
  }

  // Cara (viewBox 0 0 200 120) — tabelas E e M de docs/design/identidade-visual/canvas/Face.dc.html.
  // o = oval com íris, pupila e brilho; up = arco de alegria; down = fechado relaxado; half = meio fechado; sad = pálpebra descaída.
  const o = (cx, cy, rx, ry, dx = 0, dy = 0, s = 1) => ({ t: "o", cx, cy, rx, ry, dx, dy, s })
  const sh = (t, cx, cy, rx, ry, side) => ({ t, cx, cy, rx, ry, side })
  const MOUTHS = {
    smile: ["M84 94 Q100 104 116 94", false],
    big: ["M82 90 Q100 91 118 90 Q114 110 100 110 Q86 110 82 90 Z", true],
    laugh: ["M79 88 Q100 89 121 88 Q117 115 100 115 Q83 115 79 88 Z", true],
    talk: ["M86 90 Q100 91 114 90 Q111 108 100 108 Q89 108 86 90 Z", true],
    o: ["M94 99 a6 7 0 1 0 12 0 a6 7 0 1 0 -12 0", false],
    bigo: ["M92 100 a8 9 0 1 0 16 0 a8 9 0 1 0 -16 0", false],
    smallo: ["M96 99 a4 4.5 0 1 0 8 0 a4 4.5 0 1 0 -8 0", false],
    flat: ["M90 97 L110 97", false],
    side: ["M90 98 L114 94", false],
    frown: ["M86 102 Q100 92 114 102", false],
    wavy: ["M84 98 Q90 93 96 98 Q102 103 108 98 Q113 94 116 97", false],
  }
  const FACES = {
    calm: { l: o(62, 54, 19, 26, 0, 1), r: o(138, 54, 19, 26, 0, 1), m: "smile" },
    hello: { l: o(62, 52, 20, 28, 0, 0, 1.05), r: o(138, 52, 20, 28, 0, 0, 1.05), m: "big" },
    curious: { l: o(62, 52, 21, 29, 0, 0, 1.15), r: o(138, 50, 21, 30, 0, 0, 1.15), m: "o" },
    think: { l: o(64, 50, 18, 22, 5, -6, 0.9), r: o(140, 50, 18, 22, 5, -6, 0.9), m: "side" },
    talk: { l: o(62, 56, 19, 22, 0, 1), r: o(138, 56, 19, 22, 0, 1), m: "talk" },
    focus: { l: o(62, 56, 19, 14, 0, 0, 0.9), r: o(138, 56, 19, 14, 0, 0, 0.9), m: "flat" },
    happy: { l: sh("up", 62, 56, 19, 22), r: sh("up", 138, 56, 19, 22), m: "big" },
    laugh: { l: sh("up", 62, 52, 20, 24), r: sh("up", 138, 52, 20, 24), m: "laugh" },
    wink: { l: o(62, 54, 19, 26, 0, 1), r: sh("up", 138, 56, 19, 22), m: "smile" },
    tender: { l: sh("up", 62, 56, 17, 18), r: sh("up", 138, 56, 17, 18), m: "smile" },
    music: { l: sh("down", 62, 54, 19, 22), r: sh("down", 138, 54, 19, 22), m: "smallo" },
    surprised: { l: o(62, 50, 23, 30, 0, 0, 0.55), r: o(138, 50, 23, 30, 0, 0, 0.55), m: "bigo" },
    confused: { l: o(62, 54, 19, 26, 0, 1), r: o(138, 50, 15, 20, -3, -2, 0.9), m: "wavy" },
    sad: { l: sh("sad", 62, 56, 19, 24, "l"), r: sh("sad", 138, 56, 19, 24, "r"), m: "frown" },
    sleepy: { l: sh("half", 62, 54, 19, 24), r: sh("half", 138, 54, 19, 24), m: "smallo" },
    alert: { l: o(62, 52, 22, 31, 0, 0, 0.7), r: o(138, 52, 22, 31, 0, 0, 0.7), m: "o" },
  }

  const linePath = ({ t, cx, cy, rx, ry, side }) => {
    if (t === "up") return `M${cx - rx} ${cy + ry * 0.25} Q${cx} ${cy - ry * 0.95} ${cx + rx} ${cy + ry * 0.25}`
    if (t === "down") return `M${cx - rx} ${cy} Q${cx} ${cy + ry * 0.6} ${cx + rx} ${cy}`
    if (t === "half") {
      return `M${cx - rx} ${cy + 2} Q${cx - rx} ${cy + ry * 0.95} ${cx} ${cy + ry * 0.95} Q${cx + rx} ${cy + ry * 0.95} ${cx + rx} ${cy + 2} Z`
    }
    const out = side === "l" ? cx - rx : cx + rx
    const inn = side === "l" ? cx + rx : cx - rx
    return `M${out} ${cy - ry * 0.05} L${inn} ${cy - ry * 0.6} Q${inn} ${cy + ry * 0.95} ${cx} ${cy + ry * 0.95} Q${out} ${cy + ry * 0.95} ${out} ${cy - ry * 0.05} Z`
  }

  // Geometria por CSS (cx/cy/rx/ry/d) para o browser fazer a transição entre expressões.
  const setEllipse = (el, cx, cy, rx, ry) => {
    el.style.cx = `${cx}px`
    el.style.cy = `${cy}px`
    el.style.rx = `${rx}px`
    el.style.ry = `${ry}px`
  }
  const setPath = (el, d) => {
    el.style.d = `path("${d}")`
  }

  const drawEye = (eyeEl, a) => {
    const [glow, outer, iris, pupil, shine] = eyeEl.querySelectorAll(".eye-oval ellipse")
    const isOval = a.t === "o"
    eyeEl.classList.toggle("is-oval", isOval)
    if (!isOval) {
      // A oval encolhe para a linha enquanto o arco aparece.
      for (const el of [glow, outer, iris, pupil, shine]) setEllipse(el, a.cx, a.cy, a.rx * 0.6, 2)
      const line = eyeEl.querySelector(".eye-line")
      line.classList.toggle("is-stroke", a.t === "up" || a.t === "down")
      for (const p of line.querySelectorAll("path")) setPath(p, linePath(a))
      return
    }
    setEllipse(glow, a.cx, a.cy, a.rx, a.ry)
    setEllipse(outer, a.cx, a.cy, a.rx, a.ry)
    setEllipse(iris, a.cx, a.cy, a.rx * 0.74, a.ry * 0.78)
    setEllipse(pupil, a.cx + a.dx, a.cy + a.dy, a.rx * 0.2 * a.s, a.ry * 0.56 * a.s)
    const hr = a.rx * 0.18
    setEllipse(shine, a.cx - a.rx * 0.4, a.cy - a.ry * 0.45, hr, hr)
  }

  const eyeEls = [faceEl.querySelector(".eye-l"), faceEl.querySelector(".eye-r")]
  const mouthEls = Array.from(faceEl.querySelectorAll(".mouth"))
  let mouthOn = 0
  const drawMouth = ([d, filled]) => {
    // Mesmos comandos SVG → a forma transforma-se; comandos diferentes → troca com fade.
    const cmds = d.replace(/[^A-Za-z]/g, "")
    if (mouthEls[mouthOn].dataset.cmds !== cmds) {
      mouthEls[mouthOn].classList.remove("on")
      mouthOn = 1 - mouthOn
    }
    const m = mouthEls[mouthOn]
    m.dataset.cmds = cmds
    m.classList.toggle("filled", filled)
    m.classList.add("on")
    for (const p of m.querySelectorAll("path")) setPath(p, d)
  }

  const drawFace = (expression) => {
    const f = FACES[expression]
    drawEye(eyeEls[0], f.l)
    drawEye(eyeEls[1], f.r)
    drawMouth(MOUTHS[f.m])
  }

  const exprButtons = Array.from(document.querySelectorAll(".btn-expr"))

  let currentState = "idle"
  let labPreview = null
  let lifeBlinkTimer = null
  let lifeGazeTimer = null
  let lifeIdleTimer = null
  let reduceMotion = false
  try {
    reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches
  } catch {
    reduceMotion = false
  }

  // Expressões base enquanto não há interação (idle)
  const IDLE_MOODS = [
    { expr: "calm", weight: 42, holdMin: 7000, holdMax: 14000 },
    { expr: "curious", weight: 18, holdMin: 2800, holdMax: 4800 },
    { expr: "happy", weight: 12, holdMin: 2200, holdMax: 3800 },
    { expr: "think", weight: 12, holdMin: 2800, holdMax: 4500 },
    { expr: "sleepy", weight: 10, holdMin: 3500, holdMax: 6000 },
    { expr: "confused", weight: 6, holdMin: 2200, holdMax: 3400 },
  ]

  const currentExpression = () => faceEl.dataset.expression || "calm"

  const canRunIdleMoods = () =>
    currentState === "idle" &&
    !labPreview &&
    !activeAlertId &&
    !recording &&
    !reduceMotion

  const pickIdleMood = () => {
    const total = IDLE_MOODS.reduce((sum, m) => sum + m.weight, 0)
    let roll = Math.random() * total
    for (const mood of IDLE_MOODS) {
      roll -= mood.weight
      if (roll <= 0) return mood
    }
    return IDLE_MOODS[0]
  }

  const setGaze = (x, y) => {
    faceEl.style.setProperty("--gaze-x", `${x}px`)
    faceEl.style.setProperty("--gaze-y", `${y}px`)
  }

  const clearLifeTimers = () => {
    if (lifeBlinkTimer) {
      clearTimeout(lifeBlinkTimer)
      lifeBlinkTimer = null
    }
    if (lifeGazeTimer) {
      clearTimeout(lifeGazeTimer)
      lifeGazeTimer = null
    }
    if (lifeIdleTimer) {
      clearTimeout(lifeIdleTimer)
      lifeIdleTimer = null
    }
  }

  const doBlink = (then) => {
    if (faceEl.classList.contains("is-blinking")) {
      if (then) then()
      return
    }
    // Fecha os olhos na vertical (CSS) e reabre
    faceEl.classList.add("is-blinking")
    setTimeout(() => {
      faceEl.classList.remove("is-blinking")
      if (then) then()
    }, 200)
  }

  const scheduleLifeBlink = () => {
    if (reduceMotion) return
    // De vez em quando: ~3–8 s entre piscadelas
    const wait = 3000 + Math.random() * 5000
    lifeBlinkTimer = setTimeout(() => {
      lifeBlinkTimer = null
      if (reduceMotion) return
      const expr = currentExpression()
      // Só pisca com os dois olhos ovais (arcos e olhos fechados não piscam).
      const f = FACES[expr]
      if (expr === "alert" || expr === "focus" || f.l.t !== "o" || f.r.t !== "o") {
        scheduleLifeBlink()
        return
      }
      if (recording || activeAlertId) {
        scheduleLifeBlink()
        return
      }
      const double = Math.random() < 0.15
      doBlink(() => {
        if (double) {
          setTimeout(() => doBlink(() => scheduleLifeBlink()), 180)
        } else {
          scheduleLifeBlink()
        }
      })
    }, wait)
  }

  const scheduleLifeGaze = () => {
    if (reduceMotion) return
    const wait = 2500 + Math.random() * 4000
    lifeGazeTimer = setTimeout(() => {
      lifeGazeTimer = null
      const expr = currentExpression()
      if (expr === "alert" || expr === "talk") {
        setGaze(0, 0)
        scheduleLifeGaze()
        return
      }
      if (expr === "think") {
        setGaze(4 + Math.random() * 3, 1 + Math.random() * 2)
      } else if (expr === "curious") {
        setGaze((Math.random() < 0.5 ? -1 : 1) * (2 + Math.random() * 3), -1)
      } else {
        const dirs = [
          [0, 0],
          [0, 0],
          [0, 0],
          [-3, 0],
          [3, 0],
          [-2, 1],
          [2, -1],
        ]
        const pick = dirs[Math.floor(Math.random() * dirs.length)]
        setGaze(pick[0], pick[1])
      }
      scheduleLifeGaze()
    }, wait)
  }

  // Pequeno crescer suave a cada troca de expressão (reinicia a animação CSS).
  const popFace = () => {
    faceEl.classList.remove("is-popping")
    void faceEl.offsetWidth
    faceEl.classList.add("is-popping")
  }

  const setExpressionPose = (expression, { markLab = true, restartLife = false } = {}) => {
    const safe = FACES[expression] ? expression : "calm"
    if (faceEl.dataset.expression !== safe) popFace()
    faceEl.dataset.expression = safe
    drawFace(safe)
    if (markLab) markExprButtons(safe)
    if (safe === "alert" || safe === "talk") setGaze(0, 0)
    if (restartLife) restartFaceLife()
  }

  const scheduleIdleMood = () => {
    if (lifeIdleTimer) {
      clearTimeout(lifeIdleTimer)
      lifeIdleTimer = null
    }
    if (!canRunIdleMoods()) return
    // Pausa entre mudanças — não ficar a trocar sem parar
    const gap = 4000 + Math.random() * 7000
    lifeIdleTimer = setTimeout(() => {
      lifeIdleTimer = null
      if (!canRunIdleMoods()) return
      const mood = pickIdleMood()
      setExpressionPose(mood.expr, { markLab: false, restartLife: false })
      const hold =
        mood.holdMin + Math.random() * Math.max(0, mood.holdMax - mood.holdMin)
      lifeIdleTimer = setTimeout(() => {
        lifeIdleTimer = null
        if (!canRunIdleMoods()) return
        // Voltar quase sempre ao calmo antes da próxima
        if (mood.expr !== "calm") {
          setExpressionPose("calm", { markLab: false, restartLife: false })
          lifeIdleTimer = setTimeout(() => {
            lifeIdleTimer = null
            scheduleIdleMood()
          }, 2500 + Math.random() * 3500)
        } else {
          scheduleIdleMood()
        }
      }, hold)
    }, gap)
  }

  const restartFaceLife = () => {
    clearLifeTimers()
    faceEl.classList.remove("is-blinking")
    if (reduceMotion) {
      setGaze(0, 0)
      return
    }
    scheduleLifeBlink()
    scheduleLifeGaze()
    scheduleIdleMood()
  }

  const markExprButtons = (expression) => {
    for (const btn of exprButtons) {
      btn.classList.toggle("is-active", btn.dataset.expression === expression)
    }
  }

  const applyExpression = (expression) => {
    setExpressionPose(expression, { markLab: true, restartLife: true })
  }

  // Reacção curta a um evento («Já fiz» → happy, «não percebi» → confused):
  // aparece no próximo idle (o servidor manda idle várias vezes) e dura REACTION_MS.
  const REACTION_MS = 2000
  let reaction = null

  const react = (expression) => {
    reaction = { expression, since: Date.now(), shownAt: 0 }
    if (currentState === "idle" && !activeAlertId) setFace("idle")
  }

  const showReaction = () => {
    const r = reaction
    const now = Date.now()
    if (!r.shownAt && now - r.since > 15000) reaction = null // nunca chegou ao idle
    if (r.shownAt && now - r.shownAt > REACTION_MS) reaction = null
    if (reaction !== r) return
    if (!r.shownAt) {
      r.shownAt = now
      setTimeout(() => {
        if (reaction !== r) return
        reaction = null
        if (currentState === "idle" && !labPreview) setExpressionPose("calm", { markLab: false })
      }, REACTION_MS)
    }
    setExpressionPose(r.expression, { markLab: false })
  }

  const setFace = (state) => {
    const safe = stateLabels[state] ? state : "idle"
    currentState = safe
    labPreview = null
    faceEl.className = `face state-${safe}`
    applyExpression(stateToExpression[safe] || "calm")
    if (safe === "idle" && reaction) showReaction()
    faceEl.setAttribute("aria-label", `Estado: ${safe}`)
    stateLabelEl.textContent = stateLabels[safe] || safe
  }

  const previewExpression = (expression) => {
    const safe = FACES[expression] ? expression : "calm"
    // Em idle, «Calmo» liberta o laboratório e volta às expressões base
    labPreview = safe === "calm" && currentState === "idle" ? null : safe
    applyExpression(safe)
    stateLabelEl.textContent =
      labPreview === null ? stateLabels.idle : expressionLabels[safe]
    faceEl.setAttribute(
      "aria-label",
      labPreview === null ? "Estado: idle" : `Expressão: ${safe}`
    )
  }

  const tickClock = () => {
    const now = new Date()
    clockEl.textContent = now.toLocaleTimeString("pt-PT", {
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  const showNext = (reminder) => {
    if (!reminder) {
      nextEl.textContent = "Próximo"
      return
    }
    const title = String(reminder.titulo || "").trim()
    const time = String(reminder.hora || "").trim()
    if (title && time) {
      nextEl.textContent = `Próximo: ${title} · ${time}`
      return
    }
    nextEl.textContent = time ? `Próximo: ${time}` : title ? `Próximo: ${title}` : "Próximo"
  }

  const closeLibraryWidget = () => {
    activeLibrary = null
    if (libraryWidget) libraryWidget.hidden = true
    for (const btn of libraryButtons) {
      btn.classList.remove("is-active")
      btn.setAttribute("aria-expanded", "false")
    }
  }

  const openLibraryWidget = (kind) => {
    const copy = LIBRARY_COPY[kind]
    if (!copy || !libraryWidget || !libraryList || !widgetTitle) return
    if (activeLibrary === kind && !libraryWidget.hidden) {
      closeLibraryWidget()
      return
    }
    activeLibrary = kind
    widgetTitle.textContent = copy.title
    libraryList.replaceChildren(
      ...copy.items.map((item) => {
        const li = document.createElement("li")
        li.textContent = item
        return li
      })
    )
    libraryWidget.hidden = false
    for (const btn of libraryButtons) {
      const active = btn.dataset.library === kind
      btn.classList.toggle("is-active", active)
      btn.setAttribute("aria-expanded", active ? "true" : "false")
    }
  }

  const setDebugOpen = (open) => {
    if (!debugHud || !btnDebugToggle) return
    debugHud.hidden = !open
    btnDebugToggle.setAttribute("aria-expanded", open ? "true" : "false")
  }

  const closeControls = () => {
    window.clearTimeout(controlsTimer)
    controlsTimer = null
    controlsEl.hidden = true
    appEl.classList.remove("is-open")
    closeLibraryWidget()
    const panel = document.getElementById("create-panel")
    if (panel) panel.hidden = true
  }

  const armControlsIdle = () => {
    window.clearTimeout(controlsTimer)
    controlsTimer = null
    const createPanel = document.getElementById("create-panel")
    if (createPanel && !createPanel.hidden) return
    controlsTimer = window.setTimeout(closeControls, CONTROLS_IDLE_MS)
  }

  const openControls = () => {
    if (activeAlertId) return
    controlsEl.hidden = false
    appEl.classList.add("is-open")
    armControlsIdle()
  }

  const setAlertBackdropInert = (on) => {
    for (const el of appEl.querySelectorAll(
      ".top, .face-wrap, #controls, .debug-toggle, .debug-hud",
    )) {
      if (on) el.setAttribute("inert", "")
      else el.removeAttribute("inert")
    }
  }

  const showAlert = (reminder) => {
    // O alerta manda: parar escuta contínua / gravação em curso.
    followUp = null
    cancelRecording()
    activeAlertId = reminder.id
    alertTitle.textContent = reminder.titulo
    const alertTime = document.getElementById("alert-time")
    if (alertTime) alertTime.textContent = reminder.hora ? `Marcado para as ${reminder.hora}` : ""
    const alertMsg = document.getElementById("alert-msg")
    if (alertMsg) alertMsg.textContent = ""
    alertPanel.classList.remove("hidden")
    appEl.classList.add("is-alert")
    setAlertBackdropInert(true)
    closeControls()
    setFace("alert")
    window.requestAnimationFrame(() => {
      btnConfirm.focus()
    })
  }

  const hideAlert = () => {
    alertListen = null
    if (alertReplyId) cancelRecording()
    activeAlertId = null
    stopAlertAudio()
    alertPanel.classList.add("hidden")
    appEl.classList.remove("is-alert")
    setAlertBackdropInert(false)
    closeControls()
    setFace("idle")
  }

  const api = async (path, options) => {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    })
    const payload = await res.json()
    if (!payload.ok) {
      throw new Error(payload.error || "Erro")
    }
    return payload.data
  }

  const refreshNext = async () => {
    const data = await api("/api/v1/reminders/next")
    showNext(data)
  }

  const connectWs = () => {
    const proto = location.protocol === "https:" ? "wss" : "ws"
    ws = new WebSocket(`${proto}://${location.host}/ws`)
    ws.addEventListener("message", (ev) => {
      let msg
      try {
        msg = JSON.parse(ev.data)
      } catch {
        return
      }
      if (msg.type === "wake_detected") {
        const createOpen = (() => {
          const panel = document.getElementById("create-panel")
          return Boolean(panel && !panel.hidden)
        })()
        if (!recording && !activeAlertId && !createOpen) {
          startRecording({ fromWake: true })
        }
      }
      if (msg.type === "state" && msg.state) {
        if (msg.state !== "alert" || !activeAlertId) {
          setFace(msg.state)
        }
        if (msg.state === "thinking") {
          const heard = String(heardEl.textContent || "")
          if (!heard.startsWith("Ouvi:") && !heard.startsWith("Ric:")) {
            heardEl.textContent = "A reconhecer"
          }
        }
      }
      if (msg.type === "next_reminder") {
        showNext(msg.reminder)
      }
      if (msg.type === "alert" && msg.reminder) {
        showAlert(msg.reminder)
        if (msg.audio_url && msg.play_id) {
          alertListen = { playId: msg.play_id, reminderId: msg.reminder.id }
        }
        playAlertAudio(msg)
      }
      if (msg.type === "reminder_confirmed" || msg.type === "reminder_snoozed") {
        hideAlert()
        if (msg.type === "reminder_confirmed") react("happy")
        refreshNext()
      }
      if (msg.type === "reminder_expired" && msg.reminder) {
        hideAlert()
        heardEl.textContent = `Ficou por responder: ${msg.reminder.titulo}, das ${msg.reminder.hora}.`
        refreshNext()
      }
      if (msg.type === "reminders_changed") {
        refreshNext()
      }
      if (msg.type === "transcript" && typeof msg.text === "string") {
        heardEl.textContent = msg.text ? msg.text : "Não percebi"
        if (!msg.text && !activeAlertId) react("confused")
      }
      if (msg.type === "assistant_reply" && typeof msg.text === "string") {
        heardEl.textContent = msg.text || heardEl.textContent
        if (msg.audio_url) {
          const playId = msg.play_id || `reply-${Date.now()}`
          followUp = { playId, seconds: Number(msg.follow_up_s) || 0 }
          playAlertAudio({ audio_url: msg.audio_url, play_id: playId })
        }
      }
      if (msg.type === "stt_error" && msg.error) {
        heardEl.textContent = msg.error
      }
      if (msg.type === "tts_preview" && msg.audio_url) {
        playAlertAudio(msg)
        if (msg.text) heardEl.textContent = `A dizer: ${msg.text}`
      }
    })
    ws.addEventListener("close", () => {
      setTimeout(connectWs, 2000)
    })
  }

  const mergeChunks = (floatChunks) => {
    let length = 0
    for (const chunk of floatChunks) length += chunk.length
    const samples = new Float32Array(length)
    let offset = 0
    for (const chunk of floatChunks) {
      samples.set(chunk, offset)
      offset += chunk.length
    }
    return samples
  }

  const resampleTo16k = (samples, fromRate) => {
    if (!fromRate || Math.abs(fromRate - 16000) < 1) return samples
    const ratio = fromRate / 16000
    const newLen = Math.max(1, Math.round(samples.length / ratio))
    const out = new Float32Array(newLen)
    for (let i = 0; i < newLen; i += 1) {
      const src = i * ratio
      const i0 = Math.floor(src)
      const i1 = Math.min(i0 + 1, samples.length - 1)
      const t = src - i0
      out[i] = samples[i0] * (1 - t) + samples[i1] * t
    }
    return out
  }

  const normalizePcm = (samples) => {
    let peak = 0
    for (let i = 0; i < samples.length; i += 1) {
      const a = Math.abs(samples[i])
      if (a > peak) peak = a
    }
    if (peak < 0.01) return samples
    const gain = Math.min(0.92 / peak, 8)
    if (gain < 1.05) return samples
    const out = new Float32Array(samples.length)
    for (let i = 0; i < samples.length; i += 1) out[i] = samples[i] * gain
    return out
  }

  const rmsOf = (samples) => {
    if (!samples.length) return 0
    let sum = 0
    for (let i = 0; i < samples.length; i += 1) {
      const v = samples[i]
      sum += v * v
    }
    return Math.sqrt(sum / samples.length)
  }

  const trimSilence = (samples, rate) => {
    if (!samples.length) return samples
    const pad = Math.floor(rate * TRIM_PAD_SEC)
    const frame = Math.max(1, Math.floor(rate * 0.02))
    let first = -1
    let last = -1
    for (let i = 0; i + frame <= samples.length; i += frame) {
      const slice = samples.subarray(i, i + frame)
      if (rmsOf(slice) >= SILENCE_RMS) {
        if (first < 0) first = i
        last = i + frame
      }
    }
    if (first < 0) return samples
    const start = Math.max(0, first - pad)
    const end = Math.min(samples.length, last + pad)
    return samples.subarray(start, end)
  }

  const encodeWav = (samples, rate) => {
    const buffer = new ArrayBuffer(44 + samples.length * 2)
    const view = new DataView(buffer)
    const writeStr = (pos, str) => {
      for (let i = 0; i < str.length; i += 1) view.setUint8(pos + i, str.charCodeAt(i))
    }
    writeStr(0, "RIFF")
    view.setUint32(4, 36 + samples.length * 2, true)
    writeStr(8, "WAVE")
    writeStr(12, "fmt ")
    view.setUint32(16, 16, true)
    view.setUint16(20, 1, true)
    view.setUint16(22, 1, true)
    view.setUint32(24, rate, true)
    view.setUint32(28, rate * 2, true)
    view.setUint16(32, 2, true)
    view.setUint16(34, 16, true)
    writeStr(36, "data")
    view.setUint32(40, samples.length * 2, true)
    let pos = 44
    for (let i = 0; i < samples.length; i += 1) {
      const s = Math.max(-1, Math.min(1, samples[i]))
      view.setInt16(pos, s < 0 ? s * 0x8000 : s * 0x7fff, true)
      pos += 2
    }
    return buffer
  }

  const bytesToBase64 = (buffer) => {
    const bytes = new Uint8Array(buffer)
    let binary = ""
    const chunk = 0x8000
    for (let i = 0; i < bytes.length; i += chunk) {
      binary += String.fromCharCode(...bytes.subarray(i, i + chunk))
    }
    return btoa(binary)
  }

  const stopMicHardware = () => {
    if (processor) {
      try {
        processor.disconnect()
      } catch {
        /* ignore */
      }
      processor.onaudioprocess = null
      processor = null
    }
    if (audioContext) {
      audioContext.close().catch(() => {})
      audioContext = null
    }
    if (mediaStream) {
      mediaStream.getTracks().forEach((t) => t.stop())
      mediaStream = null
    }
  }

  const resetTalkButton = () => {
    btnTalk.classList.remove("recording")
    btnTalkLabel.textContent = "Falar"
    btnTalk.setAttribute("aria-label", "Falar")
  }

  // Fim silencioso da escuta (contínua sem fala, ou alerta a chegar).
  const cancelRecording = () => {
    if (!recording) return
    recording = false
    followUpNoSpeechSec = 0
    alertReplyId = null
    resetTalkButton()
    stopMicHardware()
    pcmChunks = []
    speechHeard = false
    silenceSamples = 0
    speechSamples = 0
    api("/api/v1/voice/cancel", { method: "POST", body: "{}" }).catch(() => {})
    heardEl.textContent = "" // não deixar «A ouvir…» no ecrã já em espera
    setFace(activeAlertId ? "alert" : "idle")
  }

  // Envia a resposta falada ao alerta; o servidor confirma/adia (WS fecha o painel).
  const sendAlertReply = async (reminderId, samples) => {
    try {
      const audio_base64 = bytesToBase64(encodeWav(samples, 16000))
      const data = await api("/api/v1/voice/alert-reply", {
        method: "POST",
        body: JSON.stringify({ reminder_id: reminderId, audio_base64 }),
      })
      if (!data.acao && activeAlertId === reminderId) {
        heardEl.textContent = "Não percebi. Toca em «Já fiz» ou «Adiar»."
        setFace("alert")
      }
    } catch (err) {
      heardEl.textContent = err.message || "Erro ao reconhecer a voz."
      if (activeAlertId) setFace("alert")
    }
  }

  const finishRecording = async () => {
    if (!recording) return
    const wasFollowUp = followUpNoSpeechSec > 0
    const replyTo = alertReplyId
    alertReplyId = null
    recording = false
    followUpNoSpeechSec = 0
    resetTalkButton()
    stopMicHardware()
    const chunks = pcmChunks
    pcmChunks = []
    speechHeard = false
    silenceSamples = 0
    speechSamples = 0
    if (!chunks.length) {
      await api("/api/v1/voice/cancel", { method: "POST", body: "{}" }).catch(() => {})
      if (!wasFollowUp) heardEl.textContent = "Não gravei áudio."
      return
    }
    let samples = mergeChunks(chunks)
    samples = resampleTo16k(samples, sampleRate)
    // Trim antes de normalizar — senão o ganho reergue o ruído de fundo.
    samples = trimSilence(samples, 16000)
    samples = normalizePcm(samples)
    const durationSec = samples.length / 16000
    if (durationSec < MIN_SPEECH_SEC) {
      await api("/api/v1/voice/cancel", { method: "POST", body: "{}" }).catch(() => {})
      // Na escuta contínua, ruído curto não merece «Fala um pouco mais».
      if (!wasFollowUp) heardEl.textContent = "Fala um pouco mais."
      setFace(activeAlertId ? "alert" : "idle")
      return
    }
    if (replyTo) {
      heardEl.textContent = "A reconhecer…"
      await sendAlertReply(replyTo, samples)
      return
    }
    heardEl.textContent = "A reconhecer…"
    try {
      const wav = encodeWav(samples, 16000)
      const audio_base64 = bytesToBase64(wav)
      // Texto e TTS chegam pelo WebSocket (mais cedo). Este POST só confirma o ciclo.
      const data = await api("/api/v1/voice/utterance", {
        method: "POST",
        body: JSON.stringify({ audio_base64, content_type: "audio/wav" }),
      })
      if (data.reply) {
        if (!String(heardEl.textContent || "").startsWith("Ric:")) {
          heardEl.textContent = `Ric: ${data.reply}`
        }
      } else if (!String(heardEl.textContent || "").startsWith("Ouvi:")) {
        heardEl.textContent = data.text
          ? `Ouvi: ${data.text}`
          : "Não percebi. Tenta outra vez."
      }
      // Fallback se o WS falhar a meio do turno (play_id igual ao do WS evita eco).
      if (data.audio_url) {
        const playId = data.play_id || `reply-http-${Date.now()}`
        if (!followUp && playId !== lastPlayedKey) {
          followUp = { playId, seconds: Number(data.follow_up_s) || 0 }
        }
        playAlertAudio({ audio_url: data.audio_url, play_id: playId })
      }
    } catch (err) {
      heardEl.textContent = err.message || "Erro ao reconhecer a voz."
      setFace("idle")
    }
  }

  const maybeAutoFinish = (chunk) => {
    if (!recording) return
    const energy = rmsOf(chunk)
    const n = chunk.length
    let recorded = 0
    for (let i = 0; i < pcmChunks.length; i += 1) recorded += pcmChunks[i].length
    if (recorded / sampleRate >= MAX_RECORD_SEC) {
      finishRecording()
      return
    }
    if (energy >= SILENCE_RMS) {
      speechHeard = true
      speechSamples += n
      silenceSamples = 0
      return
    }
    if (!speechHeard) {
      // Escuta contínua e ninguém falou: volta a esperar pela wake word.
      if (followUpNoSpeechSec > 0 && recorded / sampleRate >= followUpNoSpeechSec) {
        cancelRecording()
      }
      return
    }
    silenceSamples += n
    const speechSec = speechSamples / sampleRate
    const silenceSec = silenceSamples / sampleRate
    if (speechSec >= AUTO_MIN_SPEECH_SEC && silenceSec >= AUTO_SILENCE_SEC) {
      finishRecording()
    }
  }

  const startRecording = async (opts = {}) => {
    const replyTo = opts.alertReplyId || null
    if (recording) return
    // Com alerta activo só se grava a resposta a esse alerta.
    if (activeAlertId && activeAlertId !== replyTo) return
    const fromWake = Boolean(opts.fromWake) || Boolean(replyTo) // sem POST /wake
    const isFollowUp = Boolean(opts.followUp)
    recording = true
    alertReplyId = replyTo
    followUpNoSpeechSec = isFollowUp || replyTo ? Number(opts.noSpeechSec) || 0 : 0
    speechHeard = false
    silenceSamples = 0
    speechSamples = 0
    closeControls()
    heardEl.textContent = replyTo
      ? "A ouvir… diz «já fiz» ou «adia»"
      : isFollowUp
        ? "A ouvir… podes responder"
        : "A ouvir… paro sozinho quando acabares (ou toca em Parar)"
    btnTalk.classList.add("recording")
    btnTalkLabel.textContent = "Parar"
    btnTalk.setAttribute("aria-label", "Parar e enviar")
    try {
      // Microfone primeiro — não esperar pelo wake (corta menos o início da fala).
      mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      })
      if (!recording) {
        stopMicHardware()
        return
      }
      // Wake contínuo já publicou wake_detected; o botão ainda faz POST /wake.
      // Escuta contínua: POST /wake com follow_up (servidor sem wake_detected).
      if (!fromWake) {
        const body = JSON.stringify(isFollowUp ? { follow_up: true } : {})
        api("/api/v1/voice/wake", { method: "POST", body }).catch(() => {})
      }
      // Não forçar 16 kHz no AudioContext (muitos browsers ignoram / distorcem).
      audioContext = new (window.AudioContext || window.webkitAudioContext)()
      sampleRate = audioContext.sampleRate
      const source = audioContext.createMediaStreamSource(mediaStream)
      processor = audioContext.createScriptProcessor(4096, 1, 1)
      pcmChunks = []
      processor.onaudioprocess = (ev) => {
        if (!recording) return
        const input = ev.inputBuffer.getChannelData(0)
        const copy = new Float32Array(input)
        pcmChunks.push(copy)
        maybeAutoFinish(copy)
      }
      const mute = audioContext.createGain()
      mute.gain.value = 0
      source.connect(processor)
      processor.connect(mute)
      mute.connect(audioContext.destination)
      setFace("listening")
    } catch (err) {
      stopMicHardware()
      recording = false
      resetTalkButton()
      await api("/api/v1/voice/cancel", { method: "POST", body: "{}" }).catch(() => {})
      heardEl.textContent =
        err && err.message
          ? err.message
          : "Microfone indisponível. Permite o acesso ao microfone."
      setFace("idle")
    }
  }

  const handleTalkClick = (ev) => {
    ev.preventDefault()
    if (recording) finishRecording()
    else startRecording({ fromWake: false })
  }

  const updateWakeHint = async () => {
    if (!spokenHintEl) return
    try {
      const health = await api("/api/v1/health")
      const wake = health && health.voice && health.voice.wake
      if (wake && wake.mode === "openwakeword" && wake.phrase) {
        spokenHintEl.textContent = `Diz «${wake.phrase}» ou toca no ecrã`
        return
      }
    } catch {
      /* ignore */
    }
    spokenHintEl.textContent = "Diz a palavra de ativação ou toca no ecrã"
  }

  btnTalk.addEventListener("click", handleTalkClick)
  btnTalk.addEventListener("keydown", (ev) => {
    if (ev.key === " " || ev.key === "Enter") {
      ev.preventDefault()
      handleTalkClick(ev)
    }
  })

  btnPreview.addEventListener("click", async () => {
    if (activeAlertId || recording) return
    const text = previewPhrases[previewIndex % previewPhrases.length]
    previewIndex += 1
    heardEl.textContent = `A dizer: ${text}`
    try {
      const data = await api("/api/v1/voice/preview", {
        method: "POST",
        body: JSON.stringify({ text }),
      })
      if (data.audio_url) {
        playAlertAudio({
          audio_url: data.audio_url,
          play_id: `preview-${Date.now()}`,
        })
      }
    } catch (err) {
      heardEl.textContent = err.message || "Não consegui gerar a voz."
    }
  })

  btnConfirm.addEventListener("click", async () => {
    if (!activeAlertId) return
    const alertMsg = document.getElementById("alert-msg")
    try {
      await api(`/api/v1/reminders/${activeAlertId}/confirm`, { method: "POST", body: "{}" })
      hideAlert()
      await refreshNext()
    } catch (err) {
      if (alertMsg) alertMsg.textContent = err.message || "Erro. Tenta outra vez."
    }
  })

  btnSnooze.addEventListener("click", async () => {
    if (!activeAlertId) return
    const alertMsg = document.getElementById("alert-msg")
    try {
      await api(`/api/v1/reminders/${activeAlertId}/snooze`, {
        method: "POST",
        body: JSON.stringify({ minutes: 10 }),
      })
      hideAlert()
      await refreshNext()
    } catch (err) {
      if (alertMsg) alertMsg.textContent = err.message || "Erro. Tenta outra vez."
    }
  })

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault()
    formMsg.textContent = ""
    const titulo = document.getElementById("input-titulo").value
    const hora = document.getElementById("input-hora").value
    try {
      await api("/api/v1/reminders", {
        method: "POST",
        body: JSON.stringify({ titulo, hora, tipo: "tarefa", critico: false }),
      })
      form.reset()
      formMsg.textContent = "Lembrete guardado."
      await refreshNext()
    } catch (err) {
      formMsg.textContent = err.message
    }
  })

  for (const btn of exprButtons) {
    btn.addEventListener("click", () => {
      previewExpression(btn.dataset.expression || "calm")
    })
  }

  document.getElementById("btn-add").addEventListener("click", () => {
    const panel = document.getElementById("create-panel")
    panel.hidden = !panel.hidden
    if (!panel.hidden) {
      window.clearTimeout(controlsTimer)
      controlsTimer = null
      document.getElementById("input-titulo").focus()
      return
    }
    armControlsIdle()
  })

  for (const btn of libraryButtons) {
    btn.addEventListener("click", (event) => {
      event.stopPropagation()
      openLibraryWidget(btn.dataset.library || "musica")
      armControlsIdle()
    })
  }

  if (btnDebugToggle) {
    btnDebugToggle.addEventListener("click", (event) => {
      event.stopPropagation()
      setDebugOpen(debugHud.hidden)
    })
  }

  if (btnDebugClose) {
    btnDebugClose.addEventListener("click", (event) => {
      event.stopPropagation()
      setDebugOpen(false)
    })
  }

  window.addEventListener("keydown", (event) => {
    if (event.key !== "d" && event.key !== "D") return
    if (event.target && ["INPUT", "TEXTAREA"].includes(event.target.tagName)) return
    setDebugOpen(debugHud.hidden)
  })

  appEl.addEventListener("click", (event) => {
    if (activeAlertId) return
    if (
      event.target.closest("#controls") ||
      event.target.closest("#debug-hud") ||
      event.target.closest("#btn-debug-toggle")
    ) {
      if (event.target.closest("#controls")) armControlsIdle()
      return
    }
    if (controlsEl.hidden) openControls()
    else closeControls()
  })

  if (!heardEl.textContent) {
    heardEl.textContent = "Bom dia. Estou aqui."
  }
  if (spokenHintEl) spokenHintEl.hidden = false
  updateWakeHint().catch(() => {})

  tickClock()
  setInterval(tickClock, 1000)
  setFace("idle")
  refreshNext().catch(() => {})
  connectWs()
})()
