// ==================== HYPRDESK · VERSIONES ====================
(() => {
    const REPO = 'https://github.com/Besori-Company/HyprDesk';
    const INSTALADOR = 'curl -fsSL https://raw.githubusercontent.com/Besori-Company/HyprDesk/main/scripts/install.sh | bash';

    function opciones(tag, ultima) {
        const base = `${REPO}/releases/download/${tag}`;
        const lista = [];
        if (ultima) {
            lista.push({
                texto: 'Instalador',
                cmd: INSTALADOR,
                nota: 'Funciona en cualquier distro.',
            });
        }
        lista.push({
            texto: 'Ubuntu',
            cmd: `curl -LO ${base}/hyprdesk_amd64.deb\nsudo dpkg -i hyprdesk_amd64.deb`,
            nota: 'También vale para Debian.',
        });
        lista.push(ultima ? {
            texto: 'Fedora',
            cmd: 'sudo dnf copr enable besori/hyprdesk\nsudo dnf install hyprdesk',
            nota: 'Se actualiza con sudo dnf upgrade.',
        } : {
            texto: 'Fedora',
            cmd: `sudo dnf install ${base}/hyprdesk_x86_64.rpm`,
            nota: 'Si tienes una versión más nueva, usa downgrade en vez de install.',
        });
        lista.push({
            texto: 'Binario',
            cmd: `curl -Lo hyprdesk ${base}/hyprdesk-linux-x86_64\nchmod +x hyprdesk\n./hyprdesk`,
            nota: 'En ARM, cambia x86_64 por aarch64.',
        });
        return lista;
    }

    document.querySelectorAll('.hv-instalar').forEach(caja => {
        const tag = caja.dataset.version;
        const lista = opciones(tag, caja.hasAttribute('data-ultima'));

        caja.innerHTML = `
            <div class="hd-install__terminal">
                <div class="hd-install__topbar">
                    <div class="hd-install__dots"><span></span><span></span><span></span></div>
                    <div class="hv-pestanas" role="tablist" aria-label="Cómo instalar HyprDesk ${tag}">
                        ${lista.map((o, i) => `<button type="button" role="tab" class="hv-pestana" aria-selected="${i === 0}">${o.texto}</button>`).join('')}
                    </div>
                    <button class="hd-install__copy" aria-label="Copiar comando" title="Copiar">
                        <svg class="hd-install__copy-ico" viewBox="0 0 24 24"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
                        <span class="hd-install__copy-msg">Copiado</span>
                    </button>
                </div>
                <pre class="hd-install__code"><code></code></pre>
            </div>
            <p class="hv-instalar__nota"></p>
        `;

        const code = caja.querySelector('code');
        const nota = caja.querySelector('.hv-instalar__nota');
        const pestanas = caja.querySelectorAll('.hv-pestana');

        function elegir(i) {
            pestanas.forEach((p, j) => p.setAttribute('aria-selected', String(i === j)));
            code.textContent = lista[i].cmd;
            nota.textContent = lista[i].nota;
        }

        pestanas.forEach((p, i) => p.addEventListener('click', () => elegir(i)));
        elegir(0);
    });

    function abrirAncla() {
        const id = decodeURIComponent(location.hash.slice(1));
        const destino = id && document.getElementById(id);
        if (destino && destino.tagName === 'DETAILS') {
            destino.open = true;
            destino.scrollIntoView({ block: 'start' });
        }
    }

    window.addEventListener('hashchange', abrirAncla);
    abrirAncla();
})();
