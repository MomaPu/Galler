import React, { useState, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { api } from './api.js';

// Основной компонент приложения
function App() {
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [user, setUser] = useState(null);
    const [artworks, setArtworks] = useState([]);

    useEffect(() => {
        loadData();
    }, []);

    const loadData = async () => {
        try {
            setLoading(true);
            setError(null);

            // Получаем данные профиля и работ
            const [profileData, artworksData] = await Promise.all([
                api.getProfile().catch(() => ({ user: null })),
                api.getUserArtworks().catch(() => ({ artworks: [] }))
            ]);

            setUser(profileData.user);
            setArtworks(artworksData.artworks || []);
        } catch (err) {
            setError(err.message || 'Ошибка загрузки данных');
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    const handleDeleteArtwork = async (id) => {
        if (!confirm('Вы уверены, что хотите удалить эту работу?')) return;

        try {
            await api.deleteArtwork(id);
            setArtworks(artworks.filter(art => art.id !== id));
            alert('Работа успешно удалена!');
        } catch (err) {
            alert('Ошибка при удалении работы');
            console.error(err);
        }
    };

    if (loading) {
        return (
            <div className="loading">
                <h2>Загрузка профиля...</h2>
                <div className="spinner"></div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="error">
                <h2>Ошибка!</h2>
                <p>{error}</p>
                <a href="/" className="back-link">← Вернуться на главную</a>
            </div>
        );
    }

    if (!user) {
        return (
            <div className="error">
                <h2>Пользователь не найден</h2>
                <p>Пожалуйста, войдите в систему</p>
                <a href="/login" className="back-link">Войти в систему</a>
            </div>
        );
    }

    return (
        <ProfilePage
            user={user}
            artworks={artworks}
            onDeleteArtwork={handleDeleteArtwork}
        />
    );
}

// Компонент страницы профиля
function ProfilePage({ user, artworks, onDeleteArtwork }) {
    const [isEditing, setIsEditing] = useState(false);
    const [editData, setEditData] = useState({ ...user });

    const handleSave = async () => {
        try {
            await api.updateProfile(editData);
            setIsEditing(false);
            alert('Профиль успешно обновлен!');
            window.location.reload();
        } catch (err) {
            alert('Ошибка при обновлении профиля');
            console.error(err);
        }
    };

    const getRoleColor = (role) => {
        switch(role) {
            case 'student': return '#4f46e5';
            case 'teacher': return '#10b981';
            case 'admin': return '#ef4444';
            default: return '#6b7280';
        }
    };

    return (
        <div className="profile-container">
            <header className="profile-header">
                <a href="/" className="back-button">← На главную</a>
                <h1>Мой профиль</h1>
            </header>

            <div className="profile-content">
                {/* Левая колонка - информация о пользователе */}
                <div className="profile-sidebar">
                    <div className="user-card">
                        <div className="user-avatar">
                            <div className="avatar-circle">
                                {user.full_name.charAt(0)}
                            </div>
                        </div>

                        <div className="user-info">
                            {isEditing ? (
                                <>
                                    <input
                                        type="text"
                                        value={editData.full_name}
                                        onChange={(e) => setEditData({...editData, full_name: e.target.value})}
                                        className="edit-input"
                                        placeholder="Полное имя"
                                    />
                                    <input
                                        type="email"
                                        value={editData.email}
                                        onChange={(e) => setEditData({...editData, email: e.target.value})}
                                        className="edit-input"
                                        placeholder="Email"
                                    />
                                    <div className="edit-buttons">
                                        <button onClick={handleSave} className="btn btn-save">Сохранить</button>
                                        <button onClick={() => setIsEditing(false)} className="btn btn-cancel">Отмена</button>
                                    </div>
                                </>
                            ) : (
                                <>
                                    <h2>{user.full_name}</h2>
                                    <p className="user-email">{user.email}</p>
                                    <span
                                        className="user-role"
                                        style={{ backgroundColor: getRoleColor(user.role) }}
                                    >
                                        {user.role === 'student' ? '👨‍🎓 Студент' :
                                         user.role === 'teacher' ? '👨‍🏫 Преподаватель' :
                                         '👑 Администратор'}
                                    </span>
                                    <p className="user-joined">
                                        Зарегистрирован: {new Date(user.created_at).toLocaleDateString('ru-RU')}
                                    </p>
                                    <button
                                        onClick={() => setIsEditing(true)}
                                        className="btn btn-edit"
                                    >
                                        Редактировать профиль
                                    </button>
                                </>
                            )}
                        </div>
                    </div>

                    <div className="stats-card">
                        <h3>📊 Статистика</h3>
                        <div className="stats-grid">
                            <div className="stat-item">
                                <div className="stat-number">{artworks.length}</div>
                                <div className="stat-label">Работ</div>
                            </div>
                            <div className="stat-item">
                                <div className="stat-number">
                                    {artworks.filter(a => a.status === 'approved').length}
                                </div>
                                <div className="stat-label">Одобрено</div>
                            </div>
                            <div className="stat-item">
                                <div className="stat-number">
                                    {artworks.reduce((sum, a) => sum + a.likes, 0)}
                                </div>
                                <div className="stat-label">Лайков</div>
                            </div>
                            <div className="stat-item">
                                <div className="stat-number">
                                    {artworks.reduce((sum, a) => sum + a.views, 0)}
                                </div>
                                <div className="stat-label">Просмотров</div>
                            </div>
                        </div>
                    </div>

                    <div className="actions-card">
                        <h3>⚡ Быстрые действия</h3>
                        <div className="actions-grid">
                            <a href="/upload" className="action-btn action-primary">
                                <span>➕</span>
                                <span>Загрузить работу</span>
                            </a>
                            <a href="/gallery" className="action-btn action-secondary">
                                <span>🎨</span>
                                <span>Посмотреть галерею</span>
                            </a>
                            <a href="/my-works" className="action-btn action-secondary">
                                <span>📁</span>
                                <span>Мои работы</span>
                            </a>
                            <a href="/logout" className="action-btn action-danger">
                                <span>🚪</span>
                                <span>Выйти</span>
                            </a>
                        </div>
                    </div>
                </div>

                {/* Правая колонка - работы пользователя */}
                <div className="profile-main">
                    <div className="works-header">
                        <h2>🎨 Мои работы ({artworks.length})</h2>
                        <a href="/upload" className="btn btn-primary">
                            + Добавить работу
                        </a>
                    </div>

                    {artworks.length === 0 ? (
                        <div className="empty-works">
                            <div className="empty-icon">🎨</div>
                            <h3>У вас пока нет работ</h3>
                            <p>Загрузите свою первую работу и поделитесь творчеством!</p>
                            <a href="/upload" className="btn btn-primary">Загрузить первую работу</a>
                        </div>
                    ) : (
                        <div className="works-grid">
                            {artworks.map(artwork => (
                                <div key={artwork.id} className="artwork-card">
                                    <div className="artwork-image">
                                        <img
                                            src={artwork.image_url}
                                            alt={artwork.title}
                                            onError={(e) => e.target.src = 'https://via.placeholder.com/300x200?text=Изображение+не+загружено'}
                                        />
                                        <div className="artwork-overlay">
                                            <a
                                                href={artwork.image_url}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                className="overlay-btn view-btn"
                                            >
                                                👁️
                                            </a>
                                            <button
                                                onClick={() => onDeleteArtwork(artwork.id)}
                                                className="overlay-btn delete-btn"
                                            >
                                                🗑️
                                            </button>
                                        </div>
                                    </div>
                                    <div className="artwork-info">
                                        <h4>{artwork.title}</h4>
                                        <p className="artwork-description">
                                            {artwork.description || 'Без описания'}
                                        </p>
                                        <div className="artwork-meta">
                                            <span className={`status status-${artwork.status}`}>
                                                {artwork.status === 'pending' && '⏳ На рассмотрении'}
                                                {artwork.status === 'approved' && '✅ Одобрено'}
                                                {artwork.status === 'rejected' && '❌ Отклонено'}
                                            </span>
                                            <span className="date">
                                                📅 {new Date(artwork.created_at).toLocaleDateString('ru-RU')}
                                            </span>
                                        </div>
                                        <div className="artwork-stats">
                                            <span className="stat">
                                                ❤️ {artwork.likes}
                                            </span>
                                            <span className="stat">
                                                👁️ {artwork.views}
                                            </span>
                                            <span className="stat">
                                                📦 {(artwork.file_size / 1024 / 1024).toFixed(1)} MB
                                            </span>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            </div>

            {/* CSS стили встроенные прямо в компонент */}
            <style>{`
                .profile-container {
                    background: white;
                    border-radius: 20px;
                    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                    overflow: hidden;
                }

                .profile-header {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px 40px;
                    position: relative;
                }

                .back-button {
                    color: white;
                    text-decoration: none;
                    font-weight: 600;
                    opacity: 0.9;
                    position: absolute;
                    top: 30px;
                    left: 40px;
                }

                .back-button:hover {
                    opacity: 1;
                }

                .profile-header h1 {
                    text-align: center;
                    font-size: 2.5rem;
                    margin: 0;
                    text-shadow: 0 2px 4px rgba(0,0,0,0.2);
                }

                .profile-content {
                    display: grid;
                    grid-template-columns: 350px 1fr;
                    gap: 30px;
                    padding: 30px;
                }

                /* Стили для левой колонки */
                .user-card {
                    background: white;
                    border-radius: 15px;
                    padding: 25px;
                    box-shadow: 0 5px 20px rgba(0,0,0,0.1);
                    text-align: center;
                }

                .avatar-circle {
                    width: 120px;
                    height: 120px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 3rem;
                    color: white;
                    font-weight: bold;
                    margin: 0 auto 20px;
                    border: 5px solid white;
                    box-shadow: 0 5px 15px rgba(0,0,0,0.2);
                }

                .user-info h2 {
                    margin: 0 0 10px;
                    color: #333;
                }

                .user-email {
                    color: #666;
                    margin-bottom: 15px;
                    font-size: 0.95rem;
                }

                .user-role {
                    display: inline-block;
                    padding: 5px 15px;
                    border-radius: 20px;
                    color: white;
                    font-size: 0.85rem;
                    font-weight: 600;
                    margin-bottom: 15px;
                }

                .user-joined {
                    color: #888;
                    font-size: 0.9rem;
                    margin-bottom: 20px;
                }

                .btn {
                    padding: 10px 20px;
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    cursor: pointer;
                    transition: all 0.3s;
                    display: inline-block;
                    text-decoration: none;
                    text-align: center;
                }

                .btn-edit {
                    background: #667eea;
                    color: white;
                    width: 100%;
                }

                .btn-edit:hover {
                    background: #5a67d8;
                    transform: translateY(-2px);
                }

                .btn-primary {
                    background: #667eea;
                    color: white;
                }

                .btn-primary:hover {
                    background: #5a67d8;
                }

                .edit-input {
                    width: 100%;
                    padding: 10px;
                    margin-bottom: 10px;
                    border: 2px solid #e5e7eb;
                    border-radius: 6px;
                    font-size: 1rem;
                }

                .edit-buttons {
                    display: flex;
                    gap: 10px;
                    margin-top: 15px;
                }

                .btn-save {
                    background: #10b981;
                    color: white;
                    flex: 1;
                }

                .btn-cancel {
                    background: #ef4444;
                    color: white;
                    flex: 1;
                }

                /* Статистика */
                .stats-card, .actions-card {
                    background: white;
                    border-radius: 15px;
                    padding: 25px;
                    margin-top: 20px;
                    box-shadow: 0 5px 20px rgba(0,0,0,0.1);
                }

                .stats-card h3, .actions-card h3 {
                    margin-top: 0;
                    color: #333;
                    margin-bottom: 20px;
                }

                .stats-grid {
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 15px;
                }

                .stat-item {
                    text-align: center;
                    padding: 15px;
                    background: #f8fafc;
                    border-radius: 10px;
                }

                .stat-number {
                    font-size: 1.8rem;
                    font-weight: 800;
                    color: #667eea;
                }

                .stat-label {
                    font-size: 0.9rem;
                    color: #666;
                    margin-top: 5px;
                }

                /* Быстрые действия */
                .actions-grid {
                    display: grid;
                    grid-template-columns: 1fr;
                    gap: 10px;
                }

                .action-btn {
                    display: flex;
                    align-items: center;
                    gap: 10px;
                    padding: 15px;
                    border-radius: 10px;
                    text-decoration: none;
                    color: white;
                    font-weight: 600;
                    transition: all 0.3s;
                }

                .action-primary {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }

                .action-secondary {
                    background: #4b5563;
                }

                .action-danger {
                    background: #ef4444;
                }

                .action-btn:hover {
                    transform: translateY(-2px);
                    box-shadow: 0 5px 15px rgba(0,0,0,0.2);
                }

                /* Правая колонка - работы */
                .works-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 30px;
                }

                .works-header h2 {
                    margin: 0;
                    color: #333;
                }

                .empty-works {
                    text-align: center;
                    padding: 60px 20px;
                    background: #f8fafc;
                    border-radius: 15px;
                    border: 2px dashed #cbd5e1;
                }

                .empty-icon {
                    font-size: 4rem;
                    margin-bottom: 20px;
                }

                .empty-works h3 {
                    margin: 0 0 10px;
                    color: #333;
                }

                .empty-works p {
                    color: #666;
                    margin-bottom: 30px;
                }

                /* Сетка работ */
                .works-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                    gap: 25px;
                }

                .artwork-card {
                    background: white;
                    border-radius: 15px;
                    overflow: hidden;
                    box-shadow: 0 5px 20px rgba(0,0,0,0.1);
                    transition: all 0.3s;
                }

                .artwork-card:hover {
                    transform: translateY(-5px);
                    box-shadow: 0 15px 30px rgba(0,0,0,0.2);
                }

                .artwork-image {
                    position: relative;
                    height: 200px;
                    overflow: hidden;
                }

                .artwork-image img {
                    width: 100%;
                    height: 100%;
                    object-fit: cover;
                }

                .artwork-overlay {
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background: rgba(0,0,0,0.5);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    gap: 10px;
                    opacity: 0;
                    transition: opacity 0.3s;
                }

                .artwork-card:hover .artwork-overlay {
                    opacity: 1;
                }

                .overlay-btn {
                    width: 40px;
                    height: 40px;
                    border: none;
                    border-radius: 50%;
                    font-size: 1.2rem;
                    cursor: pointer;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    transition: all 0.3s;
                }

                .view-btn {
                    background: #10b981;
                    color: white;
                }

                .delete-btn {
                    background: #ef4444;
                    color: white;
                }

                .overlay-btn:hover {
                    transform: scale(1.1);
                }

                .artwork-info {
                    padding: 20px;
                }

                .artwork-info h4 {
                    margin: 0 0 10px;
                    color: #333;
                    font-size: 1.1rem;
                }

                .artwork-description {
                    color: #666;
                    font-size: 0.9rem;
                    line-height: 1.5;
                    margin-bottom: 15px;
                    height: 40px;
                    overflow: hidden;
                }

                .artwork-meta {
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 10px;
                }

                .status {
                    padding: 3px 10px;
                    border-radius: 12px;
                    font-size: 0.8rem;
                    font-weight: 600;
                }

                .status-pending {
                    background: #fef3c7;
                    color: #92400e;
                }

                .status-approved {
                    background: #d1fae5;
                    color: #065f46;
                }

                .status-rejected {
                    background: #fee2e2;
                    color: #991b1b;
                }

                .date {
                    color: #666;
                    font-size: 0.85rem;
                }

                .artwork-stats {
                    display: flex;
                    gap: 15px;
                }

                .stat {
                    display: flex;
                    align-items: center;
                    gap: 5px;
                    color: #666;
                    font-size: 0.9rem;
                }

                /* Адаптивность */
                @media (max-width: 1024px) {
                    .profile-content {
                        grid-template-columns: 1fr;
                    }
                }

                @media (max-width: 768px) {
                    .profile-header {
                        padding: 20px;
                    }

                    .profile-header h1 {
                        font-size: 2rem;
                    }

                    .profile-content {
                        padding: 20px;
                    }

                    .works-grid {
                        grid-template-columns: 1fr;
                    }
                }
            `}</style>
        </div>
    );
}

// Рендерим приложение
const container = document.getElementById('root');
const root = createRoot(container);
root.render(<App />);