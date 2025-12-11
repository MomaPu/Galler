// Простой API клиент для работы с бэкендом
class ApiClient {
    constructor(baseUrl = '') {
        this.baseUrl = baseUrl;
    }

    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;

        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        const config = {
            ...options,
            headers,
            credentials: 'include', // Для передачи cookies
        };

        try {
            const response = await fetch(url, config);

            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: 'Ошибка сервера' }));
                throw new Error(error.detail || 'Ошибка сети');
            }

            return await response.json();
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    // Получение данных профиля
    async getProfile() {
        return this.request('/api/user/profile');
    }

    // Получение работ пользователя
    async getUserArtworks() {
        return this.request('/api/user/artworks');
    }

    // Обновление профиля
    async updateProfile(data) {
        return this.request('/api/user/profile', {
            method: 'PUT',
            body: JSON.stringify(data),
        });
    }

    // Удаление работы
    async deleteArtwork(id) {
        return this.request(`/api/artworks/${id}`, {
            method: 'DELETE',
        });
    }
}

export const api = new ApiClient('http://localhost:8001');