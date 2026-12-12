// ==================== HYPRDESK ====================

const lightbox = document.createElement('div');
lightbox.className = 'hd-lightbox';
lightbox.innerHTML = `
    <button class="hd-lightbox__cerrar" aria-label="Cerrar">
        <svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
    </button>
    <img class="hd-lightbox__img" src="" alt="">
`;
document.body.appendChild(lightbox);

const lbImg = lightbox.querySelector('.hd-lightbox__img');

function abrirLightbox(src, alt) {
    lbImg.src = src;
    lbImg.alt = alt;
    lightbox.style.display = 'flex';
    requestAnimationFrame(() => lightbox.classList.add('hd-lightbox--visible'));
    document.body.style.overflow = 'hidden';
}

function cerrarLightbox() {
    lightbox.classList.remove('hd-lightbox--visible');
    setTimeout(() => {
        lightbox.style.display = 'none';
        document.body.style.overflow = '';
    }, 250);
}

document.querySelectorAll('.hd-feature__media img').forEach(img => {
    img.addEventListener('click', () => abrirLightbox(img.src, img.alt));
});

lightbox.addEventListener('click', e => { if (e.target !== lbImg) cerrarLightbox(); });
lightbox.querySelector('.hd-lightbox__cerrar').addEventListener('click', cerrarLightbox);
document.addEventListener('keydown', e => { if (e.key === 'Escape') cerrarLightbox(); });

document.querySelectorAll('.hd-descargas').forEach(descargas => {
    const toggle = descargas.querySelector('.hd-descargas__toggle');
    const menu = descargas.querySelector('.hd-descargas__menu');
    if (!toggle || !menu) return;

    document.body.appendChild(menu);

    const abierto = () => descargas.classList.contains('is-open');

    let haciaArriba = false;

    // En versiones anteriores se abre hacia arriba si abajo no cabe
    function elegirLado() {
        const r = toggle.getBoundingClientRect();
        const abajo = window.innerHeight - r.bottom;
        haciaArriba = descargas.closest('.hv-fila') !== null
            && abajo < menu.offsetHeight + 16 && r.top > abajo;
    }

    function colocar() {
        const r = toggle.getBoundingClientRect();
        menu.style.top = `${haciaArriba ? r.top - menu.offsetHeight - 8 : r.bottom + 8}px`;
        menu.style.left = `${Math.min(r.left, window.innerWidth - menu.offsetWidth - 16)}px`;
        menu.style.minWidth = `${r.width}px`;
    }

    function abrir(si) {
        descargas.classList.toggle('is-open', si);
        menu.classList.toggle('is-open', si);
        toggle.setAttribute('aria-expanded', si ? 'true' : 'false');
        if (si) {
            elegirLado();
            colocar();
        }
    }

    toggle.addEventListener('click', e => {
        e.stopPropagation();
        abrir(!abierto());
    });

    document.addEventListener('click', e => {
        if (abierto() && !descargas.contains(e.target) && !menu.contains(e.target)) abrir(false);
    });

    document.addEventListener('keydown', e => { if (e.key === 'Escape' && abierto()) abrir(false); });

    window.addEventListener('scroll', () => { if (abierto()) colocar(); }, { passive: true });
    window.addEventListener('resize', () => {
        if (!abierto()) return;
        elegirLado();
        colocar();
    });

    menu.querySelectorAll('.hd-descargas__item').forEach(item => {
        item.addEventListener('click', () => abrir(false));
    });
});

document.querySelectorAll('.hd-install__copy').forEach(boton => {
    boton.addEventListener('click', () => {
        const code = boton.closest('.hd-install__terminal').querySelector('.hd-install__code code');
        navigator.clipboard.writeText(code.textContent).then(() => {
            boton.classList.add('copied');
            setTimeout(() => boton.classList.remove('copied'), 2000);
        });
    });
});
