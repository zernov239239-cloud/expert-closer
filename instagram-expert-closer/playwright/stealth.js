// Скрипт для обхода обнаружения автоматизации

// Скрываем webdriver
Object.defineProperty(navigator, 'webdriver', {
    get: () => undefined
});

// Скрываем chrome
Object.defineProperty(navigator, 'chrome', {
    get: () => ({
        runtime: {}
    })
});

// Скрываем plugins
Object.defineProperty(navigator, 'plugins', {
    get: () => [1, 2, 3, 4, 5]
});

// Скрываем languages
Object.defineProperty(navigator, 'languages', {
    get: () => ['en-US', 'en']
});

// Переопределяем permissions
const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) => (
    parameters.name === 'notifications' ?
        Promise.resolve({ state: Notification.permission }) :
        originalQuery(parameters)
);

// Скрываем headless
Object.defineProperty(navigator, 'platform', {
    get: () => 'Win32'
});

Object.defineProperty(navigator, 'hardwareConcurrency', {
    get: () => 8
});

Object.defineProperty(navigator, 'deviceMemory', {
    get: () => 8
});