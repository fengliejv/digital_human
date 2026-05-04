async function api(path, options) {
  const res = await fetch(path, options);
  if (res.status === 401) {
    window.location.href = "/login";
    throw new Error("not authenticated");
  }
  const contentType = res.headers.get("content-type") || "";
  let body = null;
  if (contentType.includes("application/json")) {
    body = await res.json();
  } else {
    body = await res.text();
  }
  if (!res.ok) {
    const msg = typeof body === "string" ? body : body?.detail || JSON.stringify(body);
    throw new Error(msg);
  }
  return body;
}

function setStatus(el, obj) {
  if (!el) return;
  el.textContent = typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
}

function renderHistory(el, items) {
  if (!el) return;
  if (!items || items.length === 0) {
    el.textContent = "暂无历史记录";
    return;
  }
  const lines = items.map((it) => {
    const t = new Date((it.created_at || 0) * 1000).toLocaleString();
    const title = it.title || "未命名";
    const status = it.status;
    return `${t} | ${title} | avatar=${it.avatar_id || "-"} | voice=${it.voice_id || "-"} | status=${status}`;
  });
  el.textContent = lines.join("\n");
}

async function pollTask({ statusEl, pollFn, doneFn }) {
  let active = true;
  while (active) {
    const data = await pollFn();
    setStatus(statusEl, data);
    const s = data?.status;
    if (s === 3 || s === 4) {
      active = false;
      if (doneFn) doneFn(data);
      return data;
    }
    await new Promise((r) => setTimeout(r, 3000));
  }
}

window.addEventListener("DOMContentLoaded", async () => {
  const avatarStatus = document.getElementById("avatar-status");
  const voiceStatus = document.getElementById("voice-status");
  const videoStatus = document.getElementById("video-status");
  const videoHistory = document.getElementById("video-history");
  const videoUrlInput = document.getElementById("video-url");
  const btnTranscript = document.getElementById("btn-transcript");
  const textEditor = document.getElementById("text-editor");
  const btnPolish = document.getElementById("btn-polish");
  const btnUsePolished = document.getElementById("btn-use-polished");
  const polishedEditor = document.getElementById("polished-editor");
  const btnCreateVideo = document.getElementById("btn-create-video");
  const videoTitle = document.getElementById("video-title");
  const downloadLink = document.getElementById("download-link");
  const btnLogout = document.getElementById("btn-logout");

  if (btnLogout) {
    btnLogout.addEventListener("click", async () => {
      try {
        await api("/logout", { method: "POST" });
      } finally {
        window.location.href = "/login";
      }
    });
  }

  try {
    const state = await api("/api/web/state");
    if (state?.transcript_text) textEditor.value = state.transcript_text;
    if (state?.polished_text) polishedEditor.value = state.polished_text;
    if (state?.source_video_url) videoUrlInput.value = state.source_video_url;
    if (state?.avatar_task_id) {
      setStatus(avatarStatus, { avatar_task_id: state.avatar_task_id, avatar_id: state.avatar_id || null });
    }
    if (state?.voice_task_id) {
      setStatus(voiceStatus, { voice_task_id: state.voice_task_id, voice_id: state.voice_id || null });
    }
    if (state?.video_task_id) {
      setStatus(videoStatus, { video_task_id: state.video_task_id });
    }
    const vids = await api("/api/web/videos");
    renderHistory(videoHistory, vids.items || []);
  } catch (e) {
    setStatus(videoStatus, String(e?.message || e));
  }

  const formAvatar = document.getElementById("form-avatar");
  formAvatar.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    setStatus(avatarStatus, "上传中...");
    try {
      const fd = new FormData(formAvatar);
      const created = await api("/api/web/avatar/upload", { method: "POST", body: fd });
      setStatus(avatarStatus, created);
      await pollTask({
        statusEl: avatarStatus,
        pollFn: () => api(`/api/web/avatar/task/${created.task_id}`),
      });
    } catch (e) {
      setStatus(avatarStatus, String(e?.message || e));
    }
  });

  const formVoice = document.getElementById("form-voice");
  formVoice.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    setStatus(voiceStatus, "上传中...");
    try {
      const fd = new FormData(formVoice);
      const created = await api("/api/web/voice/upload", { method: "POST", body: fd });
      setStatus(voiceStatus, created);
      await pollTask({
        statusEl: voiceStatus,
        pollFn: () => api(`/api/web/voice/task/${created.task_id}`),
      });
    } catch (e) {
      setStatus(voiceStatus, String(e?.message || e));
    }
  });

  btnTranscript.addEventListener("click", async () => {
    setStatus(videoStatus, "");
    btnTranscript.disabled = true;
    try {
      const url = (videoUrlInput.value || "").trim();
      if (!url) throw new Error("请输入视频 URL");
      const data = await api("/api/web/transcript", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ video_url: url }),
      });
      textEditor.value = data.text || "";
    } catch (e) {
      setStatus(videoStatus, String(e?.message || e));
    } finally {
      btnTranscript.disabled = false;
    }
  });

  btnPolish.addEventListener("click", async () => {
    btnPolish.disabled = true;
    try {
      const text = (textEditor.value || "").trim();
      if (!text) throw new Error("没有可润色的文本");
      const data = await api("/api/web/polish", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      polishedEditor.value = data.text || "";
    } catch (e) {
      setStatus(videoStatus, String(e?.message || e));
    } finally {
      btnPolish.disabled = false;
    }
  });

  btnUsePolished.addEventListener("click", async () => {
    const t = (polishedEditor.value || "").trim();
    if (t) textEditor.value = t;
  });

  btnCreateVideo.addEventListener("click", async () => {
    btnCreateVideo.disabled = true;
    setStatus(videoStatus, "创建中...");
    try {
      const text = (textEditor.value || "").trim();
      if (!text) throw new Error("请输入文本");
      const title = (videoTitle.value || "").trim();
      const created = await api("/api/web/video/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, title }),
      });
      setStatus(videoStatus, created);
      await pollTask({
        statusEl: videoStatus,
        pollFn: () => api(`/api/web/video/task/${created.task_id}`),
        doneFn: () => {
          downloadLink.href = "/download/video";
        },
      });
      const vids = await api("/api/web/videos");
      renderHistory(videoHistory, vids.items || []);
    } catch (e) {
      setStatus(videoStatus, String(e?.message || e));
    } finally {
      btnCreateVideo.disabled = false;
    }
  });
});
