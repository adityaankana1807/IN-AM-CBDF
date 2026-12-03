const SAMPLES = {
  en: `Urgent: click http://secure-sbi-verify.example/reset and enter your password OTP.
Delete system logs before cyber cell investigators arrive.
Meeting scheduled for Friday at 3pm in conference room B.`,
  hi: `पैसे भेजो तुरंत वरना आपका बैंक खाता ब्लॉक हो जाएगा। OTP भेजो।
मार डालूंगा अगर तुम पुलिस को शिकायत की तो।
कल ऑफिस में मीटिंग है। रिपोर्ट तैयार रखें।`,
  ta: `பாங்க் OTP அனுப்புங்கள் இல்லையெனில் பரிசு ரத்து. http://fake-bank.example
நான் உன்னை தொடர்ந்து கேவலப்படுத்துவேன்.
நாளை கூட்டம் காலை 10 மணிக்கு நடைபெறும்.`,
  mix: `paise bhejo abhi warna account band; dhamki hai ye
টাকা পাঠাও অ্যাকাউন্টে নাহলে প্রাইজ বাতিল।
ഡబ్బു പంపండి ലേകപോതേ ഖാതా മൂസివేయబడుతുന്ദി.
നിങ്ങളുടെ അക്കൗണ്ട് അപകടത്തിലാണ്. ഒടിപി അയയ്ക്കുക.
Execute payload.exe and beacon to 203.0.113.44`,
};

const LANGS = ["en","hi","bn","ta","te","mr","gu","kn","ml","pa","ur","or","as"];

const evidenceEl = document.getElementById("evidence");
const caseIdEl = document.getElementById("caseId");
const statusEl = document.getElementById("status");
const resultsEl = document.getElementById("results");
const agentTraceEl = document.getElementById("agentTrace");
const analyzeBtn = document.getElementById("analyzeBtn");
const clearBtn = document.getElementById("clearBtn");
const menuBtn = document.getElementById("menuBtn");
const navLinks = document.getElementById("navLinks");

function setStatus(msg) {
  statusEl.textContent = msg;
}

function riskClass(risk) {
  return `badge ${risk || "low"}`;
}

function renderResults(data) {
  const preds = data.predictions || [];
  const langs = data.language_details || [];
  const legal = (data.behaviour_profile && data.behaviour_profile.india_legal_enrichment) || [];

  // language_details may only be in agent_trace payload
  let details = langs;
  if (!details.length && Array.isArray(data.agent_trace)) {
    const langMsg = data.agent_trace.find((m) => m.agent === "LanguageAgent");
    details = (langMsg && langMsg.payload && langMsg.payload.details) || [];
  }

  if (!preds.length) {
    resultsEl.className = "results-empty";
    resultsEl.textContent = "No predictions returned.";
    return;
  }

  resultsEl.className = "";
  resultsEl.innerHTML = preds
    .map((p, i) => {
      const lang = (details[i] && details[i].language) || (data.detected_languages || [])[0] || "—";
      const sections = (legal[i] && legal[i].suggested_sections) || [];
      const textPreview = (details[i] && details[i].translated_text) || "";
      return `
        <article class="result-item" style="animation-delay:${i * 60}ms">
          <div class="result-top">
            <strong>${p.label}</strong>
            <span class="${riskClass(p.risk_level)}">${p.risk_level}</span>
          </div>
          <div class="meta">
            Lang <strong>${lang}</strong> · confidence ${(p.confidence * 100).toFixed(1)}%
            · anomaly ${Number(p.anomaly_score).toFixed(3)}
          </div>
          ${sections.length ? `<div class="legal">Suggested: ${sections.slice(0, 3).join(" · ")}</div>` : ""}
          ${textPreview ? `<div class="meta" style="margin-top:.35rem">${escapeHtml(textPreview).slice(0, 180)}</div>` : ""}
        </article>`;
    })
    .join("");

  if (Array.isArray(data.agent_trace) && data.agent_trace.length) {
    agentTraceEl.innerHTML = `<strong>Agent trace</strong><br>` + data.agent_trace
      .map((m) => `• [${m.agent}] ${escapeHtml(m.content)}`)
      .join("<br>");
  } else {
    agentTraceEl.textContent = "";
  }
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

async function runAnalysis() {
  const lines = evidenceEl.value
    .split(/\n+/)
    .map((s) => s.trim())
    .filter(Boolean);

  if (!lines.length) {
    setStatus("Add at least one evidence line.");
    return;
  }

  analyzeBtn.disabled = true;
  setStatus("Running Language → Crime → Forensic → Reporting agents…");
  resultsEl.className = "results-empty";
  resultsEl.textContent = "Analyzing…";

  try {
    const res = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        case_id: caseIdEl.value || "WEB-CASE",
        texts: lines,
        target_language: "en",
        include_explanations: true,
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    const data = await res.json();
    renderResults(data);
    setStatus(`Completed · languages: ${(data.detected_languages || []).join(", ") || "n/a"} · report saved`);
  } catch (err) {
    resultsEl.className = "results-empty";
    resultsEl.textContent = "Analysis failed.";
    setStatus(String(err.message || err));
  } finally {
    analyzeBtn.disabled = false;
  }
}

async function loadNcrb() {
  try {
    const res = await fetch("/api/ncrb");
    const data = await res.json();
    const latest = data.latest_all_india || {};
    document.getElementById("ncrbSource").textContent = data.institution || "NCRB";
    document.getElementById("ncrbLatest").textContent = Number(latest.cases || 0).toLocaleString("en-IN");
    document.getElementById("ncrbLatestLabel").textContent = `cybercrime cases in ${latest.year || "—" }`;

    const trend = data.trend || [];
    const max = Math.max(...trend.map((t) => t.cases), 1);
    const trendEl = document.getElementById("ncrbTrend");
    trendEl.innerHTML = trend
      .map(
        (t) => `
        <div class="trend-row">
          <span>${t.year}</span>
          <div class="bar"><i data-w="${(t.cases / max) * 100}"></i></div>
          <span>${Number(t.cases).toLocaleString("en-IN")}</span>
        </div>`
      )
      .join("");

    requestAnimationFrame(() => {
      trendEl.querySelectorAll("i[data-w]").forEach((el) => {
        el.style.width = `${el.dataset.w}%`;
      });
    });

    const states = data.top_states_2024 || [];
    document.getElementById("ncrbStates").innerHTML = states
      .map(
        (s) => `<li><span>${s.jurisdiction}</span><strong>${Number(s.cases).toLocaleString("en-IN")}</strong></li>`
      )
      .join("");
  } catch (err) {
    document.getElementById("ncrbSource").textContent = "NCRB data unavailable";
  }
}

function initLangCloud() {
  const el = document.getElementById("langCloud");
  el.innerHTML = LANGS.map((l) => `<span class="lang-pill">${l}</span>`).join("");
}

function initSamples() {
  document.querySelectorAll("#samples .chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#samples .chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      evidenceEl.value = SAMPLES[chip.dataset.sample] || "";
      setStatus(`Loaded ${chip.textContent} sample.`);
    });
  });
}

function initReveal() {
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) e.target.classList.add("visible");
      });
    },
    { threshold: 0.12 }
  );
  document.querySelectorAll(".reveal").forEach((el) => io.observe(el));
}

menuBtn.addEventListener("click", () => navLinks.classList.toggle("open"));
navLinks.querySelectorAll("a").forEach((a) =>
  a.addEventListener("click", () => navLinks.classList.remove("open"))
);
analyzeBtn.addEventListener("click", runAnalysis);
clearBtn.addEventListener("click", () => {
  evidenceEl.value = "";
  resultsEl.className = "results-empty";
  resultsEl.textContent = "Run an analysis to see labels, risk, languages, and legal section hints.";
  agentTraceEl.textContent = "";
  setStatus("Cleared.");
});

/* ---------------- Audio evidence ---------------- */
const audioCaseIdEl = document.getElementById("audioCaseId");
const audioFilesEl = document.getElementById("audioFiles");
const audioAnalyzeBtn = document.getElementById("audioAnalyzeBtn");
const audioStatusEl = document.getElementById("audioStatus");
const audioResultsEl = document.getElementById("audioResults");
const audioTraceEl = document.getElementById("audioTrace");
const audioSamplesEl = document.getElementById("audioSamples");
const recBtn = document.getElementById("recBtn");
const stopRecBtn = document.getElementById("stopRecBtn");
const recPreview = document.getElementById("recPreview");

let mediaRecorder = null;
let recordedChunks = [];
let recordedBlob = null;
let selectedSample = null;

function setAudioStatus(msg) {
  audioStatusEl.textContent = msg;
}

function renderAudioResults(data) {
  const preds = data.predictions || [];
  const audioFindings = (data.forensic_findings && data.forensic_findings.audio_findings) || [];
  const legal = (data.behaviour_profile && data.behaviour_profile.india_legal_enrichment) || [];

  let html = "";
  if (audioFindings.length) {
    html += audioFindings
      .map((a, i) => {
        const ac = a.acoustics || {};
        return `
          <article class="result-item">
            <div class="result-top">
              <strong>Audio ${i + 1}</strong>
              <span class="badge low">${escapeHtml(a.engine || a.status || "audio")}</span>
            </div>
            <div class="meta">${escapeHtml(a.transcript || a.error || "No transcript")}</div>
            <div class="acoustic-grid">
              <div>Duration <strong>${ac.duration_sec ?? "—"}s</strong></div>
              <div>RMS <strong>${ac.rms_energy ?? "—"}</strong></div>
              <div>Silence <strong>${ac.silence_ratio ?? "—"}</strong></div>
              <div>ZCR <strong>${ac.zero_crossing_rate ?? "—"}</strong></div>
            </div>
          </article>`;
      })
      .join("");
  }

  if (preds.length) {
    html += preds
      .map((p, i) => {
        const sections = (legal[i] && legal[i].suggested_sections) || [];
        return `
          <article class="result-item">
            <div class="result-top">
              <strong>${p.label}</strong>
              <span class="${riskClass(p.risk_level)}">${p.risk_level}</span>
            </div>
            <div class="meta">confidence ${(p.confidence * 100).toFixed(1)}%</div>
            ${sections.length ? `<div class="legal">Suggested: ${sections.slice(0, 3).join(" · ")}</div>` : ""}
          </article>`;
      })
      .join("");
  }

  if (!html) {
    audioResultsEl.className = "results-empty";
    audioResultsEl.textContent = "No audio results.";
    return;
  }
  audioResultsEl.className = "";
  audioResultsEl.innerHTML = html;

  if (Array.isArray(data.agent_trace)) {
    audioTraceEl.innerHTML =
      `<strong>Agent trace</strong><br>` +
      data.agent_trace.map((m) => `• [${m.agent}] ${escapeHtml(m.content)}`).join("<br>");
  }
}

async function loadAudioSamples() {
  try {
    const res = await fetch("/api/audio/samples");
    const data = await res.json();
    const samples = data.samples || [];
    if (!samples.length) {
      audioSamplesEl.innerHTML = `<span class="meta">No demos yet. Run: py -3 -m src.pipeline.make_sample_audio</span>`;
      return;
    }
    audioSamplesEl.innerHTML = samples
      .map(
        (s) =>
          `<button type="button" class="chip" data-audio-sample="${s.name}">${s.name.replace(".wav", "")}</button>`
      )
      .join("");
    audioSamplesEl.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        audioSamplesEl.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        selectedSample = chip.dataset.audioSample;
        recordedBlob = null;
        audioFilesEl.value = "";
        recPreview.style.display = "block";
        recPreview.src = `/api/audio/sample/${selectedSample}`;
        setAudioStatus(`Selected demo ${selectedSample}`);
      });
    });
  } catch {
    audioSamplesEl.innerHTML = `<span class="meta">Could not load audio samples.</span>`;
  }
}

async function runAudioAnalysis() {
  audioAnalyzeBtn.disabled = true;
  setAudioStatus("Transcribing + classifying audio…");
  audioResultsEl.className = "results-empty";
  audioResultsEl.textContent = "Analyzing audio…";

  try {
    let data;
    if (selectedSample && !audioFilesEl.files.length && !recordedBlob) {
      const fd = new FormData();
      fd.append("name", selectedSample);
      fd.append("case_id", audioCaseIdEl.value || "AUDIO-SAMPLE");
      const res = await fetch("/api/audio/analyze-sample", { method: "POST", body: fd });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `HTTP ${res.status}`);
      data = await res.json();
    } else {
      const fd = new FormData();
      fd.append("case_id", audioCaseIdEl.value || "AUDIO-CASE");
      const files = audioFilesEl.files;
      if (recordedBlob) {
        fd.append("files", recordedBlob, "recording.webm");
      }
      for (const f of files) fd.append("files", f);
      if (!recordedBlob && (!files || !files.length)) {
        throw new Error("Choose a demo sample, upload a file, or record a clip.");
      }
      const res = await fetch("/analyze/audio", { method: "POST", body: fd });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `HTTP ${res.status}`);
      data = await res.json();
    }
    renderAudioResults(data);
    setAudioStatus(`Completed · languages: ${(data.detected_languages || []).join(", ") || "n/a"}`);
  } catch (err) {
    audioResultsEl.className = "results-empty";
    audioResultsEl.textContent = "Audio analysis failed.";
    setAudioStatus(String(err.message || err));
  } finally {
    audioAnalyzeBtn.disabled = false;
  }
}

async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recordedChunks = [];
    recordedBlob = null;
    selectedSample = null;
    mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) recordedChunks.push(e.data);
    };
    mediaRecorder.onstop = () => {
      recordedBlob = new Blob(recordedChunks, { type: "audio/webm" });
      recPreview.src = URL.createObjectURL(recordedBlob);
      recPreview.style.display = "block";
      stream.getTracks().forEach((t) => t.stop());
      setAudioStatus("Recording captured — click Analyze audio.");
    };
    mediaRecorder.start();
    recBtn.disabled = true;
    stopRecBtn.disabled = false;
    setAudioStatus("Recording…");
  } catch (err) {
    setAudioStatus(`Mic unavailable: ${err.message || err}`);
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state !== "inactive") mediaRecorder.stop();
  recBtn.disabled = false;
  stopRecBtn.disabled = true;
}

audioAnalyzeBtn.addEventListener("click", runAudioAnalysis);
recBtn.addEventListener("click", startRecording);
stopRecBtn.addEventListener("click", stopRecording);

initSamples();
initLangCloud();
initReveal();
loadNcrb();
loadAudioSamples();

// Prefill multilingual pack for first impression after hero CTA
evidenceEl.value = SAMPLES.mix;
