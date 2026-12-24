
/* =========================================
   CORENEWS UPLOAD ENGINE
   VERSION 1.0
   FRONTEND CONTROLLER
========================================= */


/* =========================================
   DOM ELEMENTS
========================================= */

const videoInput = document.getElementById("videoInput");

const dropZone = document.getElementById("dropZone");

const selectedFilePanel = document.getElementById("selectedFile");

const fileName = document.getElementById("fileName");

const fileSize = document.getElementById("fileSize");

const uploadMessage = document.getElementById("uploadMessage");

const removeFileButton = document.getElementById("removeFile");

const processButton = document.getElementById("processButton");

const processingStatus = document.getElementById("processingStatus");

const progressContainer = document.getElementById("progressContainer");

const progressBar = document.getElementById("progressBar");

const progressText = document.getElementById("progressText");

const outputPlaceholder = document.getElementById("outputPlaceholder");

const outputResult = document.getElementById("outputResult");

const outputName = document.getElementById("outputName");

const downloadButton = document.getElementById("downloadButton");


/* =========================================
   SETTINGS ELEMENTS
========================================= */

const resolutionInput = document.getElementById("resolution");

const frameRateInput = document.getElementById("frameRate");

const codecInput = document.getElementById("codec");

const qualityInput = document.getElementById("quality");

const interpolationInput = document.getElementById("interpolation");

const audioInput = document.getElementById("audio");


/* =========================================
   APPLICATION STATE
========================================= */

let currentFile = null;

const ALLOWED_EXTENSIONS = [
    ".mp4",
    ".mov"
];


/* =========================================
   INITIALIZATION
========================================= */

function initializeCoreNews() {

    if (
        !videoInput ||
        !dropZone ||
        !processButton ||
        !processingStatus
    ) {
        console.error(
            "[CORENEWS] Required HTML elements are missing."
        );

        return;
    }

    processButton.disabled = true;

    processingStatus.textContent =
        "Waiting for video input.";

    console.log(
        "================================"
    );

    console.log(
        "CORENEWS UPLOAD ENGINE"
    );

    console.log(
        "VERSION 1.0"
    );

    console.log(
        "FRONTEND INITIALIZED"
    );

    console.log(
        "================================"
    );
}


/* =========================================
   FILE SIZE FORMATTER
========================================= */

function formatFileSize(bytes) {

    if (bytes === 0) {
        return "0 Bytes";
    }

    const units = [
        "Bytes",
        "KB",
        "MB",
        "GB",
        "TB"
    ];

    const index = Math.floor(
        Math.log(bytes) / Math.log(1024)
    );

    const size = bytes / Math.pow(1024, index);

    return size.toFixed(2) + " " + units[index];
}


/* =========================================
   FILE VALIDATION
========================================= */

function isValidVideo(file) {

    if (!file) {
        return false;
    }

    const name = file.name.toLowerCase();

    const extension = name.substring(
        name.lastIndexOf(".")
    );

    return ALLOWED_EXTENSIONS.includes(extension);
}


/* =========================================
   HANDLE VIDEO SELECTION
========================================= */

function handleVideoSelection(file) {

    if (!file) {
        return;
    }

    if (!isValidVideo(file)) {

        uploadMessage.textContent =
            "Unsupported file. Please select an MP4 or MOV video.";

        uploadMessage.style.color = "#ff7777";

        console.warn(
            "[CORENEWS] Invalid file selected:",
            file.name
        );

        return;
    }

    currentFile = file;

    updateFileInterface();

    console.log(
        "[CORENEWS] Video selected:",
        file.name
    );
}


/* =========================================
   UPDATE FILE INTERFACE
========================================= */

function updateFileInterface() {

    if (!currentFile) {
        return;
    }

    selectedFilePanel.hidden = false;

    fileName.textContent = currentFile.name;

    fileSize.textContent = formatFileSize(
        currentFile.size
    );

    uploadMessage.textContent =
        "Video successfully added to CoreNews.";

    uploadMessage.style.color = "#aaaaaa";

    processButton.disabled = false;

    processingStatus.textContent =
        "Video ready for configuration.";

    outputPlaceholder.hidden = false;

    outputResult.hidden = true;

    progressContainer.hidden = true;

}


/* =========================================
   REMOVE VIDEO
========================================= */

function removeVideo() {

    currentFile = null;

    videoInput.value = "";

    selectedFilePanel.hidden = true;

    fileName.textContent = "No file selected";

    fileSize.textContent = "";

    uploadMessage.textContent =
        "No video uploaded yet.";

    uploadMessage.style.color = "";

    processButton.disabled = true;

    processingStatus.textContent =
        "Waiting for video input.";

    progressContainer.hidden = true;

    progressBar.style.width = "0%";

    progressText.textContent = "0%";

    outputPlaceholder.hidden = false;

    outputResult.hidden = true;

    console.log(
        "[CORENEWS] Selected video removed."
    );
}


/* =========================================
   FILE INPUT EVENT
========================================= */

videoInput.addEventListener(
    "change",
    function () {

        const file = videoInput.files[0];

        handleVideoSelection(file);

    }
);


/* =========================================
   REMOVE BUTTON EVENT
========================================= */

removeFileButton.addEventListener(
    "click",
    removeVideo
);


/* =========================================
   DRAG AND DROP
========================================= */

dropZone.addEventListener(
    "dragover",
    function (event) {

        event.preventDefault();

        dropZone.classList.add("dragover");

    }
);


dropZone.addEventListener(
    "dragleave",
    function () {

        dropZone.classList.remove("dragover");

    }
);


dropZone.addEventListener(
    "drop",
    function (event) {

        event.preventDefault();

        dropZone.classList.remove("dragover");

        const file = event.dataTransfer.files[0];

        handleVideoSelection(file);

    }
);


/* =========================================
   GET PROCESSING CONFIGURATION
========================================= */

function getProcessingConfiguration() {

    return {

        file: currentFile,

        resolution: resolutionInput.value,

        frameRate: frameRateInput.value,

        codec: codecInput.value,

        quality: qualityInput.value,

        interpolation: interpolationInput.value,

        audio: audioInput.value

    };

}


/* =========================================
   PROCESS VIDEO BUTTON
========================================= */

processButton.addEventListener(
    "click",
    function () {

        if (!currentFile) {

            processingStatus.textContent =
                "Please select a video first.";

            return;

        }

        const configuration =
            getProcessingConfiguration();


        console.log(
            "================================"
        );

        console.log(
            "[CORENEWS] PROCESSING REQUEST"
        );

        console.log(
            "================================"
        );


        console.log(
            "FILE:",
            configuration.file.name
        );

        console.log(
            "FILE SIZE:",
            formatFileSize(configuration.file.size)
        );

        console.log(
            "RESOLUTION:",
            configuration.resolution
        );

        console.log(
            "FRAME RATE:",
            configuration.frameRate
        );

        console.log(
            "CODEC:",
            configuration.codec
        );

        console.log(
            "QUALITY:",
            configuration.quality
        );

        console.log(
            "INTERPOLATION:",
            configuration.interpolation
        );

        console.log(
            "AUDIO:",
            configuration.audio
        );


        processingStatus.textContent =
            "Configuration prepared. Python backend is not connected yet.";

        console.log(
            "[CORENEWS] Waiting for Python backend connection."
        );

        console.log(
            "No video has been uploaded or processed."
        );

    }
);


/* =========================================
   START APPLICATION
========================================= */

initializeCoreNews();
