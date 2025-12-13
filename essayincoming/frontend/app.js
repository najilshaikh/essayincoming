// Quill editor integration with Markdown-to-HTML conversion
// Requires marked.js (https://cdn.jsdelivr.net/npm/marked/marked.min.js)

// Load marked.js dynamically if not present
if (typeof marked === 'undefined') {
  var script = document.createElement('script');
  script.src = 'https://cdn.jsdelivr.net/npm/marked/marked.min.js';
  document.head.appendChild(script);
}

window.addEventListener('DOMContentLoaded', function() {
  // Wait for marked.js to load
  function ensureMarkedLoaded(callback) {
    if (typeof marked !== 'undefined') {
      callback();
    } else {
      setTimeout(function() { ensureMarkedLoaded(callback); }, 100);
    }
  }

  ensureMarkedLoaded(function() {
    // Find Quill editor
    var quillEditor = document.getElementById('quill-editor');
    if (!quillEditor) return;
    var quill = window.quill || new Quill('#quill-editor', { theme: 'snow' });
    window.quill = quill;

    // Hide preview until saved
    var passageContent = document.getElementById('passage-content');
    if (passageContent) {
      passageContent.style.display = 'none';
    }

    // Add Generate button logic
    var generateBtn = document.getElementById('generate-btn');
    if (generateBtn) {
      generateBtn.onclick = function() {
        var html = quill.root.innerHTML;
        fetch('/ebooks', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ content: html, title: 'My eBook' })
        })
        .then(response => response.json())
        .then(data => {
          // Fetch the saved eBook by its ID
          fetch(`/ebooks/${data.id}`)
            .then(res => res.json())
            .then(ebook => {
              // Display the formatted HTML
              if (passageContent) {
                passageContent.innerHTML = ebook.content;
                passageContent.style.display = 'block';
              }
              quill.root.innerHTML = ebook.content;
            });
        });
      };
    }

    // Function to load Markdown into Quill as HTML
    window.loadMarkdownToQuill = function(markdownText) {
      var html = marked.parse(markdownText || '');
      quill.clipboard.dangerouslyPasteHTML(html);
    };

    // Example usage: loadMarkdownToQuill('# Hello World\nThis is **bold**!');
    // You should call loadMarkdownToQuill when you fetch an eBook's content from the backend.

    // Function to get HTML from Quill for saving
    window.getQuillHtmlContent = function() {
      return quill.root.innerHTML;
    };
  });
});
