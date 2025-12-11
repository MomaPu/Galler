// Функция для показа уведомлений
function showNotification(message, type = 'info') {
    // Создаем элемент уведомления
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas fa-${type === 'success' ? 'check-circle' : 
                            type === 'error' ? 'exclamation-circle' : 
                            type === 'warning' ? 'exclamation-triangle' : 'info-circle'}"></i>
            <span>${message}</span>
        </div>
        <button class="notification-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    // Добавляем стили
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${type === 'success' ? '#10b981' : 
                     type === 'error' ? '#ef4444' : 
                     type === 'warning' ? '#f59e0b' : '#3b82f6'};
        color: white;
        padding: 15px 20px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        display: flex;
        align-items: center;
        justify-content: space-between;
        min-width: 300px;
        max-width: 400px;
        z-index: 10000;
        animation: slideIn 0.3s ease-out;
    `;
    
    // Добавляем в документ
    document.body.appendChild(notification);
    
    // Удаляем через 5 секунд
    setTimeout(() => {
        if (notification.parentNode) {
            notification.style.animation = 'slideOut 0.3s ease-out';
            setTimeout(() => notification.remove(), 300);
        }
    }, 5000);
}

// Добавляем стили анимации
if (!document.querySelector('#notification-styles')) {
    const style = document.createElement('style');
    style.id = 'notification-styles';
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        @keyframes slideOut {
            from { transform: translateX(0); opacity: 1; }
            to { transform: translateX(100%); opacity: 0; }
        }
        .notification-content {
            display: flex;
            align-items: center;
            gap: 10px;
            flex-grow: 1;
        }
        .notification-close {
            background: none;
            border: none;
            color: white;
            cursor: pointer;
            padding: 0;
            margin-left: 15px;
            opacity: 0.8;
            transition: opacity 0.2s;
        }
        .notification-close:hover {
            opacity: 1;
        }
    `;
    document.head.appendChild(style);
}

// Функция регистрации
async function handleRegistration(formData) {
    console.log('📝 Начинаем регистрацию...');
    
    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            body: formData
        });
        
        console.log('📊 Ответ сервера:', response.status);
        
        if (response.ok) {
            const data = await response.json();
            console.log('✅ Успешная регистрация:', data);
            
            // Сохраняем session_id в cookie
            if (data.session_id) {
                document.cookie = `session_id=${data.session_id}; path=/; max-age=${7*24*60*60}; SameSite=Lax`;
                console.log('🍪 Cookie установлен');
            }
            
            // Сохраняем пользователя в localStorage
            localStorage.setItem('user', JSON.stringify(data.user));
            
            showNotification('🎉 Регистрация успешна! Добро пожаловать!', 'success');
            
            // Перенаправляем на главную
            setTimeout(() => {
                window.location.href = '/';
            }, 1500);
            
        } else {
            const errorData = await response.json();
            console.error('❌ Ошибка регистрации:', errorData);
            showNotification(`❌ ${errorData.detail || 'Ошибка регистрации'}`, 'error');
        }
        
    } catch (error) {
        console.error('❌ Ошибка сети:', error);
        showNotification('❌ Ошибка сети. Проверьте подключение.', 'error');
    }
}

// Функция входа
async function handleLogin(formData) {
    console.log('🔑 Начинаем вход...');
    
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            body: formData
        });
        
        console.log('📊 Ответ сервера:', response.status);
        
        if (response.ok) {
            const data = await response.json();
            console.log('✅ Успешный вход:', data);
            
            // Сохраняем session_id в cookie
            if (data.session_id) {
                document.cookie = `session_id=${data.session_id}; path=/; max-age=${7*24*60*60}; SameSite=Lax`;
                console.log('🍪 Cookie установлен');
            }
            
            // Сохраняем пользователя в localStorage
            localStorage.setItem('user', JSON.stringify(data.user));
            
            showNotification('✅ Вход выполнен! Добро пожаловать обратно!', 'success');
            
            // Перенаправляем на главную
            setTimeout(() => {
                window.location.href = '/';
            }, 1000);
            
        } else {
            const errorData = await response.json();
            console.error('❌ Ошибка входа:', errorData);
            showNotification(`❌ ${errorData.detail || 'Ошибка входа'}`, 'error');
        }
        
    } catch (error) {
        console.error('❌ Ошибка сети:', error);
        showNotification('❌ Ошибка сети. Проверьте подключение.', 'error');
    }
}

// Функция выхода
async function handleLogout() {
    try {
        const response = await fetch('/api/auth/logout', {
            method: 'POST'
        });
        
        // Удаляем cookie
        document.cookie = 'session_id=; path=/; expires=Thu, 01 Jan 1970 00:00:01 GMT;';
        
        // Очищаем localStorage
        localStorage.removeItem('user');
        
        showNotification('👋 Вы вышли из системы', 'info');
        
        // Перенаправляем на главную
        setTimeout(() => {
            window.location.href = '/';
        }, 1000);
        
    } catch (error) {
        console.error('❌ Ошибка выхода:', error);
        // Все равно перенаправляем
        window.location.href = '/';
    }
}

// Проверка авторизации
function checkAuth() {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
}

// Обновление навигации
function updateNavigation() {
    const user = checkAuth();
    const navLinks = document.querySelector('.nav-links');
    
    if (!navLinks) return;
    
    if (user) {
        // Пользователь авторизован
        if (!navLinks.querySelector('.user-menu')) {
            navLinks.innerHTML = `
                <a href="/gallery"><i class="fas fa-images"></i> Галерея</a>
                <div class="user-menu">
                    <a href="/profile" class="user-link">
                        <i class="fas fa-user-circle"></i>
                        <span>${user.full_name}</span>
                    </a>
                    <div class="dropdown-menu">
                        <a href="/profile"><i class="fas fa-user"></i> Профиль</a>
                        <a href="/my-works"><i class="fas fa-images"></i> Мои работы</a>
                        <a href="/upload"><i class="fas fa-upload"></i> Загрузить</a>
                        <hr>
                        <a href="#" id="logoutBtn"><i class="fas fa-sign-out-alt"></i> Выйти</a>
                    </div>
                </div>
            `;
            
            // Добавляем обработчик выхода
            document.getElementById('logoutBtn')?.addEventListener('click', (e) => {
                e.preventDefault();
                handleLogout();
            });
        }
    } else {
        // Пользователь не авторизован
        if (!navLinks.querySelector('a[href="/login"]')) {
            navLinks.innerHTML = `
                <a href="/gallery"><i class="fas fa-images"></i> Галерея</a>
                <a href="/login"><i class="fas fa-sign-in-alt"></i> Вход</a>
                <a href="/register"><i class="fas fa-user-plus"></i> Регистрация</a>
            `;
        }
    }
}

// Инициализация форм на странице
function initAuthForms() {
    // Форма регистрации
    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
        console.log('📝 Форма регистрации найдена');
        registerForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            console.log('📝 Отправка формы регистрации...');
            
            // Получаем данные формы
            const formData = new FormData(this);
            
            // Проверяем пароли
            const password = formData.get('password');
            const confirmPassword = formData.get('confirmPassword');
            
            if (password !== confirmPassword) {
                showNotification('❌ Пароли не совпадают', 'error');
                return;
            }
            
            // Проверяем email
            const email = formData.get('email');
            if (!email || !email.includes('@')) {
                showNotification('❌ Введите корректный email', 'error');
                return;
            }
            
            // Удаляем confirmPassword из formData
            formData.delete('confirmPassword');
            
            // Показываем индикатор загрузки
            const submitBtn = this.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Регистрация...';
            submitBtn.disabled = true;
            
            // Отправляем данные
            await handleRegistration(formData);
            
            // Восстанавливаем кнопку
            submitBtn.innerHTML = originalText;
            submitBtn.disabled = false;
        });
    }
    
    // Форма входа
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        console.log('🔑 Форма входа найдена');
        loginForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            console.log('🔑 Отправка формы входа...');
            
            // Получаем данные формы
            const formData = new FormData(this);
            
            // Проверяем email
            const email = formData.get('email');
            if (!email || !email.includes('@')) {
                showNotification('❌ Введите корректный email', 'error');
                return;
            }
            
            // Показываем индикатор загрузки
            const submitBtn = this.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Вход...';
            submitBtn.disabled = true;
            
            // Отправляем данные
            await handleLogin(formData);
            
            // Восстанавливаем кнопку
            submitBtn.innerHTML = originalText;
            submitBtn.disabled = false;
        });
    }
    
    // Быстрое заполнение (демо аккаунты)
    const quickFillBtns = document.querySelectorAll('.quick-fill-btn');
    quickFillBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const type = this.dataset.type; // student или teacher
            const form = document.getElementById('loginForm');
            
            if (form) {
                if (type === 'student') {
                    form.querySelector('input[name="email"]').value = 'student@example.com';
                    form.querySelector('input[name="password"]').value = 'password123';
                    showNotification('👨‍🎓 Данные студента заполнены', 'info');
                } else if (type === 'teacher') {
                    form.querySelector('input[name="email"]').value = 'teacher@example.com';
                    form.querySelector('input[name="password"]').value = 'password123';
                    showNotification('👩‍🏫 Данные преподавателя заполнены', 'info');
                }
            }
        });
    });
    
    // Быстрая регистрация
    const quickRegisterBtns = document.querySelectorAll('.quick-register-btn');
    quickRegisterBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const type = this.dataset.type;
            const form = document.getElementById('registerForm');
            
            if (form) {
                // Генерируем уникальный email
                const timestamp = Date.now();
                const randomNum = Math.floor(Math.random() * 1000);
                
                if (type === 'student') {
                    form.querySelector('input[name="full_name"]').value = 'Новый Студент';
                    form.querySelector('input[name="email"]').value = `student${timestamp}@example.com`;
                    form.querySelector('input[name="password"]').value = 'password123';
                    form.querySelector('input[name="confirmPassword"]').value = 'password123';
                    showNotification('👨‍🎓 Данные для регистрации студента заполнены', 'info');
                } else if (type === 'teacher') {
                    // Все новые пользователи - студенты
                    showNotification('⚠️ Регистрация доступна только для студентов', 'warning');
                }
            }
        });
    });
}

// Запуск при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Загружаем auth.js');
    updateNavigation();
    initAuthForms();
    
    // Проверяем авторизацию каждые 5 минут
    setInterval(updateNavigation, 300000);
});