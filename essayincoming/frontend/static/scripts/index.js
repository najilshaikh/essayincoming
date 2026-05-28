document.addEventListener('DOMContentLoaded', function() {
    setTimeout(() => document.body.classList.add('animated-in'), 30);

    // ----- Element references -----
    const form = document.getElementById('upload-form');
    const profileBtn = document.getElementById('profile-button');
    const overlay = document.getElementById('overlay');
    const closeBtn = document.getElementById('settings-close');
    const tabs = document.querySelectorAll('.settings-tab');
    const panels = document.querySelectorAll('.settings-panel');
    const submitBtn = document.getElementById('submit-btn');
    const audioInput = document.getElementById('audio_file');
    const youtubeInput = document.getElementById('youtube_url');
    const clearAudioBtn = document.getElementById('clear-audio');
    const instructionsEl = document.getElementById('instructions');
    const placeholderEl = document.getElementById('animated-placeholder');
    const errorMsg = document.getElementById('error-message');
    const progressContainer = document.getElementById('progress-container');
    const progressFill = document.getElementById('progress-fill');
    const progressPercentage = document.getElementById('progress-percentage');
    const progressStatus = document.getElementById('progress-status');
    const planNameEl = document.getElementById('plan-name');
    const planUsageEl = document.getElementById('plan-usage');
    const upgradeLink = document.getElementById('upgrade-link');
    const profileSettingsForm = document.getElementById('profile-settings-form');
    const profileFirstName = document.getElementById('profile-first-name');
    const profileLastName = document.getElementById('profile-last-name');
    const profileEmail = document.getElementById('profile-email');
    const profileSettingsFeedback = document.getElementById('profile-settings-feedback');
    const deleteAccountButton = document.getElementById('delete-account-button');
    const deleteAccountPassword = document.getElementById('delete-account-password');
    const deleteAccountError = document.getElementById('delete-account-error');

    const uploadOptions = document.getElementById('upload-options');
    const ebookEditor = document.getElementById('ebook-editor');
    const editorContent = document.getElementById('ebook-editor-content');
    const editorToolbar = document.getElementById('editor-toolbar');
    const editorSidebarButton = document.getElementById('editor-sidebar-button');
    const sidebarSearch = document.getElementById('sidebar-search');

    const sidebar = document.querySelector('.sidebar');
    const sidebarBackdrop = document.getElementById('sidebar-backdrop');
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const sidebarHandle = document.querySelector('.sidebar-resize-handle');
    const editorShell = document.querySelector('.editor-shell');
    const editorHandle = document.querySelector('.editor-resize-handle');

    let currentEbookId = null;
    let allEbooks = [];
    let isResizingSidebar = false;
    let isResizingEditor = false;
    let saveTimeout;
    let suppressEditorSave = false;

    const toolbarButtons = editorToolbar ? editorToolbar.querySelectorAll('[data-command]') : [];

    function updateVisualViewportOffset() {
        const offsetTop = window.visualViewport ? window.visualViewport.offsetTop : 0;
        document.documentElement.style.setProperty('--visual-viewport-top', `${Math.max(0, offsetTop)}px`);
    }

    updateVisualViewportOffset();
    window.addEventListener('resize', updateVisualViewportOffset);
    window.visualViewport?.addEventListener('resize', updateVisualViewportOffset);
    window.visualViewport?.addEventListener('scroll', updateVisualViewportOffset);

    function setEbookShowing(isShowing) {
        document.body.classList.toggle('ebook-showing', isShowing);
        document.documentElement.classList.toggle('ebook-showing', isShowing);
    }

    function scheduleSave() {
        if (suppressEditorSave || !currentEbookId) return;
        clearTimeout(saveTimeout);
        saveTimeout = setTimeout(function() {
            fetch(`/ebooks/${currentEbookId}`, {
                method: 'PUT',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ content: editor.getHTML() })
            });
        }, 1000);
    }

    let editor = {
        isEditable: true,
        getHTML() {
            return editorContent ? editorContent.innerHTML : '';
        },
        getAttributes() {
            return {};
        },
        isActive() {
            return false;
        },
        commands: {
            setContent(content) {
                if (editorContent) {
                    editorContent.innerHTML = content || '';
                }
            },
        },
        chain() {
            return {
                focus() {
                    editorContent?.focus();
                    return this;
                },
                undo() {
                    document.execCommand('undo');
                    return this;
                },
                redo() {
                    document.execCommand('redo');
                    return this;
                },
                toggleBold() {
                    document.execCommand('bold');
                    return this;
                },
                toggleItalic() {
                    document.execCommand('italic');
                    return this;
                },
                toggleUnderline() {
                    document.execCommand('underline');
                    return this;
                },
                toggleBulletList() {
                    document.execCommand('insertUnorderedList');
                    return this;
                },
                toggleOrderedList() {
                    document.execCommand('insertOrderedList');
                    return this;
                },
                setTextAlign(value) {
                    const commandMap = {
                        left: 'justifyLeft',
                        center: 'justifyCenter',
                        right: 'justifyRight',
                    };
                    document.execCommand(commandMap[value] || 'justifyLeft');
                    return this;
                },
                extendMarkRange() {
                    return this;
                },
                unsetLink() {
                    document.execCommand('unlink');
                    return this;
                },
                setLink(attrs) {
                    document.execCommand('createLink', false, attrs?.href || '');
                    return this;
                },
                setImage(attrs) {
                    document.execCommand('insertImage', false, attrs?.src || '');
                    return this;
                },
                toggleCodeBlock() {
                    document.execCommand('formatBlock', false, 'pre');
                    return this;
                },
                run() {
                    scheduleSave();
                    return true;
                },
            };
        },
    };

    function setEditorContent(content) {
        suppressEditorSave = true;
        editor.commands.setContent(content || '');
        suppressEditorSave = false;
        updateToolbarState();
    }

    async function initializeEditor() {
        if (!editorContent) return;

        try {
            const [
                { Editor },
                { default: StarterKit },
                { default: Underline },
                { default: Link },
                { default: Image },
                { default: TextAlign },
                { default: Table },
                { default: TableRow },
                { default: TableHeader },
                { default: TableCell },
            ] = await Promise.all([
                import('https://esm.sh/@tiptap/core'),
                import('https://esm.sh/@tiptap/starter-kit'),
                import('https://esm.sh/@tiptap/extension-underline'),
                import('https://esm.sh/@tiptap/extension-link'),
                import('https://esm.sh/@tiptap/extension-image'),
                import('https://esm.sh/@tiptap/extension-text-align'),
                import('https://esm.sh/@tiptap/extension-table'),
                import('https://esm.sh/@tiptap/extension-table-row'),
                import('https://esm.sh/@tiptap/extension-table-header'),
                import('https://esm.sh/@tiptap/extension-table-cell'),
            ]);

            editor = new Editor({
                element: editorContent,
                extensions: [
                    StarterKit,
                    Underline,
                    Link.configure({
                        openOnClick: true,
                        autolink: true,
                        defaultProtocol: 'https',
                        HTMLAttributes: {
                            rel: 'noopener noreferrer nofollow',
                            target: '_blank',
                        },
                    }),
                    Image,
                    TextAlign.configure({
                        types: ['heading', 'paragraph'],
                    }),
                    Table.configure({
                        resizable: true,
                    }),
                    TableRow,
                    TableHeader,
                    TableCell,
                ],
                content: '',
                onCreate() {
                    updateToolbarState();
                },
                onUpdate() {
                    updateToolbarState();
                    if (suppressEditorSave || !currentEbookId) return;
                    scheduleSave();
                },
                onSelectionUpdate() {
                    updateToolbarState();
                },
            });
        } catch (error) {
            console.error('Failed to initialize Tiptap editor.', error);
            editorContent.setAttribute('contenteditable', 'true');
            editorContent.setAttribute('role', 'textbox');
            editorContent.setAttribute('aria-multiline', 'true');
            editorContent.classList.add('editor-content--fallback');
            editorContent.addEventListener('input', scheduleSave);
        }

        updateToolbarState();
    }

    function updateToolbarState() {
        if (!editorToolbar) return;

        toolbarButtons.forEach((button) => {
            const { command } = button.dataset;
            let isActive = false;

            switch (command) {
                case 'bold':
                    isActive = editor.isActive('bold');
                    break;
                case 'italic':
                    isActive = editor.isActive('italic');
                    break;
                case 'underline':
                    isActive = editor.isActive('underline');
                    break;
                case 'bulletList':
                    isActive = editor.isActive('bulletList');
                    break;
                case 'orderedList':
                    isActive = editor.isActive('orderedList');
                    break;
                case 'alignLeft':
                    isActive = editor.isActive({ textAlign: 'left' });
                    break;
                case 'alignCenter':
                    isActive = editor.isActive({ textAlign: 'center' });
                    break;
                case 'alignRight':
                    isActive = editor.isActive({ textAlign: 'right' });
                    break;
                case 'link':
                    isActive = editor.isActive('link');
                    break;
                case 'codeBlock':
                    isActive = editor.isActive('codeBlock');
                    break;
                default:
                    isActive = false;
            }

            button.classList.toggle('is-active', isActive);
        });
    }

    function runToolbarCommand(command) {
        if (!editor.isEditable) return;

        switch (command) {
            case 'undo':
                editor.chain().focus().undo().run();
                break;
            case 'redo':
                editor.chain().focus().redo().run();
                break;
            case 'bold':
                editor.chain().focus().toggleBold().run();
                break;
            case 'italic':
                editor.chain().focus().toggleItalic().run();
                break;
            case 'underline':
                editor.chain().focus().toggleUnderline().run();
                break;
            case 'bulletList':
                editor.chain().focus().toggleBulletList().run();
                break;
            case 'orderedList':
                editor.chain().focus().toggleOrderedList().run();
                break;
            case 'alignLeft':
                editor.chain().focus().setTextAlign('left').run();
                break;
            case 'alignCenter':
                editor.chain().focus().setTextAlign('center').run();
                break;
            case 'alignRight':
                editor.chain().focus().setTextAlign('right').run();
                break;
            case 'link': {
                const previousUrl = editor.getAttributes('link').href || '';
                const url = window.prompt('Enter a URL', previousUrl);
                if (url === null) break;
                if (!url.trim()) {
                    editor.chain().focus().extendMarkRange('link').unsetLink().run();
                    break;
                }
                editor.chain().focus().extendMarkRange('link').setLink({ href: url.trim() }).run();
                break;
            }
            case 'image': {
                const url = window.prompt('Paste an image URL');
                if (!url || !url.trim()) break;
                editor.chain().focus().setImage({ src: url.trim() }).run();
                break;
            }
            case 'codeBlock':
                editor.chain().focus().toggleCodeBlock().run();
                break;
            default:
                break;
        }

        updateToolbarState();
    }

    editorToolbar?.addEventListener('click', (event) => {
        const button = event.target.closest('[data-command]');
        if (!button) return;
        runToolbarCommand(button.dataset.command);
    });

    //profile/settings tab in sidebar

    function openSettings() {
        if (!overlay) return;
        if (deleteAccountPassword) {
            deleteAccountPassword.value = '';
        }
        if (deleteAccountError) {
            deleteAccountError.textContent = '';
        }
        overlay.classList.add('open');
        overlay.setAttribute('aria-hidden', 'false');
    }

    function closeSettings() {
        if (!overlay) return;
        overlay.classList.remove('open');
        overlay.setAttribute('aria-hidden', 'true');
    }

    profileBtn?.addEventListener('click', openSettings);
    closeBtn?.addEventListener('click', closeSettings);

    overlay?.addEventListener('click', (e) => {
        if (e.target === overlay) closeSettings();
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closeSettings();
    });

    tabs.forEach((tab) => {
        tab.addEventListener('click', () => {
            const target = tab.dataset.tab;
            tabs.forEach(t => t.classList.remove('is-active'));
            panels.forEach(p => p.classList.remove('is-active'));
            tab.classList.add('is-active');
            document.querySelector(`.settings-panel[data-panel="${target}"]`)?.classList.add('is-active');
        });
    });

    profileSettingsForm?.addEventListener('submit', async (event) => {
        event.preventDefault();
        const firstName = profileFirstName?.value?.trim() || '';
        const lastName = profileLastName?.value?.trim() || '';
        const email = profileEmail?.value?.trim() || '';
        const submitButton = profileSettingsForm.querySelector('button[type="submit"]');

        if (profileSettingsFeedback) {
            profileSettingsFeedback.textContent = '';
            profileSettingsFeedback.classList.remove('is-success');
        }

        if (!firstName || !lastName || !email) {
            if (profileSettingsFeedback) {
                profileSettingsFeedback.textContent = 'First name, last name, and email are required.';
            }
            return;
        }

        const originalText = submitButton?.textContent;
        if (submitButton) {
            submitButton.disabled = true;
            submitButton.textContent = 'Saving...';
        }

        try {
            const res = await fetch('/account/profile', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    first_name: firstName,
                    last_name: lastName,
                    email
                })
            });
            const data = await res.json();
            if (!res.ok || data.error) {
                throw new Error(data.error || 'Unable to save profile.');
            }
            if (profileFirstName) profileFirstName.value = data.first_name || firstName;
            if (profileLastName) profileLastName.value = data.last_name || lastName;
            if (profileEmail) profileEmail.value = data.email || email;
            if (profileSettingsFeedback) {
                profileSettingsFeedback.textContent = data.message || 'Profile updated.';
                profileSettingsFeedback.classList.add('is-success');
            }
        } catch (err) {
            if (profileSettingsFeedback) {
                profileSettingsFeedback.textContent = err.message || 'Unable to save profile.';
            }
        } finally {
            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = originalText;
            }
        }
    });

    deleteAccountButton?.addEventListener('click', async () => {
        const password = deleteAccountPassword?.value?.trim() || '';
        if (deleteAccountError) {
            deleteAccountError.textContent = '';
            deleteAccountError.classList.remove('is-success');
        }
        if (!password) {
            if (deleteAccountError) {
                deleteAccountError.textContent = 'Enter your password to delete this account.';
            }
            deleteAccountPassword?.focus();
            return;
        }
        if (!window.confirm('Delete this account permanently? This removes your login, notes, and Stripe link.')) {
            return;
        }

        const originalText = deleteAccountButton.textContent;
        deleteAccountButton.disabled = true;
        deleteAccountButton.textContent = 'Deleting...';

        try {
            const res = await fetch('/account/delete', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ password })
            });
            const data = await res.json();
            if (!res.ok || data.error) {
                throw new Error(data.error || 'Unable to delete this account.');
            }
            window.location.href = data.redirect_url || '/';
        } catch (err) {
            if (deleteAccountError) {
                deleteAccountError.textContent = err.message || 'Unable to delete this account.';
            }
            deleteAccountButton.disabled = false;
            deleteAccountButton.textContent = originalText;
        }
    });

    // ----- Floating sidebar toggle -----
    function openSidebar() {
        sidebar.classList.add('open');
        sidebarBackdrop.style.display = 'block';
        updateFloatingToggle();
    }

    function closeSidebar() {
        sidebar.classList.remove('open');
        sidebarBackdrop.style.display = 'none';
        updateFloatingToggle();
    }

    function updateFloatingToggle() {
        if (!sidebarToggle) return;
        if (window.innerWidth <= 700 && !sidebar.classList.contains('open')) {
            sidebarToggle.style.display = 'flex';
        } else {
            sidebarToggle.style.display = 'none';
        }
    }

    if (sidebarToggle && sidebarBackdrop) {
        sidebarToggle.addEventListener('click', () => {
            if (sidebar.classList.contains('open')) {
                closeSidebar();
            } else {
                openSidebar();
            }
        });
        sidebarBackdrop.addEventListener('click', closeSidebar);
    }

    editorSidebarButton?.addEventListener('click', () => {
        if (sidebar.classList.contains('open')) {
            closeSidebar();
        } else {
            openSidebar();
        }
    });

    // ----- Sidebar resize -----
    const sidebarWidthStorageKey = 'essayin_sidebar_width';
    const editorWidthStorageKey = 'essayin_editor_width';

    function loadSavedSidebarWidth() {
        if (!sidebar || window.innerWidth <= 700) return;
        const savedWidth = localStorage.getItem(sidebarWidthStorageKey);
        if (!savedWidth) return;
        const widthValue = parseInt(savedWidth, 10);
        if (Number.isFinite(widthValue)) {
            const clampedWidth = Math.max(160, Math.min(widthValue, 400));
            sidebar.style.width = clampedWidth + 'px';
        }
    }

    function saveSidebarWidth(width) {
        localStorage.setItem(sidebarWidthStorageKey, String(width));
    }

    function startResize(e) {
        if (window.innerWidth <= 700) return;
        isResizingSidebar = true;
        document.body.style.cursor = 'ew-resize';
        document.body.style.userSelect = 'none';
        e.preventDefault();
    }

    function resize(e) {
        if (!isResizingSidebar) return;
        e.preventDefault();
        const clientX = e.touches ? e.touches[0].clientX : e.clientX;
        const containerLeft = sidebar.parentElement.getBoundingClientRect().left;
        let newWidth = clientX - containerLeft;
        newWidth = Math.max(160, Math.min(newWidth, 400));
        sidebar.style.width = newWidth + 'px';
    }

    function stopResize() {
        if (!isResizingSidebar) return;
        isResizingSidebar = false;
        document.body.style.cursor = '';
        document.body.style.userSelect = '';
        const currentWidth = parseInt(getComputedStyle(sidebar).width, 10);
        if (Number.isFinite(currentWidth)) {
            saveSidebarWidth(currentWidth);
        }
    }

    function getEditorWidthBounds() {
        const min = 544; // 34rem
        const max = Math.min(1120, Math.floor(window.innerWidth * 0.9));
        return { min, max };
    }

    function loadSavedEditorWidth() {
        if (!editorShell || window.innerWidth <= 700) return;
        const savedWidth = localStorage.getItem(editorWidthStorageKey);
        if (!savedWidth) return;
        const widthValue = parseInt(savedWidth, 10);
        if (!Number.isFinite(widthValue)) return;
        const { min, max } = getEditorWidthBounds();
        editorShell.style.width = Math.max(min, Math.min(widthValue, max)) + 'px';
    }

    function saveEditorWidth(width) {
        localStorage.setItem(editorWidthStorageKey, String(width));
    }

    function startEditorResize(e) {
        if (window.innerWidth <= 700 || !editorShell) return;
        isResizingEditor = true;
        document.body.style.cursor = 'ew-resize';
        document.body.style.userSelect = 'none';
        e.preventDefault();
    }

    function resizeEditor(e) {
        if (!isResizingEditor || !editorShell) return;
        e.preventDefault();
        const clientX = e.touches ? e.touches[0].clientX : e.clientX;
        const editorRect = editorShell.getBoundingClientRect();
        const newWidth = clientX - editorRect.left;
        const { min, max } = getEditorWidthBounds();
        editorShell.style.width = Math.max(min, Math.min(newWidth, max)) + 'px';
    }

    function stopEditorResize() {
        if (!isResizingEditor || !editorShell) return;
        isResizingEditor = false;
        document.body.style.cursor = '';
        document.body.style.userSelect = '';
        const currentWidth = parseInt(getComputedStyle(editorShell).width, 10);
        if (Number.isFinite(currentWidth)) {
            saveEditorWidth(currentWidth);
        }
    }

    loadSavedSidebarWidth();
    loadSavedEditorWidth();

    if (sidebar && sidebarHandle) {
        sidebarHandle.addEventListener('mousedown', startResize);
        document.addEventListener('mousemove', resize);
        document.addEventListener('mouseup', stopResize);
        sidebarHandle.addEventListener('touchstart', startResize, { passive: false });
        document.addEventListener('touchmove', resize, { passive: false });
        document.addEventListener('touchend', stopResize);
        document.addEventListener('touchcancel', stopResize);
    }

    if (editorShell && editorHandle) {
        editorHandle.addEventListener('mousedown', startEditorResize);
        document.addEventListener('mousemove', resizeEditor);
        document.addEventListener('mouseup', stopEditorResize);
        editorHandle.addEventListener('touchstart', startEditorResize, { passive: false });
        document.addEventListener('touchmove', resizeEditor, { passive: false });
        document.addEventListener('touchend', stopEditorResize);
        document.addEventListener('touchcancel', stopEditorResize);
    }

    // ----- Placeholder animation -----
    const placeholderTexts = [
        'Simplify into paragraphs and headings',
        'Summarize main points only',
        'Make it a chaptered eBook',
        'Transcribe as a Q&A format',
        'Highlight action items'
    ];
    let placeholderIndex = 0;
    let animating = false;

    function showPlaceholder(text, animateOut = false) {
        if (!placeholderEl) return;
        if (animateOut) {
            placeholderEl.style.opacity = '0';
            placeholderEl.style.filter = 'blur(4px)';
            placeholderEl.style.transform = 'translateY(-5px)';
            setTimeout(() => {
                placeholderEl.textContent = text;
                placeholderEl.style.transition = 'none';
                placeholderEl.style.opacity = '0';
                placeholderEl.style.filter = 'blur(4px)';
                placeholderEl.style.transform = 'translateY(18px)';
                void placeholderEl.offsetWidth;
                placeholderEl.style.transition = 'opacity 0.4s, filter 0.4s, transform 0.4s';
                placeholderEl.style.opacity = '1';
                placeholderEl.style.filter = 'blur(0)';
                placeholderEl.style.transform = 'translateY(0)';
            }, 400);
        } else {
            placeholderEl.textContent = text;
            placeholderEl.style.opacity = '1';
            placeholderEl.style.filter = 'blur(0)';
            placeholderEl.style.transform = 'translateY(0)';
        }
    }

    function cyclePlaceholder() {
        if (document.activeElement === instructionsEl || instructionsEl.value) return;
        animating = true;
        const nextIndex = (placeholderIndex + 1) % placeholderTexts.length;
        showPlaceholder(placeholderTexts[nextIndex], true);
        placeholderIndex = nextIndex;
        setTimeout(() => { animating = false; }, 800);
    }

    if (placeholderEl && instructionsEl) {
        showPlaceholder(placeholderTexts[0]);
        let placeholderInterval = setInterval(cyclePlaceholder, 3000);

        instructionsEl.addEventListener('focus', () => {
            placeholderEl.style.opacity = '0';
            clearInterval(placeholderInterval);
        });
        instructionsEl.addEventListener('blur', () => {
            if (!instructionsEl.value) {
                placeholderEl.style.opacity = '1';
                placeholderInterval = setInterval(cyclePlaceholder, 2500);
            }
        });
        instructionsEl.addEventListener('input', () => {
            if (instructionsEl.value) {
                placeholderEl.style.opacity = '0';
            } else if (!animating) {
                placeholderEl.style.opacity = '1';
            }
        });
    }

    // ----- Audio/URL logic -----
    if (clearAudioBtn && audioInput && youtubeInput) {
        clearAudioBtn.addEventListener('click', () => {
            audioInput.value = '';
            youtubeInput.disabled = false;
            clearAudioBtn.style.display = 'none';
        });
        audioInput.addEventListener('change', () => {
            youtubeInput.disabled = audioInput.files.length > 0;
            clearAudioBtn.style.display = audioInput.files.length ? 'inline-block' : 'none';
        });
        youtubeInput.addEventListener('input', () => {
            audioInput.disabled = youtubeInput.value.trim() !== '';
            clearAudioBtn.style.display = 'none';
        });
    }

    // ----- Fetch / Save eBooks -----
    function normalizeSearchText(value) {
        return (value || '').toString().toLowerCase().replace(/\s+/g, ' ').trim();
    }

    function isSubsequence(query, value) {
        let queryIndex = 0;
        for (let i = 0; i < value.length && queryIndex < query.length; i += 1) {
            if (value[i] === query[queryIndex]) {
                queryIndex += 1;
            }
        }
        return queryIndex === query.length;
    }

    function scoreEbookForSearch(ebook, query) {
        const title = normalizeSearchText(ebook.title);
        if (!query) return 0;
        if (!title) return -1;
        if (title === query) return 1000;
        if (title.startsWith(query)) return 900 - title.length;
        if (title.includes(query)) return 800 - title.indexOf(query);

        const titleWords = title.split(' ');
        const queryWords = query.split(' ');
        const matchedWords = queryWords.filter((queryWord) =>
            titleWords.some((titleWord) => titleWord === queryWord || titleWord.startsWith(queryWord))
        ).length;

        if (matchedWords === queryWords.length) return 700 + matchedWords;
        if (matchedWords > 0) return 500 + matchedWords;
        if (isSubsequence(query, title)) return 250 - Math.max(0, title.length - query.length);
        return -1;
    }

    function renderEbooks() {
        const list = document.querySelector('.ebook-list');
        if (!list) return;

        const query = normalizeSearchText(sidebarSearch?.value);
        const ebooksToRender = allEbooks
            .map((ebook) => ({ ...ebook, searchScore: scoreEbookForSearch(ebook, query) }))
            .filter((ebook) => !query || ebook.searchScore >= 0)
            .sort((a, b) => {
                if (query && b.searchScore !== a.searchScore) {
                    return b.searchScore - a.searchScore;
                }
                return b.id - a.id;
            });

        list.innerHTML = '';

        if (query && ebooksToRender.length === 0) {
            const li = document.createElement('li');
            li.className = 'ebook-list-empty';
            li.textContent = 'No matching notes';
            list.appendChild(li);
            return;
        }

        ebooksToRender.forEach(ebook => {
            const li = document.createElement('li');
            li.textContent = ebook.title;
            li.dataset.id = ebook.id;
            li.onclick = () => selectEbook(ebook.id);
            list.appendChild(li);
        });
    }

    function fetchEbooks() {
        fetch('/ebooks')
            .then(res => res.json())
            .then(ebooks => {
                allEbooks = ebooks;
                renderEbooks();
            });
    }

    sidebarSearch?.addEventListener('input', renderEbooks);

    function saveEbookToDB(title, content) {
        fetch('/ebooks', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ title, content })
        }).then(() => fetchEbooks());
    }

    function selectEbook(id) {
        fetch(`/ebooks/${id}`)
            .then(res => res.json())
            .then(ebook => {
                uploadOptions.style.display = 'none';
                ebookEditor.style.display = '';
                setEbookShowing(true);
                setEditorContent(ebook.content || '');
                currentEbookId = id;
                updateFloatingToggle();
            });
    }

    // ----- Initial state -----
    initializeEditor();
    fetchEbooks();
    fetchSubscriptionStatus();
    showUploadOptions();

    function showUploadOptions() {
        if (!uploadOptions || !ebookEditor) return;
        uploadOptions.style.display = '';
        ebookEditor.style.display = 'none';
        setEbookShowing(false);
        currentEbookId = null;
        updateFloatingToggle();
    }

    const addEbookBtn = document.getElementById('add-ebook-btn');
    if (addEbookBtn) {
        addEbookBtn.addEventListener('click', function() {
            showUploadOptions();
            closeSidebar();
        });
    }

    // ----- Form submit + SSE -----
    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            if (!submitBtn) return;

            if (errorMsg) errorMsg.style.display = 'none';

            const hasAudio = audioInput && audioInput.files.length > 0;
            const hasUrl = youtubeInput && youtubeInput.value.trim() !== '';
            if (!hasAudio && !hasUrl) return showError('Please upload an audio file or paste a YouTube link.');
            if (hasAudio && hasUrl) return showError('Please provide either an audio file OR a YouTube link, not both.');

            const formData = new FormData();
            if (hasAudio) formData.append('audio_file', audioInput.files[0]);
            if (hasUrl) formData.append('youtube_url', youtubeInput.value.trim());
            if (instructionsEl && instructionsEl.value.trim()) formData.append('instructions', instructionsEl.value.trim());

            submitBtn.disabled = true;
            submitBtn.textContent = 'Processing...';
            if (audioInput) audioInput.disabled = true;
            if (youtubeInput) youtubeInput.disabled = true;
            if (instructionsEl) instructionsEl.disabled = true;

            if (progressContainer) {
                progressContainer.style.display = 'block';
                setTimeout(() => progressContainer.classList.add('animated-in'), 40);
            }
            updateProgress(0, 'Starting...');

            fetch('/dashboard', { method: 'POST', body: formData })
                .then(res => res.json())
                .then(data => {
                    if (data.error) throw new Error(data.error);
                    const taskId = data.task_id;
                    if (!taskId) throw new Error('Unexpected server response. Please try again.');

                    const es = new EventSource(`/progress/${taskId}`);
                    es.onmessage = (event) => {
                        const payload = JSON.parse(event.data);
                        if (payload.error) {
                            es.close();
                            return showError(payload.error);
                        }
                        if (typeof payload.progress === 'number') {
                            updateProgress(payload.progress, payload.status || 'Processing...');
                        }
                        if (payload.complete) {
                            es.close();
                            updateProgress(100, payload.status || 'Complete');
                            if (payload.result) {
                                progressContainer.classList.remove('animated-in');
                                progressContainer.style.display = 'none';
                                uploadOptions.style.display = 'none';
                                ebookEditor.style.display = '';
                                setEbookShowing(true);
                                setEditorContent(payload.result);
                                saveEbookToDB(payload.ebook_title || 'New eBook', payload.result);

                                submitBtn.disabled = false;
                                submitBtn.textContent = 'Generate';
                                if (instructionsEl) instructionsEl.disabled = false;
                                if (audioInput) audioInput.disabled = false;
                                if (youtubeInput) youtubeInput.disabled = false;
                                updateFloatingToggle();
                            }
                        }
                    };
                    es.onerror = () => {
                        es.close();
                        showError('Connection lost while tracking progress.');
                    };
                })
                .catch(err => showError(err.message || 'Error starting task.'));
        });
    }

    function updateProgress(percentage, status) {
        if (progressFill) progressFill.style.width = `${Math.round(percentage)}%`;
        if (progressPercentage) progressPercentage.textContent = `${Math.round(percentage)}%`;
        if (progressStatus) progressStatus.textContent = status;
    }

    function fetchSubscriptionStatus() {
        fetch('/api/subscription-status')
            .then(res => {
                if (!res.ok) throw new Error('Unable to load plan status');
                return res.json();
            })
            .then(data => {
                if (planNameEl) {
                    planNameEl.value = data.is_premium ? 'Premium' : 'Free';
                }
                if (planUsageEl) {
                    if (data.is_premium) {
                        planUsageEl.value = `${data.monthly_used} this month (unlimited)`;
                    } else {
                        planUsageEl.value = `${data.monthly_used} / ${data.monthly_limit}`;
                    }
                }
                if (upgradeLink && data.is_premium) {
                    upgradeLink.textContent = 'Manage Premium';
                }
            })
            .catch(() => {
                if (planUsageEl) {
                    planUsageEl.value = 'Unavailable';
                }
            });
    }

    function showError(message) {
        if (progressContainer) {
            progressContainer.style.display = 'none';
            progressContainer.classList.remove('animated-in');
        }
        submitBtn.disabled = false;
        submitBtn.textContent = 'Generate';
        if (instructionsEl) instructionsEl.disabled = false;
        if (audioInput) audioInput.disabled = false;
        if (youtubeInput) youtubeInput.disabled = false;
        if (errorMsg) {
            errorMsg.textContent = message;
            errorMsg.style.display = 'block';
        }
    }
});
