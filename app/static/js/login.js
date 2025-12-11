// Обработка формы входа
const loginForm = document.getElementById('loginForm');
if (loginForm) {
    loginForm.addEventListener('submit', async function(e) {
        e.preventDefault();

        const email = document.getElementById('email').value;
        const password = document.getElementById('password').value;

        try {
            // Создаем FormData
            const formData = new FormData();
            formData.append('email', email);
            formData.append('password', password);

            const response = await fetch('/api/auth/login', {
                method: 'POST',
                body: formData  // Используем FormData
            });

            let data;
            try {
                data = await response.json();
            } catch (jsonError) {
                console.error('JSON parse error:', jsonError);
                showNotification('Ошибка обработки ответа сервера', 'error');
                return;
            }

            if (response.ok) {
                showNotification('Вход выполнен!', 'success');
                // Сохраняем пользователя в localStorage
                localStorage.setItem('user', JSON.stringify(data.data.user));
                localStorage.setItem('token', data.data.token || 'demo-token');

                setTimeout(() => {
                    window.location.href = '/';
                }, 1000);
            } else {
                showNotification(data.detail || 'Ошибка входа', 'error');
            }
        } catch (error) {
            console.error('Login error:', error);
            showNotification('Ошибка сети: ' + error.message, 'error');
        }
    });
}