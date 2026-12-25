// Получаем настройки анимаций из data-атрибутов body
const animationSettings = {
    snowflakesEnabled: document.body.dataset.snowflakesEnabled === 'true',
    snowflakesCount: parseInt(document.body.dataset.snowflakesCount) || 50,
    lightsEnabled: document.body.dataset.lightsEnabled === 'true',
    pulseAnimation: document.body.dataset.pulseAnimation === 'true',
    fallSpeedMin: parseInt(document.body.dataset.fallSpeedMin) || 5,
    fallSpeedMax: parseInt(document.body.dataset.fallSpeedMax) || 10
};

// Применяем настройки
if (!animationSettings.lightsEnabled) {
    const lights = document.querySelector('.christmas-lights');
    if (lights) lights.classList.add('lights-disabled');
}

if (!animationSettings.pulseAnimation) {
    const logoIcon = document.querySelector('.logo-icon');
    if (logoIcon) logoIcon.classList.add('pulse-disabled');
}

// Создание снежинок
function createSnowflakes() {
    if (!animationSettings.snowflakesEnabled) return;
    
    const snowflakesContainer = document.querySelector('.snowflakes');
    const snowflakeSymbols = ['❄', '❅', '❆'];
    
    for (let i = 0; i < animationSettings.snowflakesCount; i++) {
        const snowflake = document.createElement('div');
        snowflake.className = 'snowflake';
        snowflake.textContent = snowflakeSymbols[Math.floor(Math.random() * snowflakeSymbols.length)];
        snowflake.style.left = Math.random() * 100 + '%';
        
        const duration = Math.random() * (animationSettings.fallSpeedMax - animationSettings.fallSpeedMin) + animationSettings.fallSpeedMin;
        snowflake.style.animationDuration = duration + 's';
        snowflake.style.animationDelay = Math.random() * 5 + 's';
        snowflake.style.fontSize = (Math.random() * 20 + 10) + 'px';
        snowflake.style.opacity = Math.random() * 0.6 + 0.4;
        snowflakesContainer.appendChild(snowflake);
    }
}

document.addEventListener('DOMContentLoaded', function() {
    createSnowflakes();
    console.log('Сайт Военной полиции загружен! С Новым Годом!');
});