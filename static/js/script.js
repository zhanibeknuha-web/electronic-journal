// Электрондық журнал — Университеттік портал клиенттік логикасы

document.addEventListener('DOMContentLoaded', () => {
    // 1. Мобильді навигациялық мәзірді ашу/жабу (Top Nav Hamburger)
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const portalNav = document.getElementById('portalNav');

    if (mobileMenuBtn && portalNav) {
        mobileMenuBtn.addEventListener('click', () => {
            portalNav.classList.toggle('mobile-active');
        });

        // Басқа аймақты басқан кезде мобильді мәзірді жабу
        document.addEventListener('click', (e) => {
            if (!mobileMenuBtn.contains(e.target) && !portalNav.contains(e.target)) {
                portalNav.classList.remove('mobile-active');
            }
        });
    }

    // 2. Хабарламаларды (Flash alerts) 4 секундтан кейін автоматты түрде жабу
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.4s ease';
            setTimeout(() => alert.remove(), 400);
        }, 4000);
    });
});
