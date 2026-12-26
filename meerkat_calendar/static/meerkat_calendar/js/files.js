const fileFilters = {kind: 'all', search: '', order: 'recent'};

function resetFileFilters() {
    Object.assign(fileFilters, {kind: 'all', search: '', order: 'recent'});
}

function setupFiles() {
    const grid = document.querySelector('.files-grid');
    const list = document.getElementById('fileRows');
    if (!list) return resetFileFilters();
    const search = document.getElementById('fileSearch');
    const order = document.getElementById('fileSort');
    const groups = [...grid.querySelectorAll('.file-groups button')];
    const rows = [...list.children].map(element => ({
        element,
        name: element.querySelector('h3').textContent,
        text: element.querySelector('.file-info').textContent.toLowerCase(),
    }));

    function filter() {
        const selected = groups.find(button => button.dataset.kind === fileFilters.kind) || groups[0];
        fileFilters.kind = selected.dataset.kind;
        groups.forEach(button => button.setAttribute('aria-pressed', String(button === selected)));
        document.getElementById('fileHeading').textContent = selected.querySelector('span').textContent;
        const query = fileFilters.search.trim().toLowerCase();
        let count = 0;
        for (const {element, text} of rows) {
            element.hidden = (fileFilters.kind !== 'all' && fileFilters.kind !== element.dataset.kind)
                || !text.includes(query);
            if (!element.hidden) count++;
        }
        document.getElementById('fileCount').textContent = count;
        document.getElementById('fileNotFound').hidden = count !== 0;
        grid.querySelector('.file-columns').hidden = count === 0;
    }

    function sort() {
        fileFilters.order = order.value;
        const collator = new Intl.Collator(document.documentElement.lang, {numeric: true, sensitivity: 'base'});
        rows.sort((a, b) => {
            if (order.value === 'name') return collator.compare(a.name, b.name);
            if (order.value === 'size') return b.element.dataset.size - a.element.dataset.size;
            return a.element.dataset.index - b.element.dataset.index;
        });
        list.append(...rows.map(row => row.element));
    }

    search.value = fileFilters.search;
    order.value = fileFilters.order;
    order.onchange = sort;
    search.oninput = () => {
        fileFilters.search = search.value;
        filter();
    };
    document.getElementById('fileClear').onclick = () => {
        search.value = '';
        search.oninput();
        search.focus();
    };
    document.getElementById('resetFiles').onclick = () => {
        fileFilters.kind = 'all';
        document.getElementById('fileClear').click();
    };
    groups.forEach(button => {
        button.onclick = () => {
            fileFilters.kind = button.dataset.kind;
            filter();
        };
    });
    if (order.value !== 'recent') sort();
    filter();
}

const uploadModal = document.getElementById('uploadModal');
const uploadInput = document.getElementById('file');
const uploadError = document.getElementById('uploadError');
const uploadProgress = document.getElementById('uploadProgress');
const uploadButton = uploadModal.querySelector('.submit-btn');
const uploadStorage = () => document.querySelector('[data-available]');
let transfer = null;
let returnFocus;

function openUploadModal() {
    returnFocus = document.activeElement;
    uploadModal.style.display = 'block';
    updateUpload();
    uploadInput.focus();
}

function closeUploadModal() {
    if (transfer) {
        if (uploadProgress.value === 100) return;
        transfer.abort();
    }
    uploadModal.style.display = 'none';
    uploadInput.form.reset();
    returnFocus?.focus({preventScroll: true});
}

function showUploadError(message, storage) {
    if (storage) {
        uploadStorage().dataset.available = storage.available;
        uploadStorage().dataset.free = storage.free_label;
        updateUpload();
    }
    uploadError.textContent = message;
    uploadError.hidden = !message;
}

function updateUpload() {
    const selected = uploadInput.files[0];
    const {available, free} = uploadStorage().dataset;
    const tooLarge = selected && selected.size > Number(available);
    document.getElementById('uploadName').textContent = selected?.name || gettext('Выберите файл или перетащите сюда');
    document.getElementById('uploadSpace').textContent = gettext('Свободно ') + free;
    uploadButton.disabled = !!tooLarge;
    showUploadError(tooLarge ? gettext('Этот файл не поместится. Выберите файл поменьше или освободите место.') : '');
}

uploadInput.onchange = updateUpload;
uploadInput.form.addEventListener('submit', event => {
    if (uploadInput.files[0]?.size > Number(uploadStorage().dataset.available)) {
        event.preventDefault();
        updateUpload();
    }
});

function sendUpload(url, body) {
    return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open('POST', url);
        xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');
        xhr.upload.onprogress = event => {
            if (!event.lengthComputable) return;
            uploadProgress.value = Math.floor(event.loaded * 100 / event.total);
            uploadButton.textContent = uploadProgress.value === 100 ? gettext('Сохранение…') : uploadProgress.value + '%';
        };
        xhr.onload = () => resolve(new Response(xhr.responseText, {status: xhr.status}));
        xhr.onerror = reject;
        xhr.onabort = () => resolve(null);
        xhr.onloadend = () => {
            transfer = null;
            uploadModal.querySelector('.upload-zone').inert = false;
            document.getElementById('fileDescription').readOnly = false;
            uploadProgress.hidden = true;
            uploadButton.textContent = gettext('Загрузить');
        };
        showUploadError('');
        transfer = xhr;
        uploadModal.querySelector('.upload-zone').inert = true;
        document.getElementById('fileDescription').readOnly = true;
        uploadProgress.value = 0;
        uploadProgress.hidden = false;
        uploadButton.textContent = gettext('Загрузка…');
        xhr.send(body);
    });
}

const fileGrid = document.querySelector('.files-grid');
if (fileGrid) setupFiles();
const dropTarget = fileGrid ? document : uploadModal;
dropTarget.addEventListener('dragover', event => {
    if (!event.dataTransfer.types.includes('Files')) return;
    event.preventDefault();
    if (!transfer && !deleteDialog.open) document.body.classList.add('file-dragging');
});
dropTarget.addEventListener('dragleave', event => {
    if (!event.relatedTarget || !dropTarget.contains(event.relatedTarget)) document.body.classList.remove('file-dragging');
});
dropTarget.addEventListener('drop', event => {
    document.body.classList.remove('file-dragging');
    if (!event.dataTransfer.files.length) return;
    event.preventDefault();
    if (transfer || deleteDialog.open) return;
    if (uploadModal.style.display !== 'block') openUploadModal();
    if (event.dataTransfer.files.length !== 1) {
        showUploadError(gettext('Перетащите один файл за раз.'));
        return;
    }
    uploadInput.files = event.dataTransfer.files;
    updateUpload();
});
