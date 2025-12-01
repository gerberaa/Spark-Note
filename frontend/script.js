// Ініціалізація Telegram Web App
let tg = window.Telegram.WebApp;

// Розгортаємо Web App на весь екран
tg.expand();

// Налаштування теми згідно з Telegram WebApp
function applyTelegramTheme() {
    const tp = tg.themeParams || {};
    const cs = tg.colorScheme || 'light';

    const root = document.documentElement;
    // Базові кольори з Telegram themeParams
    const bgColor = tp.bg_color || (cs === 'dark' ? '#0f0f10' : '#ffffff');
    const textColor = tp.text_color || (cs === 'dark' ? '#ffffff' : '#000000');
    const hintColor = tp.hint_color || (cs === 'dark' ? '#8696a0' : '#6b7280');
    const linkColor = tp.link_color || '#3390ec';
    const buttonColor = tp.button_color || '#3390ec';
    const buttonTextColor = tp.button_text_color || '#ffffff';
    const secondaryBg = tp.secondary_bg_color || (cs === 'dark' ? '#151617' : '#f5f6f7');

    root.style.setProperty('--tg-bg', bgColor);
    root.style.setProperty('--tg-bg-secondary', secondaryBg);
    root.style.setProperty('--tg-text', textColor);
    root.style.setProperty('--tg-hint', hintColor);
    root.style.setProperty('--tg-link', linkColor);
    root.style.setProperty('--tg-button', buttonColor);
    root.style.setProperty('--tg-button-text', buttonTextColor);

    // Підлаштуємо існуючі змінні під Telegram
    root.style.setProperty('--bg-primary', bgColor);
    root.style.setProperty('--bg-secondary', secondaryBg);
    root.style.setProperty('--text-primary', textColor);
    root.style.setProperty('--text-secondary', hintColor);
    root.style.setProperty('--accent', buttonColor);
    root.style.setProperty('--accent-dark', buttonColor);
    root.style.setProperty('--border', cs === 'dark' ? '#202123' : '#e5e7eb');
    root.style.setProperty('--border-dark', cs === 'dark' ? '#2a2b2d' : '#d1d5db');

    // Only call setHeaderColor/setBackgroundColor if supported
    if (typeof tg.setHeaderColor === 'function' && tg.isVersionAtLeast && tg.isVersionAtLeast('6.1')) {
        tg.setHeaderColor(bgColor);
    }
    if (typeof tg.setBackgroundColor === 'function' && tg.isVersionAtLeast && tg.isVersionAtLeast('6.1')) {
        tg.setBackgroundColor(bgColor);
    }

    document.body.dataset.theme = cs;
}

// Змінні
let notes = [];
let currentNoteId = null;
let isEditMode = false;

// Функції для керування видимістю кнопки додавання
function showAddButton() {
    const addBtn = document.getElementById('add-note-btn');
    if (addBtn) {
        addBtn.style.display = 'flex';
    }
}

function hideAddButton() {
    const addBtn = document.getElementById('add-note-btn');
    if (addBtn) {
        addBtn.style.display = 'none';
    }
}

// Кольори для аватарок
const availableColors = [
    'purple', 'blue', 'red', 'green', 'yellow', 'pink',
    'indigo', 'orange', 'teal', 'rose', 'cyan', 'gray'
];

// Змінна для зберігання обраного кольору
let selectedColor = 'purple'; // За замовчуванням

// Функції для роботи з кольорами
function initColorPicker() {
    const colorOptions = document.querySelectorAll('.color-option');
    colorOptions.forEach(option => {
        option.addEventListener('click', () => {
            // Знімаємо виділення з усіх опцій
            colorOptions.forEach(opt => opt.classList.remove('selected'));
            // Додаємо виділення до обраної
            option.classList.add('selected');
            selectedColor = option.dataset.color;
        });
    });
    
    // За замовчуванням вибираємо фіолетовий
    document.querySelector('.color-option[data-color="purple"]')?.classList.add('selected');
}

function getRandomColor() {
    return availableColors[Math.floor(Math.random() * availableColors.length)];
}

function setSelectedColor(color) {
    selectedColor = color;
    const colorOptions = document.querySelectorAll('.color-option');
    colorOptions.forEach(opt => opt.classList.remove('selected'));
    const targetOption = document.querySelector(`.color-option[data-color="${color}"]`);
    if (targetOption) {
        targetOption.classList.add('selected');
    }
}

// Функції для форматування тексту
function initTextFormatting() {
    const formatButtons = document.querySelectorAll('.format-btn');
    const textarea = document.getElementById('note-content');
    
    if (!textarea) return;
    
    formatButtons.forEach(button => {
        button.addEventListener('click', () => {
            const format = button.dataset.format;
            applyFormat(textarea, format);
            button.classList.toggle('active');
            setTimeout(() => button.classList.remove('active'), 200);
        });
    });
    
    // Гарячі клавіші
    textarea.addEventListener('keydown', (e) => {
        if (e.ctrlKey || e.metaKey) {
            let format = null;
            
            switch (e.key.toLowerCase()) {
                case 'b':
                    format = 'bold';
                    break;
                case 'i':
                    format = 'italic';
                    break;
                case 'u':
                    format = 'underline';
                    break;
            }
            
            if (e.shiftKey) {
                switch (e.key.toLowerCase()) {
                    case 'x':
                        format = 'strikethrough';
                        break;
                    case '.':
                        format = 'quote';
                        break;
                    case 'm':
                        format = 'code';
                        break;
                    case 'p':
                        format = 'spoiler';
                        break;
                }
            }
            
            if (format) {
                e.preventDefault();
                applyFormat(textarea, format);
                
                // Візуальний фідбек
                const button = document.querySelector(`[data-format="${format}"]`);
                if (button) {
                    button.classList.add('active');
                    setTimeout(() => button.classList.remove('active'), 200);
                }
            }
        }
    });
}

function applyFormat(textarea, format) {
    const start = textarea.selectionStart;
    const end = textarea.selectionEnd;
    const selectedText = textarea.value.substring(start, end);
    const beforeText = textarea.value.substring(0, start);
    const afterText = textarea.value.substring(end);
    
    let formattedText = '';
    let cursorOffset = 0;
    
    switch (format) {
        case 'bold':
            if (selectedText) {
                formattedText = `**${selectedText}**`;
                cursorOffset = selectedText.length + 4;
            } else {
                formattedText = '****';
                cursorOffset = 2;
            }
            break;
            
        case 'italic':
            if (selectedText) {
                formattedText = `*${selectedText}*`;
                cursorOffset = selectedText.length + 2;
            } else {
                formattedText = '**';
                cursorOffset = 1;
            }
            break;
            
        case 'underline':
            if (selectedText) {
                formattedText = `__${selectedText}__`;
                cursorOffset = selectedText.length + 4;
            } else {
                formattedText = '____';
                cursorOffset = 2;
            }
            break;
            
        case 'strikethrough':
            if (selectedText) {
                formattedText = `~~${selectedText}~~`;
                cursorOffset = selectedText.length + 4;
            } else {
                formattedText = '~~~~';
                cursorOffset = 2;
            }
            break;
            
        case 'quote':
            if (selectedText) {
                formattedText = `> ${selectedText}`;
                cursorOffset = selectedText.length + 2;
            } else {
                formattedText = '> ';
                cursorOffset = 2;
            }
            break;
            
        case 'code':
            if (selectedText) {
                formattedText = `\`${selectedText}\``;
                cursorOffset = selectedText.length + 2;
            } else {
                formattedText = '``';
                cursorOffset = 1;
            }
            break;
            
        case 'spoiler':
            if (selectedText) {
                formattedText = `||${selectedText}||`;
                cursorOffset = selectedText.length + 4;
            } else {
                formattedText = '||||';
                cursorOffset = 2;
            }
            break;
    }
    
    textarea.value = beforeText + formattedText + afterText;
    
    // Встановлюємо курсор
    const newCursorPos = selectedText ? start + cursorOffset : start + (cursorOffset || formattedText.length / 2);
    textarea.setSelectionRange(newCursorPos, newCursorPos);
    textarea.focus();
}

// Функції для керування видимістю кнопки додавання
function showAddButton() {
    const addBtn = document.getElementById('add-note-btn');
    if (addBtn) {
        addBtn.style.display = 'flex';
    }
}

function hideAddButton() {
    const addBtn = document.getElementById('add-note-btn');
    if (addBtn) {
        addBtn.style.display = 'none';
    }
}

// Функція для форматування тексту (Markdown-like)
function formatText(text) {
    if (!text) return '';
    
    return escapeHtml(text)
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')           // **жирний**
        .replace(/\*(.*?)\*/g, '<em>$1</em>')                       // *курсив*
        .replace(/__(.*?)__/g, '<u>$1</u>')                         // __підкреслення__
        .replace(/~~(.*?)~~/g, '<del>$1</del>')                     // ~~закреслення~~
        .replace(/`(.*?)`/g, '<code>$1</code>')                     // `код`
        .replace(/\|\|(.*?)\|\|/g, '<span class="spoiler">$1</span>') // ||спойлер||
        .replace(/^> (.+)/gm, '<blockquote>$1</blockquote>')        // > цитата
        .replace(/\n/g, '<br>');                                    // переноси рядків
}

// Функція для отримання першої літери без форматування
function getFirstLetter(text) {
    if (!text) return '';
    
    // Видаляємо всі markdown символи для аватара
    const cleanText = text
        .replace(/\*\*(.*?)\*\*/g, '$1')           // **жирний**
        .replace(/\*(.*?)\*/g, '$1')               // *курсив*
        .replace(/__(.*?)__/g, '$1')               // __підкреслення__
        .replace(/~~(.*?)~~/g, '$1')               // ~~закреслення~~
        .replace(/`(.*?)`/g, '$1')                 // `код`
        .replace(/\|\|(.*?)\|\|/g, '$1')           // ||спойлер||
        .replace(/^> (.+)/gm, '$1')                // > цитата
        .trim();
    
    return cleanText.charAt(0).toUpperCase();
}

// Функція для очищення даних при виході
function clearUserData() {
    notes = [];
    currentNoteId = null;
    isEditMode = false;
    localStorage.removeItem('auth_user_id');
    localStorage.removeItem('telegram_user_data');
    console.log('User data cleared');
}

function truncateWithEllipsis(str, max = 26) {
    if (typeof str !== 'string') return '';
    
    // Функція для підрахунку тільки літер та цифр (без пробілів та спецсимволів)
    function countRealChars(text) {
        // Видаляємо markdown форматування
        let clean = text
            .replace(/\*\*(.*?)\*\*/g, '$1')           // **жирний**
            .replace(/\*(.*?)\*/g, '$1')               // *курсив*
            .replace(/__(.*?)__/g, '$1')               // __підкреслення__
            .replace(/~~(.*?)~~/g, '$1')               // ~~закреслення~~
            .replace(/`(.*?)`/g, '$1')                 // `код`
            .replace(/\|\|(.*?)\|\|/g, '$1')           // ||спойлер||
            .replace(/^> (.+)/gm, '$1')                // > цитата
            .replace(/\n/g, ' ');                      // переноси рядків
        
        // Видаляємо пробіли та спецсимволи, залишаємо тільки літери та цифри
        return clean.replace(/[\s\W_]/g, '').length;
    }
    
    // Рахуємо реальну кількість символів (без пробілів та спецсимволів)
    const realCharCount = countRealChars(str);
    
    // Якщо реальних символів менше або дорівнює max, повертаємо оригінал
    if (realCharCount <= max) return str;
    
    // Проходимо по тексту і рахуємо реальні символи
    let realCharsCounted = 0;
    let result = '';
    let i = 0;
    
    while (i < str.length && realCharsCounted < max) {
        const char = str[i];
        const nextTwo = str.slice(i, i + 2);
        
        // Обробка markdown тегів
        if (nextTwo === '**') {
            const endIndex = str.indexOf('**', i + 2);
            if (endIndex !== -1) {
                const content = str.slice(i + 2, endIndex);
                const contentRealChars = countRealChars(content);
                if (realCharsCounted + contentRealChars <= max) {
                    result += str.slice(i, endIndex + 2);
                    realCharsCounted += contentRealChars;
                    i = endIndex + 2;
                } else {
                    // Обрізаємо контент
                    for (let j = 0; j < content.length && realCharsCounted < max; j++) {
                        const c = content[j];
                        if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(c)) {
                            realCharsCounted++;
                        }
                        result += c;
                    }
                    break;
                }
            } else {
                i += 2;
            }
        } else if (char === '*' && str[i + 1] !== '*') {
            const endIndex = str.indexOf('*', i + 1);
            if (endIndex !== -1) {
                const content = str.slice(i + 1, endIndex);
                const contentRealChars = countRealChars(content);
                if (realCharsCounted + contentRealChars <= max) {
                    result += str.slice(i, endIndex + 1);
                    realCharsCounted += contentRealChars;
                    i = endIndex + 1;
                } else {
                    for (let j = 0; j < content.length && realCharsCounted < max; j++) {
                        const c = content[j];
                        if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(c)) {
                            realCharsCounted++;
                        }
                        result += c;
                    }
                    break;
                }
            } else {
                result += char;
                if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(char)) {
                    realCharsCounted++;
                }
                i++;
            }
        } else if (nextTwo === '__') {
            const endIndex = str.indexOf('__', i + 2);
            if (endIndex !== -1) {
                const content = str.slice(i + 2, endIndex);
                const contentRealChars = countRealChars(content);
                if (realCharsCounted + contentRealChars <= max) {
                    result += str.slice(i, endIndex + 2);
                    realCharsCounted += contentRealChars;
                    i = endIndex + 2;
                } else {
                    for (let j = 0; j < content.length && realCharsCounted < max; j++) {
                        const c = content[j];
                        if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(c)) {
                            realCharsCounted++;
                        }
                        result += c;
                    }
                    break;
                }
            } else {
                i += 2;
            }
        } else if (nextTwo === '~~') {
            const endIndex = str.indexOf('~~', i + 2);
            if (endIndex !== -1) {
                const content = str.slice(i + 2, endIndex);
                const contentRealChars = countRealChars(content);
                if (realCharsCounted + contentRealChars <= max) {
                    result += str.slice(i, endIndex + 2);
                    realCharsCounted += contentRealChars;
                    i = endIndex + 2;
                } else {
                    for (let j = 0; j < content.length && realCharsCounted < max; j++) {
                        const c = content[j];
                        if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(c)) {
                            realCharsCounted++;
                        }
                        result += c;
                    }
                    break;
                }
            } else {
                i += 2;
            }
        } else if (char === '`') {
            const endIndex = str.indexOf('`', i + 1);
            if (endIndex !== -1) {
                const content = str.slice(i + 1, endIndex);
                const contentRealChars = countRealChars(content);
                if (realCharsCounted + contentRealChars <= max) {
                    result += str.slice(i, endIndex + 1);
                    realCharsCounted += contentRealChars;
                    i = endIndex + 1;
                } else {
                    for (let j = 0; j < content.length && realCharsCounted < max; j++) {
                        const c = content[j];
                        if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(c)) {
                            realCharsCounted++;
                        }
                        result += c;
                    }
                    break;
                }
            } else {
                result += char;
                i++;
            }
        } else if (nextTwo === '||') {
            const endIndex = str.indexOf('||', i + 2);
            if (endIndex !== -1) {
                const content = str.slice(i + 2, endIndex);
                const contentRealChars = countRealChars(content);
                if (realCharsCounted + contentRealChars <= max) {
                    result += str.slice(i, endIndex + 2);
                    realCharsCounted += contentRealChars;
                    i = endIndex + 2;
                } else {
                    for (let j = 0; j < content.length && realCharsCounted < max; j++) {
                        const c = content[j];
                        if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(c)) {
                            realCharsCounted++;
                        }
                        result += c;
                    }
                    break;
                }
            } else {
                i += 2;
            }
        } else {
            // Звичайний символ
            result += char;
            // Рахуємо тільки якщо це літера або цифра
            if (/[a-zA-Zа-яА-ЯёЁіІїЇєЄ0-9]/.test(char)) {
                realCharsCounted++;
            }
            i++;
        }
    }
    
    // Видаляємо незавершені markdown теги
    result = result
        .replace(/\*\*[^*]*$/, '')
        .replace(/\*[^*]*$/, '')
        .replace(/__[^_]*$/, '')
        .replace(/~~[^~]*$/, '')
        .replace(/`[^`]*$/, '')
        .replace(/\|\|[^|]*$/, '');
    
    // Додаємо три крапки, якщо текст був обрізаний
    if (result.length < str.length || realCharsCounted >= max) {
        result = result.trimEnd() + '...';
    }
    
    return result;
}

// Елементи DOM - будуть ініціалізовані після завантаження DOM
let notesList, addNoteBtn, noteModal, closeModal, saveNote, cancelNote;
let modalTitle, noteTitleInput, noteContentInput, profileBtn, profileModal;
let closeProfileModal, closeProfileAction, logoutBtn, showAuthCodeBtn, authModal;
let authViaTgBtn, authSkipBtn, closeAuthModalBtn;

// Ініціалізація DOM елементів
function initDOMElements() {
    notesList = document.getElementById('notes-list');
    addNoteBtn = document.getElementById('add-note-btn');
    noteModal = document.getElementById('note-modal');
    closeModal = document.getElementById('close-modal');
    saveNote = document.getElementById('save-note');
    cancelNote = document.getElementById('cancel-note');
    modalTitle = document.getElementById('modal-title');
    noteTitleInput = document.getElementById('note-title');
    noteContentInput = document.getElementById('note-content');
    profileBtn = document.getElementById('profile-btn');
    profileModal = document.getElementById('profile-modal');
    closeProfileModal = document.getElementById('close-profile-modal');
    closeProfileAction = document.getElementById('close-profile-action');
    logoutBtn = document.getElementById('logout-btn');
const showAuthCodeBtn = document.getElementById('show-auth-code-btn');
    const refreshProfileBtn = document.getElementById('refresh-profile-btn');
    authModal = document.getElementById('auth-modal');
    authViaTgBtn = document.getElementById('auth-via-tg');
    authSkipBtn = document.getElementById('auth-skip');
    closeAuthModalBtn = document.getElementById('close-auth-modal');
    
    console.log('DOM elements initialized:');
    console.log('authModal:', authModal);
    console.log('authModal exists:', !!authModal);
}

// Ініціалізація обробників подій
function initEventHandlers() {
    // Обробники подій для модального вікна нотатки
    if (addNoteBtn) {
        addNoteBtn.addEventListener('click', openCreateModal);
    }
    if (closeModal) closeModal.addEventListener('click', closeModalHandler);
    if (cancelNote) cancelNote.addEventListener('click', closeModalHandler);
    if (saveNote) saveNote.addEventListener('click', saveNoteHandler);

    // Закриття модального вікна при кліку поза ним
    if (noteModal) {
        noteModal.addEventListener('click', (e) => {
            if (e.target === noteModal) {
                closeModalHandler();
            }
        });
    }

    // Закриття модального вікна по Escape
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && noteModal && noteModal.classList.contains('active')) {
            closeModalHandler();
        }
    });

    // Profile modal handlers
    if (profileBtn && profileModal) {
        profileBtn.addEventListener('click', (e) => {
            e.preventDefault();
            profileModal.classList.add('active');
            hideAddButton(); // Приховуємо кнопку додавання
            setTimeout(() => { 
                const b = profileModal.querySelector('#close-profile-modal'); 
                if (b) b.focus(); 
            }, 80);
        });
    }
    if (closeProfileModal) {
        closeProfileModal.addEventListener('click', () => {
            profileModal.classList.remove('active');
            showAddButton(); // Показуємо кнопку додавання
        });
    }
    if (closeProfileAction) {
        closeProfileAction.addEventListener('click', () => {
            profileModal.classList.remove('active');
            showAddButton(); // Показуємо кнопку додавання
        });
    }
    if (showAuthCodeBtn) {
        showAuthCodeBtn.addEventListener('click', () => {
            profileModal.classList.remove('active');
            forceShowAuthPrompt();
        });
    }
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            clearUserData();
            location.reload();
        });
    }

    // Auth modal handlers
    if (authViaTgBtn) {
        authViaTgBtn.style.display = 'none';
    }
    if (authSkipBtn) {
        authSkipBtn.addEventListener('click', () => {
            hideAuthPrompt();
        });
    }
    if (closeAuthModalBtn) {
        closeAuthModalBtn.addEventListener('click', () => {
            hideAuthPrompt();
        });
    }

    // Віброфідбек при кліку (якщо підтримується)
    if (tg.HapticFeedback && typeof tg.HapticFeedback.impactOccurred === 'function' && tg.isVersionAtLeast && tg.isVersionAtLeast('6.1')) {
        if (addNoteBtn) {
            addNoteBtn.addEventListener('click', () => {
                tg.HapticFeedback.impactOccurred('light');
            });
        }
    }
    
    // Add ripple effect
    if (addNoteBtn) {
        addRipple(addNoteBtn);
    }
}

// Відкриття модального вікна для створення нотатки
function openCreateModal() {
    isEditMode = false;
    currentNoteId = null;
    if (modalTitle) modalTitle.textContent = 'Нова нотатка';
    if (noteContentInput) {
        noteContentInput.value = '';
        noteContentInput.focus();
    }
    
    // Встановлюємо випадковий колір
    selectedColor = getRandomColor();
    setSelectedColor(selectedColor);
    
    // Очищаємо зображення
    if (imageManager) {
        imageManager.clear();
    }
    
    // Очищаємо нагадування
    clearReminderSettings();
    
    if (noteModal) {
        noteModal.classList.add('active');
        hideAddButton(); // Приховуємо кнопку додавання
    }
}

// Функції для роботи з нагадуваннями
function initReminderSettings() {
    const reminderCheckbox = document.getElementById('reminder-enabled');
    const reminderSettings = document.getElementById('reminder-settings');
    const reminderDatetime = document.getElementById('reminder-datetime');
    
    if (reminderCheckbox && reminderSettings) {
        reminderCheckbox.addEventListener('change', () => {
            reminderSettings.style.display = reminderCheckbox.checked ? 'block' : 'none';
            
            // Встановлюємо мінімальну дату (зараз + 5 хвилин)
            if (reminderCheckbox.checked && reminderDatetime) {
                const now = new Date();
                now.setMinutes(now.getMinutes() + 5);
                const minDateTime = now.toISOString().slice(0, 16);
                reminderDatetime.min = minDateTime;
                
                // Якщо значення не встановлено, ставимо +1 годину
                if (!reminderDatetime.value) {
                    now.setMinutes(now.getMinutes() + 55); // +1 година від поточного часу
                    reminderDatetime.value = now.toISOString().slice(0, 16);
                }
            }
        });
    }
}

function clearReminderSettings() {
    const reminderCheckbox = document.getElementById('reminder-enabled');
    const reminderSettings = document.getElementById('reminder-settings');
    const reminderDatetime = document.getElementById('reminder-datetime');
    
    if (reminderCheckbox) reminderCheckbox.checked = false;
    if (reminderSettings) reminderSettings.style.display = 'none';
    if (reminderDatetime) reminderDatetime.value = '';
}

function getReminderTime() {
    const reminderCheckbox = document.getElementById('reminder-enabled');
    const reminderDatetime = document.getElementById('reminder-datetime');

    if (reminderCheckbox && reminderCheckbox.checked && reminderDatetime && reminderDatetime.value) {
        const reminderDate = new Date(reminderDatetime.value);
        const now = new Date();

        // Перевіряємо що час нагадування не в минулому
        if (reminderDate <= now) {
            // Показуємо попередження
            const timeDiff = now - reminderDate;
            const minutesAgo = Math.floor(timeDiff / (1000 * 60));

            if (minutesAgo < 1) {
                toast.error('Час нагадування не може бути в минулому!');
                return null;
            } else {
                toast.error(`Час нагадування минув на ${minutesAgo} хвилин!`);
                return null;
            }
        }

        return reminderDate.toISOString();
    }
    return null;
}

function setReminderTime(isoTime) {
    const reminderCheckbox = document.getElementById('reminder-enabled');
    const reminderSettings = document.getElementById('reminder-settings');
    const reminderDatetime = document.getElementById('reminder-datetime');
    
    if (isoTime && reminderCheckbox && reminderSettings && reminderDatetime) {
        reminderCheckbox.checked = true;
        reminderSettings.style.display = 'block';
        // Конвертуємо ISO в локальний формат для datetime-local
        const date = new Date(isoTime);
        reminderDatetime.value = date.toISOString().slice(0, 16);
    } else {
        clearReminderSettings();
    }
}

function formatReminderDate(isoTime) {
    if (!isoTime) return '';
    const date = new Date(isoTime);
    const now = new Date();
    
    const options = { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' };
    const formatted = date.toLocaleDateString('uk-UA', options);
    
    // Перевіряємо чи нагадування в минулому
    if (date < now) {
        return `⏰ ${formatted} (прострочено)`;
    }
    return `🔔 ${formatted}`;
}

// Відкриття модального вікна для редагування
function editNote(index) {
    // Додаткові перевірки
    if (index < 0 || index >= notes.length) {
        console.error('Невалідний індекс нотатки:', index);
        toast.error('Помилка: нотатка не знайдена');
        renderNotes(); // Оновлюємо список
        return;
    }
    
    const note = notes[index];
    if (!note || !note.id) {
        console.error('Нотатка не знайдена або відсутній ID:', note);
        toast.error('Помилка: нотатка не знайдена');
        renderNotes(); // Оновлюємо список
        return;
    }
    
    isEditMode = true;
    currentNoteId = note.id; // Використовуємо ID нотатки, а не індекс
    
    if (modalTitle) modalTitle.textContent = 'Редагувати нотатку';
    if (noteContentInput) {
        noteContentInput.value = note.content;
        noteContentInput.focus();
    }
    
    // Встановлюємо колір нотатки
    selectedColor = note.color || 'purple';
    setSelectedColor(selectedColor);

    // Завантажуємо зображення
    if (imageManager) {
        imageManager.loadImages(note.images || []);
    }

    // Завантажуємо нагадування
    setReminderTime(note.reminder_time);
    
    if (noteModal) {
        noteModal.classList.add('active');
        hideAddButton(); // Приховуємо кнопку додавання
    }
}

// Перегляд нотатки
function viewNote(index) {
    const note = notes[index];
    const modal = createViewModal();
    hideAddButton(); // Приховуємо кнопку додавання
    
    const titleEl = modal.querySelector('#view-modal-title');
    if (titleEl) {
        const truncatedTitle = truncateWithEllipsis(note.title || 'Без назви', 26);
        titleEl.innerHTML = formatText(truncatedTitle);
        titleEl.classList.add('formatted-text');
        titleEl.setAttribute('title', note.title || '');
    }
    modal.querySelector('#view-modal-date').textContent = formatDate(note.date);
    
    // Відображаємо галерею зображень
    const galleryEl = modal.querySelector('#view-modal-gallery');
    if (note.images && note.images.length > 0) {
        galleryEl.innerHTML = createViewGallery(note.images);
        galleryEl.style.display = 'block';
    } else {
        galleryEl.style.display = 'none';
    }
    
    const contentEl = modal.querySelector('#view-modal-content');
    contentEl.innerHTML = formatText(note.content);
    contentEl.classList.add('formatted-text');
    contentEl.style.opacity = '0';
    setTimeout(() => { 
        contentEl.style.transition = 'opacity 0.3s'; 
        contentEl.style.opacity = '1'; 
        
        // Додаємо обробники для спойлерів у модальному вікні
        modal.querySelectorAll('.spoiler').forEach(spoiler => {
            spoiler.addEventListener('click', (e) => {
                e.stopPropagation();
                spoiler.classList.toggle('revealed');
            });
        });
        
        // Додаємо обробники для зображень у галереї
        modal.querySelectorAll('.view-gallery-image').forEach(img => {
            img.addEventListener('click', (e) => {
                e.stopPropagation();
                openImageViewer(img.src, img.alt);
            });
        });
    }, 50);
    
    // Додаємо обробники для кнопок
    modal.querySelector('#view-edit-btn').onclick = function() {
        modal.classList.remove('active');
        editNote(index);
    };
    modal.querySelector('#view-share-btn').onclick = function() {
        console.log('Share button clicked for note index:', index); // Додаю логування
        modal.classList.remove('active');
        shareNote(index);
    };
    modal.querySelector('#view-delete-btn').onclick = function() {
        console.log('🗑️ Delete button clicked in modal for note index:', index);
        modal.classList.remove('active');
        showAddButton(); // Показуємо кнопку при закритті
        deleteNote(index);
    };
    
    modal.classList.add('active');
    // Фокус на кнопку назад для швидкого закриття
    setTimeout(() => {
        const backBtn = modal.querySelector('#close-view-modal');
        if (backBtn) backBtn.focus();
    }, 100);
}

// Створення галереї для перегляду нотатки
function createViewGallery(images) {
    if (!images || images.length === 0) return '';
    
    return `
        <div class="view-gallery">
            <h4 class="view-gallery-title">Зображення (${images.length})</h4>
            <div class="view-gallery-grid">
                ${images.map(img => `
                    <div class="view-gallery-item">
                        <img src="/api/images/${img.file_id}" 
                             alt="${img.filename}" 
                             class="view-gallery-image"
                             loading="lazy">
                    </div>
                `).join('')}
            </div>
        </div>
    `;
}

// Відкриття зображення в повноекранному режимі
function openImageViewer(src, alt) {
    const overlay = document.createElement('div');
    overlay.className = 'image-viewer-overlay';
    overlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        background: rgba(0,0,0,0.9);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 10000;
        cursor: pointer;
        animation: fadeIn 0.2s ease;
    `;
    
    const img = document.createElement('img');
    img.src = src;
    img.alt = alt;
    img.style.cssText = `
        max-width: 90vw;
        max-height: 90vh;
        object-fit: contain;
        border-radius: 8px;
        animation: scaleIn 0.2s ease;
    `;
    
    overlay.appendChild(img);
    document.body.appendChild(overlay);
    
    overlay.addEventListener('click', () => {
        document.body.removeChild(overlay);
    });
}

// Функція поділитися нотаткою
async function shareNote(index) {
    console.log('shareNote function called with index:', index); // Додаю логування
    const note = notes[index];
    if (!note || !note.id) {
        toast.error('Помилка: нотатка не знайдена');
        return;
    }

    console.log('Creating share modal for note:', note); // Додаю логування
    
    try {
        const response = await fetch(`/api/notes/${note.id}/share`, {
            method: 'POST',
            headers: getApiHeaders()
        });

        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }

        const data = await response.json();
        console.log('Share API response:', data); // Додаємо логування відповіді
        
        if (data.success) {
            console.log('Share URL received:', data.share_url); // Додаємо логування URL
            showShareModal(data.share_url);
            toast.success('Посилання для поділитися створено!');
        } else {
            console.log('Share API returned error:', data); // Логування помилки
            toast.error('Помилка створення посилання');
        }
    } catch (error) {
        console.error('Error sharing note:', error);
        toast.error('Помилка створення посилання: ' + error.message);
    }
}

// Функція для отримання заголовків API
function getApiHeaders() {
    const userId = getUserId();
    return {
        'X-User-ID': userId,
        'Content-Type': 'application/json'
    };
}

function showShareModal(shareUrl) {
    console.log('showShareModal called with URL:', shareUrl); // Додаємо логування
    
    // Закриваємо всі існуючі модальні вікна
    const existingModals = document.querySelectorAll('.modal');
    existingModals.forEach(modal => {
        if (modal.parentNode) {
            modal.parentNode.removeChild(modal);
        }
    });
    
    // Невелика затримка для уникнення конфліктів
    setTimeout(() => {
        const modal = document.createElement('div');
        modal.className = 'modal';
        modal.style.display = 'flex'; // Примусово показуємо модальне вікно
        modal.style.zIndex = '10000'; // Високий z-index
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>Поділитися нотаткою</h2>
                <button type="button" class="close-btn">&times;</button>
            </div>
            <div class="modal-body">
                <p>Надішліть це посилання іншій людині, щоб вона змогла переглянути нотатку:</p>
                <div class="share-url-container">
                    <input type="text" class="share-url-input" value="${shareUrl}" readonly>
                    <button type="button" class="btn-copy-url">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/>
                        </svg>
                        Копіювати
                    </button>
                </div>
                <div class="share-actions">
                    <button type="button" class="btn-share-telegram">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                            <path d="m20.665 3.717-17.73 6.837c-1.21.486-1.203 1.161-.222 1.462l4.552 1.42 10.532-6.645c.498-.303.953-.14.579.192l-8.533 7.701h-.002l.002.001-.314 4.692c.46 0 .663-.211.921-.46l2.211-2.15 4.599 3.397c.848.467 1.457.227 1.668-.785l3.019-14.228c.309-1.239-.473-1.8-1.282-1.434z"/>
                        </svg>
                        Надіслати в Telegram
                    </button>
                    <button type="button" class="btn-share-other">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92-1.31-2.92-2.92-2.92z"/>
                        </svg>
                        Поділитися інше
                    </button>
                </div>
                <p class="share-note">💡 Людина зможе переглянути нотатку та скопіювати її до себе</p>
            </div>
        </div>
    `;

    document.body.appendChild(modal);
    
    const closeBtn = modal.querySelector('.close-btn');
    const copyBtn = modal.querySelector('.btn-copy-url');
    const shareToTelegramBtn = modal.querySelector('.btn-share-telegram');
    const shareOtherBtn = modal.querySelector('.btn-share-other');
    const urlInput = modal.querySelector('.share-url-input');

    closeBtn.addEventListener('click', () => {
        document.body.removeChild(modal);
    });

    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            document.body.removeChild(modal);
        }
    });

    // Копіювання посилання
    copyBtn.addEventListener('click', async () => {
        try {
            // Спробуємо сучасний Clipboard API
            if (navigator.clipboard && navigator.clipboard.writeText) {
                await navigator.clipboard.writeText(shareUrl);
            } else {
                // Fallback - використовуємо старий метод
                urlInput.select();
                urlInput.setSelectionRange(0, 99999); // Для мобільних пристроїв
                document.execCommand('copy');
            }
            
            copyBtn.innerHTML = `
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
                </svg>
                Скопійовано!
            `;
            toast.success('Посилання скопійовано!');
            setTimeout(() => {
                copyBtn.innerHTML = `
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/>
                    </svg>
                    Копіювати
                `;
            }, 2000);
        } catch (error) {
            console.error('Failed to copy:', error);
            // Якщо все не спрацювало, просто виділимо текст
            urlInput.focus();
            urlInput.select();
            toast.error('Виділіть і скопіюйте посилання вручну (Ctrl+C)');
        }
    });

    // Поділитися через Telegram
    shareToTelegramBtn.addEventListener('click', () => {
        const shareText = `Переглянь мою нотатку: ${shareUrl}`;
        
        if (window.Telegram && window.Telegram.WebApp) {
            // Використовуємо Telegram WebApp API
            window.Telegram.WebApp.openTelegramLink(`https://t.me/share/url?url=${encodeURIComponent(shareUrl)}&text=${encodeURIComponent('Переглянь мою нотатку!')}`);
        } else {
            // Fallback - відкриваємо в новому вікні
            window.open(`https://t.me/share/url?url=${encodeURIComponent(shareUrl)}&text=${encodeURIComponent('Переглянь мою нотатку!')}`, '_blank');
        }
    });

    // Поділитися через інші додатки
    shareOtherBtn.addEventListener('click', async () => {
        if (navigator.share) {
            try {
                await navigator.share({
                    title: 'Нотатка з SUI Notes',
                    text: 'Переглянь мою нотатку!',
                    url: shareUrl
                });
            } catch (error) {
                console.log('Share cancelled or failed:', error);
            }
        } else {
            // Fallback - копіюємо посилання
            try {
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    await navigator.clipboard.writeText(shareUrl);
                } else {
                    urlInput.select();
                    document.execCommand('copy');
                }
                toast.success('Посилання скопійовано!');
            } catch (error) {
                // Якщо все не спрацювало, просто виділимо текст
                urlInput.focus();
                urlInput.select();
                toast.error('Виділіть і скопіюйте посилання вручну (Ctrl+C)');
            }
        }
    });

    urlInput.focus();
    urlInput.select();
    }, 100); // Закриваємо setTimeout
}

// Відображення нотаток
function renderNotes() {
    console.log('🎨 RENDER NOTES START:', { notesCount: notes.length, notes });
    
    if (!notesList) {
        console.warn('⚠️ notesList element not found');
        return;
    }
    
    const userId = getUserId();
    console.log('👤 Current user ID:', userId);
    if (!userId) {
        notesList.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">🔒</div>
                <div class="empty-state-text">Авторизуйся через Telegram<br>щоб переглядати нотатки</div>
            </div>
        `;
        return;
    }
    
    if (notes.length === 0) {
        notesList.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📝</div>
                <div class="empty-state-text">У тебе поки що немає нотаток.<br>Створи першу!</div>
            </div>
        `;
        return;
    }

    notesList.innerHTML = notes.map((note, index) => {
        const reminderText = formatReminderTime(note.reminder_time);
        const reminderStatus = getReminderStatus(note.reminder_time);
        const isPinned = isNotePinned(note);
        const reminderIcon = getReminderIcon(reminderStatus);
        const reminderBadge = reminderText ? `
            <div class="note-reminder reminder-${reminderStatus}">
                <span class="reminder-icon">${reminderIcon}</span>
                <span class="reminder-text">${reminderText}</span>
                ${isPinned ? '<span class="pinned-indicator">📌</span>' : ''}
            </div>
        ` : '';

        return `
            <div class="note-card ${isPinned ? 'pinned' : ''}" data-index="${index}">
                <div class="note-card-header">
                    <div class="note-avatar ${note.color ? `color-${note.color}` : 'color-purple'}">${getFirstLetter(note.title)}</div>
                    <div class="note-info">
                        <div class="note-title formatted-text" title="${escapeHtml(note.title)}">${formatText(truncateWithEllipsis(note.title))}</div>
                        <div class="note-date">${formatDate(note.date)}</div>
                    </div>
                </div>
                <div class="note-content formatted-text">${formatText(note.content)}</div>
                ${reminderBadge}
            </div>
        `;
    }).join('');

    // Додаємо обробники подій
    document.querySelectorAll('.note-card').forEach(card => {
        card.addEventListener('click', (e) => {
            if (!e.target.closest('.note-actions')) {
                const index = parseInt(card.dataset.index);
                viewNote(index);
            }
        });
    });
    
    // Додаємо обробники для спойлерів
    document.querySelectorAll('.spoiler').forEach(spoiler => {
        spoiler.addEventListener('click', (e) => {
            e.stopPropagation();
            spoiler.classList.toggle('revealed');
        });
    });
    
    // Додаємо обробники для спойлерів в заголовках
    document.querySelectorAll('.note-title .spoiler').forEach(spoiler => {
        spoiler.addEventListener('click', (e) => {
            e.stopPropagation();
            spoiler.classList.toggle('revealed');
        });
    });
}

// Створюємо модальне вікно для перегляду нотатки
let viewModal = null;
function createViewModal() {
    if (viewModal) return viewModal;
    viewModal = document.createElement('div');
    viewModal.className = 'modal';
    viewModal.innerHTML = `
            <div class="modal-content view-modal-content">
                <div class="modal-header view-modal-header">
                    <button id="close-view-modal" class="close-btn view-back-btn" title="Назад">
                        <span class="view-back-icon" aria-hidden="true">
                            <!-- chevron SVG (points right) will be mirrored with CSS -->
                            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M8 4l8 8-8 8" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
                        </span>
                    </button>
                    <h2 id="view-modal-title" class="view-modal-title"></h2>
                </div>
                <div class="modal-body view-modal-body">
                    <div id="view-modal-gallery" class="view-modal-gallery"></div>
                    <div id="view-modal-content" class="view-modal-text"></div>
                </div>
                <!-- Fixed rounded platform footer (stays put while modal-body scrolls) -->
                <div class="view-modal-fixed-footer" id="view-modal-fixed-footer">
                    <button id="view-footer-toggle" class="view-footer-toggle" aria-label="Розгорнути меню">▾</button>
                    <div class="view-modal-footer">
                        <button id="view-edit-btn" class="btn btn-primary view-modal-btn"><span class="btn-icon"></span> <span class="btn-text">Редагувати</span></button>
                        <button id="view-share-btn" class="btn btn-secondary view-modal-btn">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                                <path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92-1.31-2.92-2.92-2.92z"/>
                            </svg>
                        </button>
                        <button id="view-delete-btn" class="btn btn-secondary view-modal-btn"><span class="btn-icon"></span> <span class="btn-text">Видалити</span></button>
                    </div>
                    <div id="view-modal-date" class="view-modal-date"></div>
                </div>
            </div>
    `;
    document.body.appendChild(viewModal);
    viewModal.addEventListener('click', (e) => {
        if (e.target === viewModal) {
            viewModal.classList.remove('active');
            showAddButton(); // Показуємо кнопку додавання при закритті
        }
    });
    viewModal.querySelector('#close-view-modal').addEventListener('click', () => {
        viewModal.classList.remove('active');
        showAddButton(); // Показуємо кнопку додавання при закритті
    });
    // Footer collapse/expand behavior
    const fixedFooter = viewModal.querySelector('#view-modal-fixed-footer');
    const footerToggle = viewModal.querySelector('#view-footer-toggle');
    const modalBody = viewModal.querySelector('.view-modal-body');
    let footerTimer = null;
    const FOOTER_TIMEOUT = 2500; // ms until auto-collapse

    function collapseFooter() {
        if (!fixedFooter) return;
        fixedFooter.classList.add('collapsed');
        footerToggle.setAttribute('aria-label', 'Розгорнути меню');
        if (footerToggle) footerToggle.textContent = '◂';
    }

    function expandFooter() {
        if (!fixedFooter) return;
        fixedFooter.classList.remove('collapsed');
        footerToggle.setAttribute('aria-label', 'Згорнути меню');
        if (footerToggle) footerToggle.textContent = '▾';
    }

    function resetFooterTimer() {
        if (!fixedFooter) return;
        clearTimeout(footerTimer);
        // Only start the auto-collapse timer when the footer is expanded
        if (fixedFooter.classList.contains('collapsed')) return;
        footerTimer = setTimeout(() => {
            collapseFooter();
        }, FOOTER_TIMEOUT);
    }

    // Ensure footer starts collapsed when modal is created
    collapseFooter();

    if (fixedFooter) {
        // Only open/close via explicit click on the toggle (no hover auto-open)
        footerToggle.addEventListener('click', (e) => {
            e.stopPropagation();
            if (fixedFooter.classList.contains('collapsed')) {
                expandFooter();
                // start auto-collapse timer only after explicit expand
                resetFooterTimer();
            } else {
                collapseFooter();
            }
        });

        // When user scrolls the modal body, reset timer only if footer is expanded
        if (modalBody) {
            modalBody.addEventListener('scroll', () => { resetFooterTimer(); });
            modalBody.addEventListener('touchstart', () => { resetFooterTimer(); });
        }
    }
    return viewModal;
}

// Отримання ID користувача
function getUserId() {
    // Спочатку перевіряємо авторизацію через сайт
    const authUserId = localStorage.getItem('auth_user_id');
    if (authUserId) {
        return authUserId;
    }
    
    // Потім перевіряємо Telegram WebApp
    if (tg.initDataUnsafe?.user?.id) {
        return tg.initDataUnsafe.user.id.toString();
    }
    
    // Немає авторизації - повертаємо null
    return null;
}

// Отримання даних користувача з Telegram
function getUserData() {
    // Спочатку перевіряємо локальне сховище з даними користувача
    const storedUserData = localStorage.getItem('telegram_user_data');
    if (storedUserData) {
        try {
            return JSON.parse(storedUserData);
        } catch (e) {
            console.error('Помилка парсингу даних користувача:', e);
        }
    }
    
    // Якщо немає в localStorage, перевіряємо Telegram WebApp
    if (tg.initDataUnsafe?.user) {
        const user = tg.initDataUnsafe.user;
        const userData = {
            id: user.id?.toString(),
            first_name: user.first_name || '',
            last_name: user.last_name || '',
            username: user.username || '',
            language_code: user.language_code || 'uk',
            is_premium: user.is_premium || false,
            photo_url: user.photo_url || null
        };
        
        // Зберігаємо в localStorage для майбутніх сесій
        localStorage.setItem('telegram_user_data', JSON.stringify(userData));
        return userData;
    }
    
    return null;
}

// Оновлення даних користувача з сервера
async function refreshUserData() {
    const userId = getUserId();
    console.log('Оновлюємо дані користувача для userId:', userId);
    if (!userId) return null;
    
    try {
        // Пробуємо отримати оновлені дані з API
        const response = await fetch(`/api/user/data?user_id=${userId}`);
        console.log('Відповідь від /api/user/data:', response.status, response.statusText);
        
        if (response.ok) {
            const userData = await response.json();
            console.log('Отримано дані з API:', userData);
            if (userData) {
                // Оновлюємо localStorage
                localStorage.setItem('telegram_user_data', JSON.stringify(userData));
                console.log('Дані користувача оновлено в localStorage:', userData);
                return userData;
            }
        } else if (response.status === 404) {
            // Користувача не знайдено на сервері - можливо сесія втрачена
            console.warn('Сесія користувача втрачена, потрібна повторна авторизація');
            // Очищаємо localStorage та показуємо форму авторизації
            localStorage.removeItem('auth_user_id');
            localStorage.removeItem('telegram_user_data');
            // Показуємо модальне вікно авторизації через деякий час
            setTimeout(() => {
                if (addNoteBtn) addNoteBtn.style.display = 'none';
                showAuthPrompt();
            }, 1000);
            return null;
        }
    } catch (error) {
        console.warn('Не вдалося оновити дані користувача:', error);
    }
    
    // Повертаємо поточні дані якщо не вдалося оновити
    const currentData = getUserData();
    console.log('Повертаємо поточні дані:', currentData);
    return currentData;
}

// Отримання ім'я користувача
function getUserDisplayName() {
    const userData = getUserData();
    if (!userData) return 'Користувач';
    
    const firstName = userData.first_name || '';
    const lastName = userData.last_name || '';
    
    if (firstName && lastName) {
        return `${firstName} ${lastName}`;
    } else if (firstName) {
        return firstName;
    } else if (userData.username) {
        return `@${userData.username}`;
    } else {
        return `ID: ${userData.id}`;
    }
}

// Отримання username або ID
function getUserSubtitle() {
    const userData = getUserData();
    if (!userData) return '';
    
    if (userData.username) {
        return `@${userData.username}`;
    } else {
        return `ID: ${userData.id}`;
    }
}

// Отримання аватара (перша літера ім'я)
function getUserAvatar() {
    const userData = getUserData();
    if (!userData) return 'К';
    
    const firstName = userData.first_name;
    if (firstName && firstName.length > 0) {
        return firstName.charAt(0).toUpperCase();
    } else if (userData.username && userData.username.length > 0) {
        return userData.username.charAt(0).toUpperCase();
    } else {
        return 'К';
    }
}

// Завантаження нотаток з серверу
async function loadNotes() {
    console.log('📥 LOAD NOTES START');
    
    const userId = getUserId();
    console.log('👤 User ID for loading notes:', userId);
    
    if (!userId) {
        console.log('❌ No user ID, showing empty list');
        // Якщо немає авторизації, показуємо порожній список
        notes = [];
        renderNotes();
        return;
    }
    
    try {
        console.log('🚀 Fetching notes from API...');
        const response = await fetch(`/api/notes?user_id=${userId}`);
        
        console.log('📥 Load notes response:', {
            status: response.status,
            statusText: response.statusText,
            ok: response.ok,
            url: response.url
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        console.log('📊 Received notes data:', data);
        
        notes = Array.isArray(data) ? data : [];
        console.log('✅ Notes loaded:', { count: notes.length, notes });
        
        renderNotes();
        console.log('🎨 Notes rendered');
        
    } catch (error) {
        console.error('💥 LOAD NOTES ERROR:', error);
        notes = [];
        renderNotes();
        toast.error('Не вдалося завантажити нотатки: ' + error.message);
    }
    
    console.log('🏁 LOAD NOTES END');
}

// Видалення нотатки
async function deleteNote(index) {
    console.log('🗑️ DELETE NOTE START:', { index, notesLength: notes.length });
    
    const userId = getUserId();
    console.log('👤 User ID:', userId);
    
    if (!userId) {
        console.error('❌ No user ID found');
        toast.error('Потрібна авторизація через Telegram!');
        showAuthPrompt();
        return;
    }
    
    // Додаткові перевірки
    if (index < 0 || index >= notes.length) {
        console.error('❌ Invalid note index:', { index, notesLength: notes.length });
        toast.error('Помилка: нотатка не знайдена');
        renderNotes(); // Оновлюємо список
        return;
    }
    
    const note = notes[index];
    console.log('📝 Note to delete:', note);
    
    if (!note || !note.id) {
        console.error('❌ Note not found or missing ID:', note);
        toast.error('Помилка: нотатка не знайдена');
        renderNotes(); // Оновлюємо список
        return;
    }
    
    console.log('❓ Showing confirmation dialog...');
    const confirmed = await window.confirmDialog.show(`Видалити нотатку "${note.title}"?`, 'Підтвердження видалення');
    console.log('✅ User confirmed deletion:', confirmed);
    
    if (confirmed) {
        try {
            console.log('🚀 Starting API request...');
            console.log(`📡 DELETE /api/notes/${note.id}?user_id=${userId}`);
            
            const response = await fetch(`/api/notes/${note.id}?user_id=${userId}`, {
                method: 'DELETE'
            });
            
            console.log('📥 Response received:', {
                status: response.status,
                statusText: response.statusText,
                ok: response.ok,
                url: response.url
            });
            
            if (response.ok) {
                const responseData = await response.json();
                console.log('✅ Response data:', responseData);
                
                // Видаляємо за ID, а не за індексом для більшої надійності
                const noteIndex = notes.findIndex(n => n.id === note.id);
                console.log('🔍 Finding note in array:', { noteId: note.id, foundIndex: noteIndex });
                
                if (noteIndex !== -1) {
                    notes.splice(noteIndex, 1);
                    console.log('✅ Note removed from array, new length:', notes.length);
                    renderNotes();
                    toast.success('Нотатка видалена');
                } else {
                    console.warn('⚠️ Note already deleted from local array');
                    renderNotes();
                    toast.success('Нотатка видалена');
                }
            } else {
                const errorText = await response.text();
                console.error('❌ Server error:', {
                    status: response.status,
                    statusText: response.statusText,
                    errorText: errorText
                });
                throw new Error(`Помилка сервера: ${response.status} - ${errorText}`);
            }
        } catch (error) {
            console.error('💥 DELETE ERROR:', error);
            console.error('Error details:', {
                name: error.name,
                message: error.message,
                stack: error.stack
            });
            toast.error('Помилка при видаленні нотатки: ' + error.message);
            
            // Оновлюємо список на випадок розбіжностей
            console.log('🔄 Reloading notes after error...');
            await loadNotes();
        }
    } else {
        console.log('❌ User cancelled deletion');
    }
    
    console.log('🏁 DELETE NOTE END');
}

// Збереження нотатки
async function saveNoteHandler() {
    const content = noteContentInput.value.trim();
    const title = content.split(/\s+/).slice(0, 8).join(' ');
    const userId = getUserId();

    if (!userId) {
        toast.error('Потрібна авторизація через Telegram!');
        showAuthPrompt();
        return;
    }

    if (!content) {
        toast.error('Введи текст нотатки');
        return;
    }

    if (isEditMode && currentNoteId !== null) {
        // Редагування - знаходимо нотатку за ID
        const noteIndex = notes.findIndex(n => n.id === currentNoteId);
        if (noteIndex === -1) {
            console.error('Нотатка для редагування не знайдена:', currentNoteId);
            toast.error('Помилка: нотатка не знайдена');
            closeModalHandler();
            await loadNotes(); // Оновлюємо список
            return;
        }
        
        const note = notes[noteIndex];
        console.log(`Редагування нотатки ID: ${note.id}, Index: ${noteIndex}`);
        
        try {
            const images = imageManager.getImages();
            const reminderTime = getReminderTime();
            const response = await fetch(`/api/notes/${note.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_id: userId,
                    title: title,
                    content: content,
                    color: selectedColor,
                    images: images,
                    reminder_time: reminderTime
                })
            });
            
            if (!response.ok) {
                throw new Error(`Помилка сервера: ${response.status}`);
            }
            
            const updatedNote = await response.json();
            notes[noteIndex] = updatedNote;
            renderNotes();
            closeModalHandler();
            toast.success('Нотатка оновлена!');
        } catch (error) {
            console.error('Помилка оновлення нотатки:', error);
            toast.error('Помилка оновлення');
        }
    } else {
        // Створення
        try {
            const images = imageManager.getImages();
            const reminderTime = getReminderTime();
            const response = await fetch('/api/notes', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    user_id: userId,
                    title: title,
                    content: content,
                    color: selectedColor,
                    images: images,
                    reminder_time: reminderTime
                })
            });
            
            if (!response.ok) {
                throw new Error(`Помилка сервера: ${response.status}`);
            }
            
            const newNote = await response.json();
            notes.unshift(newNote);
            renderNotes();
            closeModalHandler();
            toast.success('Нотатка успішно збережена!');
        } catch (error) {
            console.error('Помилка створення нотатки:', error);
            toast.error('Помилка збереження');
        }
    }
}

// Закриття модального вікна
function closeModalHandler() {
    noteModal.classList.remove('active');
    currentNoteId = null;
    isEditMode = false;
    
    // Очищаємо зображення
    if (imageManager) {
        imageManager.clear();
    }
    
    showAddButton(); // Показуємо кнопку додавання
}

// Форматування дати
function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    const sameDay = date.toDateString() === now.toDateString();
    const yesterday = new Date(now);
    yesterday.setDate(now.getDate() - 1);
    const isYesterday = date.toDateString() === yesterday.toDateString();

    if (sameDay) {
        // HH:MM
        return date.toLocaleTimeString('uk-UA', { hour: '2-digit', minute: '2-digit' });
    }
    if (isYesterday) return 'вчора';
    if (days < 7) return date.toLocaleDateString('uk-UA', { weekday: 'short' });

    return date.toLocaleDateString('uk-UA', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric'
    });
}

// Форматування часу нагадування
function formatReminderTime(reminderTimeString) {
    if (!reminderTimeString) return null;

    try {
        const reminderDate = new Date(reminderTimeString);
        const now = new Date();

        // Якщо нагадування вже минуло
        if (reminderDate < now) {
            return null;
        }

        const diff = reminderDate - now;
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(diff / 3600000);
        const days = Math.floor(diff / 86400000);

        if (minutes < 1) return 'зараз';
        if (minutes < 60) return `через ${minutes} хв`;
        if (hours < 24) return `через ${hours} год`;
        if (days < 7) return `через ${days} дн`;

        return reminderDate.toLocaleDateString('uk-UA', {
            day: '2-digit',
            month: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
        });
    } catch (error) {
        console.error('Error formatting reminder time:', error);
        return null;
    }
}

// Отримання статусу нагадування для стилізації
function getReminderStatus(reminderTimeString) {
    if (!reminderTimeString) return null;

    try {
        const reminderDate = new Date(reminderTimeString);
        const now = new Date();

        if (reminderDate < now) {
            return 'expired'; // Минув час
        }

        const diff = reminderDate - now;
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(diff / 3600000);
        const days = Math.floor(diff / 86400000);

        if (minutes < 5) return 'urgent'; // Дуже скоро
        if (minutes < 30) return 'soon'; // Скоро
        if (hours < 24) return 'today'; // Сьогодні
        if (days < 7) return 'week'; // Цього тижня
        return 'future'; // В майбутньому
    } catch (error) {
        console.error('Error getting reminder status:', error);
        return null;
    }
}

function getReminderIcon(status) {
    switch (status) {
        case 'urgent':
            return '🚨';
        case 'soon':
            return '⚡';
        case 'today':
            return '⏰';
        case 'week':
            return '📅';
        case 'future':
            return '🗓️';
        case 'expired':
            return '⏱️';
        default:
            return '🔔';
    }
}

// Визначення чи нотатка постійно на нагадуванні
function isNotePinned(note) {
    if (!note || !note.reminder_time) return false;

    try {
        const reminderDate = new Date(note.reminder_time);
        const now = new Date();

        // Якщо нагадування є і час ще не настав
        return reminderDate > now;
    } catch (error) {
        console.error('Error checking if note is pinned:', error);
        return false;
    }
}

// Екранування HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Ініціалізація обробників подій
function initEventHandlers() {
    // Обробники подій для модального вікна нотатки
    if (addNoteBtn) {
        addNoteBtn.addEventListener('click', openCreateModal);
    }
    if (closeModal) closeModal.addEventListener('click', closeModalHandler);
    if (cancelNote) cancelNote.addEventListener('click', closeModalHandler);
    if (saveNote) saveNote.addEventListener('click', saveNoteHandler);

    // Закриття модального вікна при кліку поза ним
    if (noteModal) {
        noteModal.addEventListener('click', (e) => {
            if (e.target === noteModal) {
                closeModalHandler();
            }
        });
    }

    // Закриття модального вікна по Escape
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && noteModal && noteModal.classList.contains('active')) {
            closeModalHandler();
        }
    });

    // Profile modal handlers
    if (profileBtn && profileModal) {
        profileBtn.addEventListener('click', (e) => {
            e.preventDefault();
            profileModal.classList.add('active');
            hideAddButton(); // Приховуємо кнопку додавання
            updateProfileUI(); // Оновлюємо дані при відкритті
            // focus on close for keyboard
            setTimeout(() => { const b = profileModal.querySelector('#close-profile-modal'); if (b) b.focus(); }, 80);
        });
    }
    if (closeProfileModal) {
        closeProfileModal.addEventListener('click', () => {
            profileModal.classList.remove('active');
            showAddButton(); // Показуємо кнопку додавання
        });
    }
    if (closeProfileAction) {
        closeProfileAction.addEventListener('click', () => {
            profileModal.classList.remove('active');
            showAddButton(); // Показуємо кнопку додавання
        });
    }
    if (showAuthCodeBtn) {
        showAuthCodeBtn.addEventListener('click', () => {
            profileModal.classList.remove('active');
            forceShowAuthPrompt();
        });
    }
    if (logoutBtn) {
        logoutBtn.addEventListener('click', () => {
            clearUserData();
            location.reload();
        });
    }

    // Sync button handler
    const syncBtn = document.getElementById('sync-btn');
    if (syncBtn) {
        syncBtn.addEventListener('click', syncWithChannel);
    }

    // Auth modal handlers
    if (authViaTgBtn) {
        authViaTgBtn.style.display = 'none'; // We replace this with dynamic content
    }

    // Віброфідбек при кліку (якщо підтримується)
    if (tg.HapticFeedback && typeof tg.HapticFeedback.impactOccurred === 'function' && tg.isVersionAtLeast && tg.isVersionAtLeast('6.1')) {
        if (addNoteBtn) {
            addNoteBtn.addEventListener('click', () => {
                tg.HapticFeedback.impactOccurred('light');
            });
        }
    }
    
    // Add ripple effect
    if (addNoteBtn) {
        addRipple(addNoteBtn);
    }
}

// Обробка зміни розміру екрану
window.addEventListener('resize', () => {
    // Адаптація під різні ширини
    const width = window.innerWidth;
    if (width >= 768) {
        // Десктоп версія
        document.body.classList.add('desktop');
    } else {
        document.body.classList.remove('desktop');
    }
});

// Слухаємо зміни теми від Telegram
tg.onEvent('themeChanged', applyTelegramTheme);

// Додатковий легкий ripple для FAB
function addRipple(el) {
    if (!el) {
        console.warn('addRipple: element is null or undefined');
        return;
    }
    el.addEventListener('click', (e) => {
        const circle = document.createElement('span');
        const diameter = Math.max(el.clientWidth, el.clientHeight);
        const radius = diameter / 2;
        circle.style.width = circle.style.height = `${diameter}px`;
        circle.style.left = `${e.clientX - el.getBoundingClientRect().left - radius}px`;
        circle.style.top = `${e.clientY - el.getBoundingClientRect().top - radius}px`;
        circle.classList.add('ripple');
        const ripple = el.getElementsByClassName('ripple')[0];
        if (ripple) {
            ripple.remove();
        }
        el.appendChild(circle);
    });
}

// --- Hide floating add button when any modal is open ---

// --- Auth prompt logic ---
function isUserAuthed() {
    return !!localStorage.getItem('auth_user_id');
}

function showAuthPrompt() {
    console.log('showAuthPrompt() викликана');
    if (!authModal) {
        console.error('authModal не знайдено!');
        return;
    }
    console.log('Додаю клас active до authModal');
    authModal.classList.add('active');
    hideAddButton(); // Приховуємо кнопку додавання
    console.log('Викликаю initAuthFlow()');
    initAuthFlow();
}

function hideAuthPrompt() {
    if (!authModal) return;
    authModal.classList.remove('active');
    showAddButton(); // Показуємо кнопку додавання
    stopAuthPolling();
}

let authPollInterval = null;

function initAuthFlow() {
    console.log('initAuthFlow() викликана');
    const modalBody = authModal.querySelector('.modal-body');
    if (!modalBody) {
        console.error('modalBody не знайдено в authModal');
        return;
    }
    console.log('Показую повідомлення про генерацію коду');
    modalBody.innerHTML = `
        <div class="auth-loading">
            <p>Генеруємо код авторизації...</p>
        </div>
    `;
    
    fetch('/api/auth/init', { method: 'POST' })
        .then(res => res.json())
        .then(data => {
            const code = data.code;
            modalBody.innerHTML = `
                <div class="auth-code-container" style="text-align: center;">
                    <p>Надішліть цей код боту:</p>
                    <div class="auth-code" style="font-size: 2em; font-weight: bold; margin: 15px 0; letter-spacing: 5px; color: var(--accent);">${code}</div>
                    <p class="muted">Або натисніть кнопку нижче</p>
                    <a href="https://t.me/notepilkbot?start=${code}" target="_blank" class="btn btn-primary" style="display: inline-block; margin-top: 10px; text-decoration: none;">Відкрити Бота</a>
                </div>
            `;
            
            // Update link with real bot username if available
            // For now user has to copy code or we need bot username in config
            
            startAuthPolling(code);
        })
        .catch(err => {
            modalBody.innerHTML = `<p style="color:red">Помилка з'єднання з сервером</p>`;
        });
}

function startAuthPolling(code) {
    if (authPollInterval) clearInterval(authPollInterval);
    
    authPollInterval = setInterval(() => {
        fetch(`/api/auth/status?code=${code}`)
            .then(res => res.json())
            .then(data => {
                if (data.status === 'authenticated' && data.user_id) {
                    clearInterval(authPollInterval);
                    localStorage.setItem('auth_user_id', data.user_id);
                    
                    // Зберігаємо дані користувача з Telegram
                    if (data.user_data) {
                        localStorage.setItem('telegram_user_data', JSON.stringify(data.user_data));
                    }
                    
                    toast.success('Успішна авторизація!');
                    hideAuthPrompt();
                    // Показуємо кнопку додавання
                    if (addNoteBtn) addNoteBtn.style.display = '';
                    
                    // Оновлюємо дані користувача після авторизації
                    refreshUserData().then(() => {
                        loadNotes(); // Reload notes for the new user
                        updateProfileUI(); // Оновлюємо профіль
                    });
                }
            });
    }, 2000);
}

function stopAuthPolling() {
    if (authPollInterval) clearInterval(authPollInterval);
}

function updateProfileUI() {
    if (!profileModal) return;
    
    const userData = getUserData();
    const displayName = getUserDisplayName();
    const subtitle = getUserSubtitle();
    const avatar = getUserAvatar();
    
    console.log('Оновлення профілю - userData:', userData);
    console.log('Оновлення профілю - photo_url:', userData?.photo_url);
    
    // Оновлюємо аватар в головному інтерфейсі
    const headerAvatar = document.querySelector('#profile-btn .avatar');
    if (headerAvatar) {
        if (userData?.photo_url) {
            // Використовуємо наш безпечний API ендпоінт
            const photoUrl = `/api/user/photo?user_id=${userData.id}`;
            console.log('Пробуємо завантажити фото:', photoUrl);
            headerAvatar.innerHTML = `<img src="${photoUrl}" alt="${avatar}" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;" onerror="console.error('\u041f\u043e\u043c\u0438\u043b\u043a\u0430 \u0437\u0430\u0432\u0430\u043d\u0442\u0430\u0436\u0435\u043d\u043d\u044f \u0444\u043e\u0442\u043e:', this.src); this.style.display='none'; this.nextSibling.style.display='inline-block';" /><span style="display:none;">${avatar}</span>`;
        } else {
            console.log('Фото не знайдено, використовуємо літеру:', avatar);
            headerAvatar.textContent = avatar;
        }
    }
    
    // Оновлюємо профіль в модальному вікні
    const profileAvatarLarge = profileModal.querySelector('.profile-avatar-large');
    const profileName = profileModal.querySelector('.profile-name');
    const profileSub = profileModal.querySelector('.profile-sub');
    
    if (profileAvatarLarge) {
        if (userData?.photo_url) {
            // Використовуємо наш безпечний API ендпоінт
            const photoUrl = `/api/user/photo?user_id=${userData.id}`;
            profileAvatarLarge.innerHTML = `<img src="${photoUrl}" alt="${avatar}" style="width: 80px; height: 80px; border-radius: 50%; object-fit: cover;" onerror="this.style.display='none'; this.nextSibling.style.display='flex';" /><span style="display:none; width: 80px; height: 80px; border-radius: 50%; background: var(--accent); color: white; align-items: center; justify-content: center; font-size: 2rem; font-weight: bold;">${avatar}</span>`;
        } else {
            profileAvatarLarge.textContent = avatar;
        }
    }
    
    if (profileName) {
        profileName.textContent = displayName;
    }
    
    if (profileSub) {
        profileSub.textContent = subtitle;
        
        // Додаємо інформацію про преміум
        if (userData?.is_premium) {
            profileSub.textContent += ' ⭐';
        }
    }
    
    console.log('Профіль оновлено:', { displayName, subtitle, avatar, userData });
}

function setupTextareaFeatures() {
    const fullscreenBtn = document.getElementById('fullscreen-btn');
    if (fullscreenBtn) {
        fullscreenBtn.addEventListener('click', openFullscreenEditor);
    }
}

function openFullscreenEditor() {
    const textarea = document.getElementById('note-content');
    if (!textarea) return;

    const currentValue = textarea.value;
    
    // Створюємо повноекранний редактор
    const fullscreenEditor = document.createElement('div');
    fullscreenEditor.className = 'fullscreen-editor';
    fullscreenEditor.innerHTML = `
        <div class="fullscreen-editor-header">
            <h3 class="fullscreen-editor-title">Редагування тексту нотатки</h3>
            <div class="fullscreen-editor-actions">
                <button class="btn-exit-fullscreen" id="exit-fullscreen">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                        <path d="M5 16h3v3h2v-5H5v2zm3-8H5v2h5V5H8v3zm6 11h2v-3h3v-2h-5v5zm2-11V5h-2v5h5V8h-3z"/>
                    </svg>
                    Згорнути
                </button>
            </div>
        </div>
        <div class="fullscreen-editor-content">
            <textarea class="fullscreen-textarea" placeholder="Текст нотатки" maxlength="2000">${currentValue}</textarea>
        </div>
    `;
    
    document.body.appendChild(fullscreenEditor);
    
    const fullscreenTextarea = fullscreenEditor.querySelector('.fullscreen-textarea');
    const exitBtn = fullscreenEditor.querySelector('#exit-fullscreen');
    
    // Фокус на textarea
    fullscreenTextarea.focus();
    
    // Обробник виходу
    function exitFullscreen() {
        textarea.value = fullscreenTextarea.value;
        document.body.removeChild(fullscreenEditor);
        textarea.focus();
    }
    
    exitBtn.addEventListener('click', exitFullscreen);
    
    // Вихід по Escape
    function handleKeyDown(e) {
        if (e.key === 'Escape') {
            exitFullscreen();
            document.removeEventListener('keydown', handleKeyDown);
        }
    }
    
    document.addEventListener('keydown', handleKeyDown);
    
    // Обробник форматування тексту у повноекранному режимі
    fullscreenTextarea.addEventListener('keydown', (e) => {
        if (e.ctrlKey || e.metaKey) {
            const key = e.key.toLowerCase();
            let format = null;
            
            switch (key) {
                case 'b':
                    format = 'bold';
                    break;
                case 'i':
                    format = 'italic';
                    break;
                case 'u':
                    format = 'underline';
                    break;
            }
            
            if (format) {
                e.preventDefault();
                applyFormat(fullscreenTextarea, format);
            }
        }
    });
}

// Show prompt on load if not authed
document.addEventListener('DOMContentLoaded', async () => {
    // Спочатку ініціалізуємо DOM елементи
    initDOMElements();
    
    // Ініціалізуємо confirm діалог після DOM
    window.confirmDialog = new ConfirmDialog();
    
    // Ініціалізуємо ImageManager
    imageManager = new ImageManager();
    
    // Ініціалізуємо функції редагування тексту
    setupTextareaFeatures();
    
    applyTelegramTheme();
    
    const userId = getUserId();
    console.log('DOMContentLoaded - getUserId():', userId);
    
    if (!userId) {
        // Обов'язкова авторизація
        console.log('Користувач не авторизований, показую модальне вікно');
        setTimeout(() => {
            console.log('Викликаю showAuthPrompt()');
            showAuthPrompt();
        }, 200);
        // Блокуємо інтерфейс до авторизації
        if (addNoteBtn) addNoteBtn.style.display = 'none';
    } else {
        console.log('Користувач авторизований:', userId);
        
        // Оновлюємо дані користувача з сервера
        await refreshUserData();
        
        loadNotes();
        updateProfileUI(); // Оновлюємо профіль
        
        // Встановлюємо періодичне оновлення даних користувача (кожні 5 хвилин)
        setInterval(async () => {
            await refreshUserData();
            updateProfileUI();
        }, 5 * 60 * 1000); // 5 хвилин
    }
    
    // Ініціалізуємо обробники подій після завантаження DOM
    initEventHandlers();
    
    // Ініціалізуємо color picker
    initColorPicker();
    
    // Ініціалізуємо форматування тексту
    initTextFormatting();
    
    // Ініціалізуємо нагадування
    initReminderSettings();
});

if (authViaTgBtn) {
    authViaTgBtn.style.display = 'none'; // We replace this with dynamic content
}

// Функція для ручного показу авторизації
function forceShowAuthPrompt() {
    // Очищаємо localStorage для повторної авторизації
    localStorage.removeItem('auth_user_id');
    localStorage.removeItem('telegram_user_data');
    showAuthPrompt();
}

// Додаємо глобальну функцію для тестування
window.forceShowAuthPrompt = forceShowAuthPrompt;
window.clearUserData = function() {
    localStorage.removeItem('auth_user_id');
    localStorage.removeItem('telegram_user_data');
    location.reload();
};

// Система toast повідомлень
class ToastManager {
    constructor() {
        this.container = document.getElementById('toast-container');
        if (!this.container) {
            // Створюємо контейнер якщо його немає
            this.container = document.createElement('div');
            this.container.id = 'toast-container';
            this.container.className = 'toast-container';
            document.body.appendChild(this.container);
        }
        this.toasts = [];
    }

    show(message, type = 'info', title = '', duration = 4000) {
        const toastId = 'toast-' + Date.now() + Math.random();
        
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.id = toastId;
        
        const closeBtn = document.createElement('button');
        closeBtn.className = 'toast-close';
        closeBtn.innerHTML = '×';
        closeBtn.onclick = () => this.hide(toastId);
        
        const content = document.createElement('div');
        content.className = 'toast-content';
        
        if (title) {
            const titleEl = document.createElement('div');
            titleEl.className = 'toast-title';
            titleEl.textContent = title;
            content.appendChild(titleEl);
        }
        
        const messageEl = document.createElement('div');
        messageEl.className = 'toast-message';
        messageEl.textContent = message;
        content.appendChild(messageEl);
        
        // Progress bar для автоматичного закриття
        const progress = document.createElement('div');
        progress.className = 'toast-progress';
        progress.style.width = '100%';
        
        toast.appendChild(closeBtn);
        toast.appendChild(content);
        toast.appendChild(progress);
        
        this.container.appendChild(toast);
        
        // Анімація появи
        setTimeout(() => {
            toast.classList.add('show');
        }, 10);
        
        // Анімація progress bar
        setTimeout(() => {
            progress.style.transition = `width ${duration}ms linear`;
            progress.style.width = '0%';
        }, 50);
        
        // Автоматичне приховання
        const timeoutId = setTimeout(() => {
            this.hide(toastId);
        }, duration);
        
        // Зберігаємо референс
        this.toasts.push({
            id: toastId,
            element: toast,
            timeoutId: timeoutId
        });
        
        return toastId;
    }

    hide(toastId) {
        const toastIndex = this.toasts.findIndex(t => t.id === toastId);
        if (toastIndex === -1) return;
        
        const toast = this.toasts[toastIndex];
        
        // Очищаємо timeout
        clearTimeout(toast.timeoutId);
        
        // Анімація зникнення
        toast.element.style.animation = 'toastSlideOut 0.3s ease forwards';
        
        setTimeout(() => {
            if (toast.element.parentNode) {
                toast.element.parentNode.removeChild(toast.element);
            }
            this.toasts.splice(toastIndex, 1);
        }, 300);
    }

    success(message, title = 'Успішно') {
        return this.show(message, 'success', title);
    }

    error(message, title = 'Помилка') {
        return this.show(message, 'error', title);
    }

    info(message, title = '') {
        return this.show(message, 'info', title);
    }
}

// Ініціалізуємо toast менеджер
const toast = new ToastManager();

// Кастомний confirm діалог
class ConfirmDialog {
    constructor() {
        this.overlay = document.getElementById('confirm-overlay');
        this.titleEl = document.getElementById('confirm-title');
        this.messageEl = document.getElementById('confirm-message');
        this.cancelBtn = document.getElementById('confirm-cancel');
        this.okBtn = document.getElementById('confirm-ok');
        this.isOpen = false;
        this.resolve = null;
        
        this.overlay.addEventListener('click', (e) => {
            if (e.target === this.overlay) {
                this._close(false);
            }
        });
        
        // ESC для закриття
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isOpen) {
                this._close(false);
            }
        });
    }
    
    show(message, title = 'Підтвердження') {
        return new Promise((resolve) => {
            // Якщо попередній діалог ще відкритий, закриваємо його з false
            if (this.resolve) {
                this.resolve(false);
            }
            
            this.titleEl.textContent = title;
            this.messageEl.textContent = message;
            this.overlay.classList.add('show');
            this.isOpen = true;
            this.resolve = resolve;
            hideAddButton(); // Приховуємо кнопку додавання
            
            // Очищуємо попередні слухачі для обох кнопок
            const newOkBtn = this.okBtn.cloneNode(true);
            const newCancelBtn = this.cancelBtn.cloneNode(true);
            
            this.okBtn.parentNode.replaceChild(newOkBtn, this.okBtn);
            this.cancelBtn.parentNode.replaceChild(newCancelBtn, this.cancelBtn);
            
            this.okBtn = newOkBtn;
            this.cancelBtn = newCancelBtn;
            
            this.okBtn.addEventListener('click', () => this._close(true));
            this.cancelBtn.addEventListener('click', () => this._close(false));
        });
    }
    
    _close(result) {
        this.overlay.classList.remove('show');
        this.isOpen = false;
        showAddButton(); // Показуємо кнопку додавання при закритті
        
        if (this.resolve) {
            const resolveTemp = this.resolve;
            this.resolve = null;
            resolveTemp(result);
        }
    }
    
    hide() {
        this._close(false);
    }
}

// Ініціалізуємо confirm діалог
let confirmDialog;

// Додаємо глобальні функції для тестування
window.toast = toast;
window.testToast = function() {
    toast.success('Тест успішного повідомлення!');
    setTimeout(() => toast.error('Тест помилки'), 1000);
    setTimeout(() => toast.info('Інформаційне повідомлення', 'Інформація'), 2000);
};

// Функція синхронізації з каналом
async function syncWithChannel() {
    const syncBtn = document.getElementById('sync-btn');
    if (!syncBtn) return;
    
    try {
        // Показуємо індикатор завантаження
        syncBtn.innerHTML = '<span>⏳</span>';
        syncBtn.disabled = true;
        
        const response = await fetch('/api/sync', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        if (response.ok) {
            const result = await response.json();
            console.log('Синхронізація завершена:', result);
            
            // Показуємо результат
            syncBtn.innerHTML = '<span>✅</span>';
            setTimeout(() => {
                syncBtn.innerHTML = '<span>🔄</span>';
                syncBtn.disabled = false;
            }, 2000);
            
            // Перезавантажуємо нотатки
            loadNotes();
            
            // Показуємо повідомлення користувачу
            if (result.notes_count > 0) {
                toast.success(`Синхронізовано ${result.notes_count} нотаток з каналу`, 'Синхронізація завершена');
            } else {
                toast.info('Немає нових нотаток для синхронізації', 'Синхронізація');
            }
        } else {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
    } catch (error) {
        console.error('Помилка синхронізації:', error);
        
        // Показуємо помилку
        syncBtn.innerHTML = '<span>❌</span>';
        setTimeout(() => {
            syncBtn.innerHTML = '<span>🔄</span>';
            syncBtn.disabled = false;
        }, 2000);
        
        toast.error(`Не вдалося синхронізувати: ${error.message}`, 'Помилка синхронізації');
    }
}

// Image Manager Class
class ImageManager {
    constructor() {
        this.images = [];
        this.container = null;
        this.uploadInput = null;
        this.currentNoteId = null;
        
        this.initializeElements();
        this.attachEvents();
    }
    
    initializeElements() {
        this.container = document.getElementById('image-container');
        this.uploadInput = document.getElementById('image-upload');
        
        // Ініціалізуємо з порожньою галереєю
        if (this.container) {
            this.container.innerHTML = this.getEmptyGalleryHTML();
            
            // Додаємо обробники для drag & drop
            this.container.addEventListener('dragover', (e) => this.handleDragOver(e));
            this.container.addEventListener('dragleave', (e) => this.handleDragLeave(e));
            this.container.addEventListener('drop', (e) => this.handleDrop(e));
        }
    }
    
    attachEvents() {
        // Обробник кнопки додавання зображення
        const imageBtn = document.querySelector('.btn-add-image');
        if (imageBtn) {
            imageBtn.addEventListener('click', () => this.openImageDialog());
        }
        
        // Обробник вибору файлів
        if (this.uploadInput) {
            this.uploadInput.addEventListener('change', (e) => this.handleFileSelect(e));
        }
    }
    
    handleDragOver(e) {
        e.preventDefault();
        this.container.classList.add('drag-over');
    }
    
    handleDragLeave(e) {
        if (!this.container.contains(e.relatedTarget)) {
            this.container.classList.remove('drag-over');
        }
    }
    
    handleDrop(e) {
        e.preventDefault();
        this.container.classList.remove('drag-over');
        
        const files = Array.from(e.dataTransfer.files).filter(file => 
            file.type.startsWith('image/')
        );
        
        if (files.length > 0) {
            this.uploadFiles(files);
        }
    }
    
    openImageDialog() {
        this.uploadInput.click();
    }
    
    handleFileSelect(e) {
        const files = Array.from(e.target.files);
        this.uploadFiles(files);
        e.target.value = ''; // Очищаємо input
    }
    
    async uploadFiles(files) {
        const userId = getUserId();
        if (!userId) {
            window.toast.error('Потрібна авторизація для завантаження зображень');
            return;
        }
        
        for (const file of files) {
            await this.uploadSingleFile(file, userId);
        }
    }
    
    async uploadSingleFile(file, userId) {
        // Створюємо тимчасовий елемент
        const imageElement = this.createImageElement(null, true);
        
        try {
            const formData = new FormData();
            formData.append('file', file);
            
            const response = await fetch(`/api/images/upload?user_id=${userId}`, {
                method: 'POST',
                body: formData
            });
            
            if (response.ok) {
                const result = await response.json();
                
                // Оновлюємо елемент з реальними даними
                this.updateImageElement(imageElement, result);
                
                // Додаємо до масиву зображень
                this.images.push({
                    file_id: result.file_id,
                    filename: result.filename,
                    size: result.size,
                    width: imageElement.offsetWidth,
                    height: imageElement.offsetHeight,
                    position: this.images.length
                });
                
                window.toast.success(`Зображення "${result.filename}" завантажено`);
            } else {
                throw new Error(`Помилка завантаження: ${response.status}`);
            }
        } catch (error) {
            console.error('Помилка завантаження зображення:', error);
            window.toast.error(`Помилка завантаження: ${error.message}`);
            imageElement.remove();
        }
    }
    
    createImageElement(imageData = null, loading = false) {
        const item = document.createElement('div');
        item.className = 'gallery-image';
        
        if (loading) {
            item.classList.add('loading');
        } else {
            const img = document.createElement('img');
            img.src = `/api/images/${imageData.file_id}`;
            img.alt = imageData.filename;
            
            const controls = document.createElement('div');
            controls.className = 'image-controls';
            
            const expandBtn = document.createElement('button');
            expandBtn.className = 'image-control-btn expand';
            expandBtn.innerHTML = '⤢';
            expandBtn.onclick = (e) => {
                e.stopPropagation();
                this.viewImage(imageData);
            };
            
            const deleteBtn = document.createElement('button');
            deleteBtn.className = 'image-control-btn delete';
            deleteBtn.innerHTML = '×';
            deleteBtn.onclick = (e) => {
                e.stopPropagation();
                this.removeImage(item, imageData);
            };
            
            controls.appendChild(expandBtn);
            controls.appendChild(deleteBtn);
            
            item.appendChild(img);
            item.appendChild(controls);
            
            // Клік на зображення для перегляду
            item.addEventListener('click', () => this.viewImage(imageData));
        }
        
        this.container.appendChild(item);
        this.updateGalleryState();
        
        return item;
    }
    
    updateGalleryState() {
        if (this.images.length > 0) {
            this.container.classList.add('has-images');
        } else {
            this.container.classList.remove('has-images');
        }
    }
    
    viewImage(imageData) {
        // Відкриваємо зображення в повноекранному режимі
        const overlay = document.createElement('div');
        overlay.className = 'image-viewer-overlay';
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            background: rgba(0,0,0,0.9);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10000;
            cursor: pointer;
        `;
        
        const img = document.createElement('img');
        img.src = `/api/images/${imageData.file_id}`;
        img.style.cssText = `
            max-width: 90vw;
            max-height: 90vh;
            object-fit: contain;
            border-radius: 8px;
        `;
        
        overlay.appendChild(img);
        document.body.appendChild(overlay);
        
        overlay.addEventListener('click', () => {
            document.body.removeChild(overlay);
        });
    }
    
    updateImageElement(element, imageData) {
        element.classList.remove('loading');
        element.innerHTML = '';
        
        const img = document.createElement('img');
        img.src = `/api/images/${imageData.file_id}`;
        img.alt = imageData.filename;
        
        const controls = document.createElement('div');
        controls.className = 'image-controls';
        
        const expandBtn = document.createElement('button');
        expandBtn.className = 'image-control-btn expand';
        expandBtn.innerHTML = '⤢';
        expandBtn.onclick = (e) => {
            e.stopPropagation();
            this.viewImage(imageData);
        };
        
        const deleteBtn = document.createElement('button');
        deleteBtn.className = 'image-control-btn delete';
        deleteBtn.innerHTML = '×';
        deleteBtn.onclick = (e) => {
            e.stopPropagation();
            this.removeImage(element, imageData);
        };
        
        controls.appendChild(expandBtn);
        controls.appendChild(deleteBtn);
        
        element.appendChild(img);
        element.appendChild(controls);
        
        // Клік на зображення для перегляду
        element.addEventListener('click', () => this.viewImage(imageData));
    }
    
    removeImage(element, imageData) {
        // Видаляємо з масиву
        this.images = this.images.filter(img => img.file_id !== imageData.file_id);
        
        // Видаляємо елемент
        element.remove();
        
        // Оновлюємо стан галереї
        this.updateGalleryState();
        
        window.toast.info('Зображення видалено');
    }
    
    clear() {
        this.images = [];
        this.container.innerHTML = this.getEmptyGalleryHTML();
        this.updateGalleryState();
    }
    
    getEmptyGalleryHTML() {
        return `
            <div class="gallery-drop-zone">
                <div class="drop-zone-content">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="currentColor" style="opacity: 0.3;">
                        <path d="M21 19V5c0-1.1-.9-2-2-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z"/>
                    </svg>
                    <p>Перетягніть зображення сюди або натисніть "Додати фото"</p>
                </div>
            </div>
        `;
    }
    
    loadImages(images) {
        this.clear();
        
        if (images && images.length > 0) {
            images.forEach(imageData => {
                this.createImageElement(imageData);
                this.images.push(imageData);
            });
        }
    }
    
    getImages() {
        // Простіше зберігання без позицій та розмірів
        return this.images.map(img => ({
            file_id: img.file_id,
            filename: img.filename,
            size: img.size
        }));
    }
}

// Ініціалізуємо ImageManager
let imageManager;

