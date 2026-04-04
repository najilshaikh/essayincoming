window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
gtag('js', new Date());
gtag('config', 'G-E1Q5014DLE');

document.addEventListener('DOMContentLoaded', function() {
    setTimeout(() => document.body.classList.add('animated-in'), 30);

    // ----- Element references -----
    const form           = document.getElementById('upload-form');
    const profileBtn = document.getElementById('profile-button');
    const overlay = document.getElementById('overlay');
    const closeBtn = document.getElementById('settings-close');
    const tabs = document.querySelectorAll('.settings-tab');
    const panels = document.querySelectorAll('.settings-panel');
    const submitBtn      = document.getElementById('submit-btn');
    const audioInput     = document.getElementById('audio_file');
    const youtubeInput   = document.getElementById('youtube_url');
    const clearAudioBtn  = document.getElementById('clear-audio');
    const instructionsEl = document.getElementById('instructions');
    const placeholderEl  = document.getElementById('animated-placeholder');
    const errorMsg       = document.getElementById('error-message');
    const progressContainer  = document.getElementById('progress-container');
    const progressFill       = document.getElementById('progress-fill');
    const progressPercentage = document.getElementById('progress-percentage');
    const progressStatus     = document.getElementById('progress-status');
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
    const ebookEditor   = document.getElementById('ebook-editor');

    const sidebar = document.querySelector('.sidebar');
    const sidebarBackdrop = document.getElementById('sidebar-backdrop');
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const handle  = document.querySelector('.sidebar-resize-handle');

    let currentEbookId = null;
    let isResizing = false;

    // ----- TinyMCE setup -----
    tinymce.init({
        selector: '#ebook-editor-textarea',
        menubar: false,
        plugins: 'lists link image code table',
        toolbar: 'sidebarToggle | undo redo | bold italic underline | bullist numlist | alignleft aligncenter alignright | link image | code',
        content_style: `
            body { background: #111; color: #eee; margin: 0; padding: 20px; font-size: 16px; line-height: 1.6; }
              /* Firefox */
            html { scrollbar-width: thin; scrollbar-color: #4b5563 hsl(0,0%,7.5%); }

            /* Chrome/Edge/Safari */
            ::-webkit-scrollbar { width: 10px; }
            ::-webkit-scrollbar-track { background: #111827; }
            ::-webkit-scrollbar-thumb {
                background: #4b5563;
                border-radius: 999px;
                border: 2px solid #111827;
            }
            ::-webkit-scrollbar-thumb:hover { background: #6b7280; }

        `,
        autoresize_bottom_margin: 20,
        height: '100vh',
        resize: false,
        statusbar: false,
        setup: function(editor) {
            editor.ui.registry.addButton('sidebarToggle', {
                tooltip: 'Show sidebar',
                icon: 'sidetoggle',
                onAction: function() {
                    if (sidebar.classList.contains('open')) {
                        closeSidebar();
                        this.icon = '→';
                    } else {
                        openSidebar();
                        this.icon = '←';
                    }
                }
            });

            editor.ui.registry.addIcon('sidetoggle', '<img src="/static/icons/image.png" style="width:25px;height:25px;" />');


            let saveTimeout;
            editor.on('keyup change', function() {
                if (!currentEbookId) return;
                clearTimeout(saveTimeout);
                saveTimeout = setTimeout(function() {
                    const content = editor.getContent();
                    fetch(`/ebooks/${currentEbookId}`, {
                        method: 'PUT',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({ content })
                    });
                }, 1000);
            });
        }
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
        // Show toggle only if sidebar is closed and we are on form page
        if (window.innerWidth <= 700 && !sidebar.classList.contains('open') && uploadOptions.style.display !== 'none') {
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

    // ----- Sidebar resize -----
    function startResize(e) {
        if (!sidebar.classList.contains('open') && window.innerWidth <= 768) return;
        isResizing = true;
        document.body.style.cursor = 'ew-resize';
        document.body.style.userSelect = 'none';
        e.preventDefault();
    }

    function resize(e) {
        if (!isResizing) return;
        e.preventDefault();
        const clientX = e.touches ? e.touches[0].clientX : e.clientX;
        const containerLeft = sidebar.parentElement.getBoundingClientRect().left;
        let newWidth = clientX - containerLeft;
        newWidth = Math.max(160, Math.min(newWidth, 400));
        sidebar.style.width = newWidth + 'px';
    }

    function stopResize() {
        if (!isResizing) return;
        isResizing = false;
        document.body.style.cursor = '';
        document.body.style.userSelect = '';
    }

    if (sidebar && handle) {
        handle.addEventListener('mousedown', startResize);
        document.addEventListener('mousemove', resize);
        document.addEventListener('mouseup', stopResize);

        handle.addEventListener('touchstart', startResize, { passive: false });
        document.addEventListener('touchmove', resize, { passive: false });
        document.addEventListener('touchend', stopResize);
        document.addEventListener('touchcancel', stopResize);
    }

    // ----- Placeholder animation -----
    const placeholderTexts = [
        "Simplify into paragraphs and headings",
        "Summarize main points only",
        "Make it a chaptered eBook",
        "Transcribe as a Q&A format",
        "Highlight action items"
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
            audioInput.value = "";
            youtubeInput.disabled = false;
            clearAudioBtn.style.display = "none";
        });
        audioInput.addEventListener('change', () => {
            youtubeInput.disabled = audioInput.files.length > 0;
            clearAudioBtn.style.display = audioInput.files.length ? 'inline-block' : 'none';
        });
        youtubeInput.addEventListener('input', () => {
            audioInput.disabled = youtubeInput.value.trim() !== "";
            clearAudioBtn.style.display = 'none';
        });
    }

    // ----- Fetch / Save eBooks -----
    function fetchEbooks() {
        fetch('/ebooks')
            .then(res => res.json())
            .then(ebooks => {
                const list = document.querySelector('.ebook-list');
                list.innerHTML = '';
                ebooks.forEach(ebook => {
                    const li = document.createElement('li');
                    li.textContent = ebook.title;
                    li.dataset.id = ebook.id;
                    li.onclick = () => selectEbook(ebook.id);
                    list.prepend(li);
                });
            });
    }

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
                tinymce.get('ebook-editor-textarea').setContent(ebook.content || '');
                currentEbookId = id;
                updateFloatingToggle();
            });
    }

    // Close sidebar on mobile nav
    document.querySelectorAll('.ebook-list li').forEach(li => {
        li.addEventListener('click', closeSidebar);
    });

    // ----- Initial state -----
    fetchEbooks();
    fetchSubscriptionStatus();
    showUploadOptions();

    function showUploadOptions() {
        if (!uploadOptions || !ebookEditor) return;
        uploadOptions.style.display = '';      // show form
        ebookEditor.style.display = 'none';    // hide editor
        currentEbookId = null;
        updateFloatingToggle();                // show floating toggle if needed
    }
    const addEbookBtn = document.getElementById('add-ebook-btn');
    if (addEbookBtn) {
        addEbookBtn.addEventListener('click', function() {
            showUploadOptions();  // switch to the upload form
            closeSidebar();        // optional: close sidebar on mobile when adding new ebook
        });
    }
    // ----- Form submit + SSE -----
    if (form) {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            if (!submitBtn) return;

            if (errorMsg) errorMsg.style.display = 'none';

            const hasAudio = audioInput && audioInput.files.length > 0;
            const hasUrl   = youtubeInput && youtubeInput.value.trim() !== "";
            if (!hasAudio && !hasUrl) return showError("Please upload an audio file or paste a YouTube link.");
            if (hasAudio && hasUrl) return showError("Please provide either an audio file OR a YouTube link, not both.");

            const formData = new FormData();
            if (hasAudio) formData.append('audio_file', audioInput.files[0]);
            if (hasUrl)   formData.append('youtube_url', youtubeInput.value.trim());
            if (instructionsEl && instructionsEl.value.trim()) formData.append('instructions', instructionsEl.value.trim());

            submitBtn.disabled = true;
            submitBtn.textContent = "Processing...";
            if (audioInput) audioInput.disabled = true;
            if (youtubeInput) youtubeInput.disabled = true;
            if (instructionsEl) instructionsEl.disabled = true;

            if (progressContainer) {
                progressContainer.style.display = "block";
                setTimeout(() => progressContainer.classList.add('animated-in'), 40);
            }
            updateProgress(0, "Starting...");

            fetch('/dashboard', { method: 'POST', body: formData })
            .then(res => res.json())
            .then(data => {
                if (data.error) throw new Error(data.error);
                const taskId = data.task_id;
                if (!taskId) throw new Error("Unexpected server response. Please try again.");

                const es = new EventSource(`/progress/${taskId}`);
                es.onmessage = (event) => {
                    const payload = JSON.parse(event.data);
                    if (payload.error) { es.close(); return showError(payload.error); }
                    if (typeof payload.progress === 'number') updateProgress(payload.progress, payload.status || "Processing...");
                    if (payload.complete) {
                        es.close();
                        updateProgress(100, payload.status || "Complete");
                        if (payload.result) {
                            progressContainer.classList.remove('animated-in');
                            progressContainer.style.display = "none";
                            uploadOptions.style.display = 'none';
                            ebookEditor.style.display = '';
                            tinymce.get('ebook-editor-textarea').setContent(payload.result);
                            saveEbookToDB(payload.ebook_title || "New eBook", payload.result);

                            submitBtn.disabled = false;
                            submitBtn.textContent = "Generate";
                            if (instructionsEl) instructionsEl.disabled = false;
                            if (audioInput) audioInput.disabled = false;
                            if (youtubeInput) youtubeInput.disabled = false;
                            updateFloatingToggle();
                        }
                    }
                };
                es.onerror = () => { es.close(); showError("Connection lost while tracking progress."); };
            })
            .catch(err => showError(err.message || "Error starting task."));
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
        if (progressContainer) { progressContainer.style.display = "none"; progressContainer.classList.remove('animated-in'); }
        submitBtn.disabled = false;
        submitBtn.textContent = "Generate";
        if (instructionsEl) instructionsEl.disabled = false;
        if (audioInput) audioInput.disabled = false;
        if (youtubeInput) youtubeInput.disabled = false;
        if (errorMsg) { errorMsg.textContent = message; errorMsg.style.display = "block"; }
    }
});
