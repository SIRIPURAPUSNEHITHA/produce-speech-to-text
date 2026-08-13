const recordBtn = document.getElementById("recordBtn");
const pulse = document.getElementById("pulse");
const micLabel = document.getElementById("micLabel");

const liveTranscript =
    document.getElementById("liveTranscript");

const saveBtn =
    document.getElementById("saveBtn");

const clearBtn =
    document.getElementById("clearBtn");

const timerEl =
    document.getElementById("timer");

const language =
    document.getElementById("language");

const languageBadge =
    document.getElementById("languageBadge");

const statusDot =
    document.getElementById("statusDot");

const statusText =
    document.getElementById("statusText");

const statusSub =
    document.getElementById("statusSub");

const historyList =
    document.getElementById("historyList");

const search =
    document.getElementById("search");

const editModal =
    document.getElementById("editModal");

const editText =
    document.getElementById("editText");

const closeModal =
    document.getElementById("closeModal");

const cancelEdit =
    document.getElementById("cancelEdit");

const saveEdit =
    document.getElementById("saveEdit");


let mediaRecorder = null;

let stream = null;

let chunks = [];

let isRecording = false;

let timer = null;

let seconds = 0;

let transcript = "";

let lastLanguage = "auto";

let editId = null;

let ws = null;


// ============================================================
// STATUS
// ============================================================

function setStatus(recording) {

    statusDot.classList.toggle(
        "recording",
        recording
    );

    recordBtn.classList.toggle(
        "recording",
        recording
    );

    pulse.classList.toggle(
        "recording",
        recording
    );


    if (recording) {

        statusText.textContent =
            "Recording in progress";

        statusSub.textContent =
            "Listening to your microphone";

        micLabel.textContent =
            "Click to stop recording";

    } else {

        statusText.textContent =
            "Ready to record";

        statusSub.textContent =
            "Microphone is waiting";

        micLabel.textContent =
            "Click to start recording";
    }
}


// ============================================================
// TIMER
// ============================================================

function formatTime(total) {

    const minutes =
        String(Math.floor(total / 60))
            .padStart(2, "0");

    const seconds =
        String(total % 60)
            .padStart(2, "0");

    return `${minutes}:${seconds}`;
}


function resetTimer() {

    clearInterval(timer);

    seconds = 0;

    timerEl.textContent =
        "00:00";
}


function updateTimer() {

    seconds += 1;

    timerEl.textContent =
        formatTime(seconds);
}


// ============================================================
// WEBSOCKET
// ============================================================

function connectSocket() {

    const protocol =
        location.protocol === "https:"
            ? "wss"
            : "ws";


    ws = new WebSocket(
        `${protocol}://${location.host}/ws/transcribe`
    );


    ws.onopen = () => {

        console.log(
            "Connected to SpeechFlow server."
        );
    };


    ws.onmessage = (event) => {

        const data =
            JSON.parse(event.data);


        if (
            data.type === "transcript"
        ) {

            if (
                data.text &&
                data.text.trim()
            ) {

                transcript =
                    data.text.trim();


                liveTranscript.textContent =
                    transcript;


                saveBtn.disabled =
                    false;


                lastLanguage =
                    data.language || "auto";


                if (
                    data.language ===
                    "multilingual"
                ) {

                    languageBadge.textContent =
                        "MULTI";

                } else {

                    languageBadge.textContent =
                        lastLanguage.toUpperCase();
                }


                console.log(
                    "Detected languages:",
                    data.languages
                );
            }
        }


        if (
            data.type === "error"
        ) {

            console.error(
                data.message
            );

            statusSub.textContent =
                "Transcription error.";
        }
    };


    ws.onerror = (error) => {

        console.error(
            "WebSocket error:",
            error
        );
    };


    ws.onclose = () => {

        console.log(
            "WebSocket disconnected."
        );

        ws = null;
    };
}


// ============================================================
// START RECORDING
// ============================================================

async function startRecording() {

    if (
        !navigator.mediaDevices ||
        !navigator.mediaDevices.getUserMedia
    ) {

        alert(
            "Your browser does not support microphone recording."
        );

        return;
    }


    stream =
        await navigator.mediaDevices.getUserMedia({
            audio: true
        });


    chunks = [];

    transcript = "";

    liveTranscript.textContent =
        "Listening...";


    saveBtn.disabled =
        true;


    resetTimer();


    if (
        !ws ||
        ws.readyState !== WebSocket.OPEN
    ) {

        connectSocket();

        await new Promise(
            resolve =>
                setTimeout(
                    resolve,
                    500
                )
        );
    }


    mediaRecorder =
        new MediaRecorder(
            stream,
            {
                mimeType: "audio/webm"
            }
        );


    mediaRecorder.ondataavailable =
        event => {

            if (
                event.data &&
                event.data.size > 0
            ) {

                chunks.push(
                    event.data
                );
            }
        };


    mediaRecorder.start();


    isRecording = true;

    setStatus(true);


    timer =
        setInterval(
            updateTimer,
            1000
        );
}


// ============================================================
// STOP RECORDING
// ============================================================

async function stopRecording() {

    isRecording = false;

    clearInterval(timer);


    if (
        mediaRecorder &&
        mediaRecorder.state !== "inactive"
    ) {

        mediaRecorder.stop();
    }


    if (stream) {

        stream
            .getTracks()
            .forEach(
                track =>
                    track.stop()
            );
    }


    setStatus(false);

    micLabel.textContent =
        "Transcription complete";


    await new Promise(
        resolve =>
            setTimeout(
                resolve,
                700
            )
    );


    const blob =
        new Blob(
            chunks,
            {
                type: "audio/webm"
            }
        );


    if (blob.size <= 100) {

        liveTranscript.textContent =
            "No speech detected.";

        return;
    }


    if (
        !ws ||
        ws.readyState !== WebSocket.OPEN
    ) {

        connectSocket();

        await new Promise(
            resolve =>
                setTimeout(
                    resolve,
                    500
                )
        );
    }


    if (
        !ws ||
        ws.readyState !== WebSocket.OPEN
    ) {

        liveTranscript.textContent =
            "Could not connect to server.";

        return;
    }


    const buffer =
        await blob.arrayBuffer();


    const bytes =
        new Uint8Array(buffer);


    let binary = "";

    const step = 0x8000;


    for (
        let i = 0;
        i < bytes.length;
        i += step
    ) {

        binary +=
            String.fromCharCode(
                ...bytes.subarray(
                    i,
                    i + step
                )
            );
    }


    const encoded =
        btoa(binary);


    ws.send(
        JSON.stringify({

            action: "audio",

            data: encoded,

            language: language.value

        })
    );
}


// ============================================================
// RECORD BUTTON
// ============================================================

recordBtn.addEventListener(
    "click",
    async () => {

        try {

            if (!isRecording) {

                await startRecording();

            } else {

                await stopRecording();
            }

        } catch (error) {

            console.error(
                error
            );

            alert(
                "Could not access the microphone."
            );

            setStatus(false);
        }
    }
);


// ============================================================
// CLEAR
// ============================================================

clearBtn.addEventListener(
    "click",
    () => {

        transcript = "";

        liveTranscript.textContent =
            "Your words will appear here after you speak...";

        saveBtn.disabled =
            true;

        languageBadge.textContent =
            "AUTO";

        resetTimer();
    }
);


// ============================================================
// SAVE
// ============================================================

saveBtn.addEventListener(
    "click",
    async () => {

        if (!transcript.trim()) {
            return;
        }


        saveBtn.disabled = true;


        const response =
            await fetch(
                "/api/transcriptions",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body: JSON.stringify({

                        text:
                            transcript,

                        language:
                            lastLanguage ||
                            language.value,

                        duration:
                            seconds
                    })
                }
            );


        if (!response.ok) {

            alert(
                "Could not save transcription."
            );

            saveBtn.disabled = false;

            return;
        }


        await loadHistory();


        saveBtn.textContent =
            "Saved ✓";


        setTimeout(
            () => {

                saveBtn.textContent =
                    "Save transcription";

                saveBtn.disabled =
                    false;

            },
            1300
        );
    }
);


// ============================================================
// HISTORY
// ============================================================

async function loadHistory() {

    const response =
        await fetch(
            "/api/transcriptions"
        );


    const items =
        await response.json();


    renderHistory(items);
}


function renderHistory(items) {

    const query =
        search.value
            .trim()
            .toLowerCase();


    const filtered =
        items.filter(
            item =>
                item.text
                    .toLowerCase()
                    .includes(query)
        );


    if (!filtered.length) {

        historyList.innerHTML =
            `<div class="empty">
                No transcriptions found yet.
            </div>`;

        return;
    }


    historyList.innerHTML =
        filtered.map(
            item => `

            <article class="history-item">

                <div>

                    <div class="history-text">
                        ${escapeHtml(item.text)}
                    </div>

                    <div class="meta">
                        ${new Date(
                            item.created_at
                        ).toLocaleString()}
                        ·
                        ${escapeHtml(
                            item.language || "auto"
                        )}
                        ·
                        ${Math.round(
                            item.duration || 0
                        )} sec
                    </div>

                </div>


                <div class="item-actions">

                    <button
                        class="small-btn"
                        onclick="openEdit(
                            ${item.id},
                            '${escapeAttr(item.text)}'
                        )"
                    >
                        Edit
                    </button>


                    <button
                        class="small-btn delete"
                        onclick="deleteItem(
                            ${item.id}
                        )"
                    >
                        Delete
                    </button>

                </div>

            </article>

        `
        ).join("");
}


// ============================================================
// EDIT
// ============================================================

window.openEdit =
    function(id, text) {

        editId = id;

        editText.value =
            decodeURIComponent(text);

        editModal.classList.remove(
            "hidden"
        );
    };


// ============================================================
// DELETE
// ============================================================

window.deleteItem =
    async function(id) {

        if (
            !confirm(
                "Delete this transcription?"
            )
        ) {
            return;
        }


        await fetch(
            `/api/transcriptions/${id}`,
            {
                method: "DELETE"
            }
        );


        await loadHistory();
    };


// ============================================================
// SAVE EDIT
// ============================================================

saveEdit.addEventListener(
    "click",
    async () => {

        if (
            !editId ||
            !editText.value.trim()
        ) {

            return;
        }


        await fetch(
            `/api/transcriptions/${editId}`,
            {
                method: "PUT",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body: JSON.stringify({
                    text:
                        editText.value.trim()
                })
            }
        );


        closeEdit();

        await loadHistory();
    }
);


// ============================================================
// CLOSE EDIT
// ============================================================

function closeEdit() {

    editModal.classList.add(
        "hidden"
    );

    editId = null;
}


closeModal.addEventListener(
    "click",
    closeEdit
);


cancelEdit.addEventListener(
    "click",
    closeEdit
);


// ============================================================
// SEARCH
// ============================================================

search.addEventListener(
    "input",
    loadHistory
);


// ============================================================
// HTML ESCAPE
// ============================================================

function escapeHtml(value) {

    return String(value).replace(
        /[&<>"']/g,
        character => ({

            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"

        })[character]
    );
}


function escapeAttr(value) {

    return encodeURIComponent(
        String(value)
    );
}


// ============================================================
// START
// ============================================================

connectSocket();

loadHistory();