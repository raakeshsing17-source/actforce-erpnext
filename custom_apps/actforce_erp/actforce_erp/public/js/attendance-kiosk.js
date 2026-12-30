(() => {
  const root = document.querySelector(".af-attendance");
  if (!root) return;
  const kiosk = root.dataset.kiosk;
  const manager = root.dataset.manager === "1";
  const video = document.getElementById("af-video");
  const message = document.getElementById("af-message");
  const buttons = [...root.querySelectorAll("button")];
  const modelPath = "/assets/actforce_erp/vendor/face-api/model";
  let ready = false;
  let busy = false;
  let watchTimer;
  let successUntil = 0;

  function status(text, kind = "") {
    message.textContent = text;
    message.className = kind;
  }
  function setBusy(value) {
    busy = value;
    buttons.forEach(button => { button.disabled = value || (!ready && button.id !== "af-set-pin"); });
  }
  async function call(method, data) {
    const body = new URLSearchParams(data);
    const response = await fetch(`/api/method/actforce_erp.attendance_kiosk.${method}`, {
      method: "POST", credentials: "same-origin",
      headers: { "X-Frappe-CSRF-Token": frappe.csrf_token,
        "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" }, body,
    });
    const payload = await response.json();
    if (!response.ok || payload.exc_type) {
      const detail = payload._server_messages ? JSON.parse(payload._server_messages)[0] : null;
      let text = detail ? JSON.parse(detail).message : (payload.message || "The request failed.");
      if (typeof text !== "string") text = "The request failed.";
      throw new Error(text.replace(/<[^>]*>/g, ""));
    }
    return payload.message;
  }
  function snapshot() {
    if (!ready || video.readyState < 2) throw new Error("Camera is not ready.");
    const canvas = document.createElement("canvas");
    const scale = Math.min(1, 640 / video.videoWidth);
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    return canvas;
  }
  async function captureFace() {
    const canvas = snapshot();
    const faces = await faceapi.detectAllFaces(canvas,
      new faceapi.TinyFaceDetectorOptions({ inputSize: 416, scoreThreshold: 0.55 }))
      .withFaceLandmarks(true).withFaceDescriptors();
    if (faces.length !== 1) throw new Error("Show exactly one clear face to the camera and try again.");
    return { descriptor: JSON.stringify(Array.from(faces[0].descriptor)),
      photo: canvas.toDataURL("image/jpeg", 0.82) };
  }
  function gps() {
    if (!navigator.geolocation) throw new Error("Location is unavailable. Open the kiosk through HTTPS.");
    return new Promise((resolve, reject) => navigator.geolocation.getCurrentPosition(resolve,
      error => reject(new Error(`Cannot get current location: ${error.message}`)),
      { enableHighAccuracy: true, maximumAge: 0, timeout: 20000 }));
  }
  async function punch(logType) {
    if (busy) return;
    const employee = document.getElementById("af-employee").value.trim();
    const pin = document.getElementById("af-pin").value.trim();
    if (!employee || !/^\d{6}$/.test(pin)) { status("Enter your employee ID and six-digit PIN.", "error"); return; }
    setBusy(true);
    status("Checking your face and current location…");
    try {
      const [face, position] = await Promise.all([captureFace(), gps()]);
      const result = await call("record_punch", { kiosk, employee, pin, log_type: logType,
        latitude: position.coords.latitude, longitude: position.coords.longitude,
        accuracy: position.coords.accuracy, ...face });
      status(`${result.employee_name}: ${logType === "IN" ? "checked in" : "checked out"} at ${result.time}.`, "ok");
      successUntil = Date.now() + 8000;
      document.getElementById("af-employee").value = "";
      document.getElementById("af-pin").value = "";
    } catch (error) { status(error.message, "error"); }
    finally { setBusy(false); }
  }
  async function managerAction(method) {
    if (busy) return;
    const employee = document.getElementById("af-enroll-employee").value.trim();
    if (!employee) { status("Enter the employee ID first.", "error"); return; }
    setBusy(true);
    status(method === "set_employee_pin" ? "Setting PIN…" : "Capturing enrolment photo…");
    try {
      const data = method === "set_employee_pin"
        ? { employee, pin: document.getElementById("af-new-pin").value.trim() }
        : { employee, ...(await captureFace()) };
      await call(method, data);
      status(method === "set_employee_pin" ? "PIN saved. Give it privately to the employee." : "Face enrolled for this employee.", "ok");
      document.getElementById("af-new-pin").value = "";
    } catch (error) { status(error.message, "error"); }
    finally { setBusy(false); }
  }
  async function liveFaceStatus() {
    if (busy || !ready || video.readyState < 2 || Date.now() < successUntil) return;
    try {
      const faces = await faceapi.detectAllFaces(video,
        new faceapi.TinyFaceDetectorOptions({ inputSize: 224, scoreThreshold: 0.55 }));
      if (!busy) status(faces.length === 1 ? "One face visible. Ready to capture." :
        faces.length ? "Only one person should be in the frame." : "Position your face in the camera frame.");
    } catch (_) { /* The capture action displays a useful error if detection fails. */ }
  }
  async function start() {
    setBusy(true);
    try {
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia)
        throw new Error("Camera and GPS require an HTTPS kiosk address on the phone.");
      if (!window.faceapi) throw new Error("The local face detection library did not load.");
      await Promise.all([faceapi.nets.tinyFaceDetector.loadFromUri(modelPath),
        faceapi.nets.faceLandmark68TinyNet.loadFromUri(modelPath),
        faceapi.nets.faceRecognitionNet.loadFromUri(modelPath)]);
      const stream = await navigator.mediaDevices.getUserMedia({ audio: false,
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } } });
      video.srcObject = stream;
      await video.play();
      if (kiosk) await call("get_kiosk_status", { kiosk });
      ready = true;
      status("Camera ready. Position one face in the frame.");
      watchTimer = setInterval(liveFaceStatus, 2500);
    } catch (error) { status(error.message, "error"); }
    finally { setBusy(false); }
  }
  document.getElementById("af-in")?.addEventListener("click", () => punch("IN"));
  document.getElementById("af-out")?.addEventListener("click", () => punch("OUT"));
  if (manager) {
    document.getElementById("af-set-pin")?.addEventListener("click", () => managerAction("set_employee_pin"));
    document.getElementById("af-enroll")?.addEventListener("click", () => managerAction("enroll_employee_face"));
  }
  window.addEventListener("pagehide", () => {
    if (watchTimer) clearInterval(watchTimer);
    video.srcObject?.getTracks().forEach(track => track.stop());
  });
  start();
})();
