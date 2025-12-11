document.addEventListener('DOMContentLoaded', function() {
    const fileDropArea = document.getElementById('fileDropArea');
    const fileInput = document.getElementById('fileInput');
    const filePreview = document.getElementById('filePreview');
    const previewImage = document.getElementById('previewImage');
    const fileName = document.getElementById('fileName');
    const fileSize = document.getElementById('fileSize');
    const uploadForm = document.getElementById('uploadForm');

    let selectedFile = null;

    // Обработка drag and drop
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        fileDropArea.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        fileDropArea.addEventListener(eventName, highlight, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        fileDropArea.addEventListener(eventName, unhighlight, false);
    });

    function highlight() {
        fileDropArea.classList.add('dragover');
    }

    function unhighlight() {
        fileDropArea.classList.remove('dragover');
    }

    // Обработка drop
    fileDropArea.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;

        if (files.length > 0) {
            handleFile(files[0]);
        }
    }

    // Обработка выбора файла
    fileInput.addEventListener('change', function() {
        if (this.files.length > 0) {
            handleFile(this.files[0]);
        }
    });

    // Обработка файла
    function handleFile(file) {
        // Проверка типа файла
        const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        if (!validTypes.includes(file.type)) {
            showNotification('Неподдерживаемый формат файла', 'error');
            return;
        }

        // Проверка размера (10MB)
        if (file.size > 10 * 1024 * 1024) {
            showNotification('Файл слишком большой (макс. 10MB)', 'error');
            return;
        }

        selectedFile = file;

        // Показываем превью
        const reader = new FileReader();
        reader.onload = function(e) {
            previewImage.src = e.target.result;
            filePreview.style.display = 'block';
        };
        reader.readAsDataURL(file);

        // Показываем информацию о файле
        fileName.textContent = file.name;
        fileSize.textContent = formatFileSize(file.size);
    }

    // Очистка файла
    window.clearFile = function() {
        selectedFile = null;
        fileInput.value = '';
        filePreview.style.display = 'none';
        previewImage.src = '';
    };

    // Отправка формы
    if (uploadForm) {
        uploadForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            if (!selectedFile) {
                showNotification('Выберите файл', 'error');
                return;
            }

            const title = document.getElementById('title').value;
            const description = document.getElementById('description').value;
            const studentId = document.getElementById('studentId').value;

            if (!title || !studentId) {
                showNotification('Заполните все обязательные поля', 'error');
                return;
            }

            // Показываем прогресс
            const uploadProgress = document.getElementById('uploadProgress');
            const progressFill = document.getElementById('progressFill');
            const progressText = document.getElementById('progressText');
            const submitBtn = document.getElementById('submitBtn');

            uploadProgress.style.display = 'block';
            submitBtn.disabled = true;

            // Создаем FormData
            const formData = new FormData();
            formData.append('file', selectedFile);
            formData.append('title', title);
            formData.append('description', description);
            formData.append('student_id', studentId);

            try {
                const response = await fetch('/api/upload', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (response.ok) {
                    showNotification('Работа успешно загружена!', 'success');
                    setTimeout(() => {
                        window.location.href = '/gallery';
                    }, 2000);
                } else {
                    showNotification(data.detail || 'Ошибка загрузки', 'error');
                    uploadProgress.style.display = 'none';
                    submitBtn.disabled = false;
                }
            } catch (error) {
                showNotification('Ошибка сети', 'error');
                console.error('Upload error:', error);
                uploadProgress.style.display = 'none';
                submitBtn.disabled = false;
            }
        });
    }

    // Форматирование размера файла
    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    // Используем ту же функцию showNotification из auth.js
    if (typeof showNotification === 'undefined') {
        window.showNotification = function(message, type = 'info') {
            alert(`${type.toUpperCase()}: ${message}`);
        };
    }
});