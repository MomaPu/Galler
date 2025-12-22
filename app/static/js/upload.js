document.addEventListener('DOMContentLoaded', function() {
    console.log('Upload script loaded');

    // Элементы
    const form = document.getElementById('uploadForm');
    const fileInput = document.getElementById('fileInput');
    const filePreview = document.getElementById('filePreview');
    const previewImage = document.getElementById('previewImage');
    const fileName = document.getElementById('fileName');
    const fileSize = document.getElementById('fileSize');
    const fileDropArea = document.getElementById('fileDropArea');

    console.log('Elements:', {
        form: !!form,
        fileInput: !!fileInput,
        filePreview: !!filePreview,
        previewImage: !!previewImage,
        fileName: !!fileName,
        fileSize: !!fileSize,
        fileDropArea: !!fileDropArea
    });

    if (!form) {
        console.error('Form not found');
        return;
    }

    let selectedFile = null;

    // Показ превью
    function showPreview(file) {
        if (!previewImage || !filePreview || !fileName || !fileSize) {
            console.error('Preview elements not found');
            return;
        }

        const reader = new FileReader();
        reader.onload = function(e) {
            previewImage.src = e.target.result;
            filePreview.style.display = 'block';
        };
        reader.readAsDataURL(file);

        fileName.textContent = file.name;
        fileSize.textContent = formatFileSize(file.size);
    }

    // Обработка выбора файла
    if (fileInput) {
        fileInput.addEventListener('change', function() {
            if (this.files.length > 0) {
                selectedFile = this.files[0];
                showPreview(selectedFile);
            }
        });
    }

    // Drag and drop
    if (fileDropArea) {
        fileDropArea.addEventListener('dragover', function(e) {
            e.preventDefault();
            fileDropArea.classList.add('dragover');
        });

        fileDropArea.addEventListener('dragleave', function() {
            fileDropArea.classList.remove('dragover');
        });

        fileDropArea.addEventListener('drop', function(e) {
            e.preventDefault();
            fileDropArea.classList.remove('dragover');

            if (e.dataTransfer.files.length > 0) {
                const file = e.dataTransfer.files[0];
                selectedFile = file;
                if (fileInput) fileInput.files = e.dataTransfer.files;
                showPreview(file);
            }
        });
    }

    // Очистка файла
    window.clearFile = function() {
        selectedFile = null;
        if (fileInput) fileInput.value = '';
        if (filePreview) filePreview.style.display = 'none';
        if (previewImage) previewImage.src = '';
        if (fileName) fileName.textContent = '';
        if (fileSize) fileSize.textContent = '';
    };

    // Отправка формы
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        console.log('Form submit started');

        if (!selectedFile) {
            alert('Выберите файл');
            return;
        }

        const titleElem = document.getElementById('title');
        if (!titleElem) {
            alert('Поле "Название" не найдено');
            return;
        }

        const title = titleElem.value.trim();
        if (!title) {
            alert('Введите название работы');
            return;
        }

        const descriptionElem = document.getElementById('description');
        const description = descriptionElem ? descriptionElem.value.trim() : '';

        console.log('Submitting:', { title, description, file: selectedFile.name });

        // Показываем прогресс
        const uploadProgress = document.getElementById('uploadProgress');
        const progressFill = document.getElementById('progressFill');
        const progressPercent = document.getElementById('progressPercent');
        const progressText = document.getElementById('progressText');
        const submitBtn = document.getElementById('submitBtn');

        if (uploadProgress) uploadProgress.style.display = 'block';
        if (submitBtn) submitBtn.disabled = true;
        if (progressText) progressText.textContent = 'Начинаю загрузку...';

        // Анимация прогресса
        let progress = 0;
        let progressInterval = null;

        if (progressFill && progressPercent) {
            progressInterval = setInterval(() => {
                progress += 5;
                if (progress > 90) progress = 90;
                progressFill.style.width = progress + '%';
                progressPercent.textContent = progress + '%';
            }, 200);
        }

        try {
            // Отправляем данные
            const formData = new FormData();
            formData.append('file', selectedFile);
            formData.append('title', title);
            formData.append('description', description);

            console.log('Sending to /api/upload...');
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            if (progressInterval) clearInterval(progressInterval);

            if (progressFill) progressFill.style.width = '100%';
            if (progressPercent) progressPercent.textContent = '100%';

            console.log('Response status:', response.status);

            if (response.ok) {
                const data = await response.json();
                console.log('Success:', data);

                if (progressText) progressText.textContent = 'Загрузка завершена!';

                setTimeout(() => {
                    alert('Работа успешно загружена и отправлена на модерацию!');
                    window.location.href = '/profile';
                }, 1000);
            } else {
                const error = await response.json();
                console.error('Error:', error);

                if (progressText) {
                    progressText.textContent = 'Ошибка: ' + (error.detail || 'Неизвестная ошибка');
                }

                if (progressFill) {
                    progressFill.style.backgroundColor = '#dc3545';
                }

                setTimeout(() => {
                    if (uploadProgress) uploadProgress.style.display = 'none';
                    if (submitBtn) submitBtn.disabled = false;
                }, 3000);

                alert('Ошибка: ' + (error.detail || 'Неизвестная ошибка'));
            }

        } catch (error) {
            console.error('Catch error:', error);

            if (progressInterval) clearInterval(progressInterval);

            if (progressText) progressText.textContent = 'Ошибка сети';
            if (progressFill) progressFill.style.backgroundColor = '#dc3545';

            setTimeout(() => {
                if (uploadProgress) uploadProgress.style.display = 'none';
                if (submitBtn) submitBtn.disabled = false;
            }, 3000);

            alert('Ошибка сети: ' + error.message);
        }
    });

    // Вспомогательная функция
    function formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
});