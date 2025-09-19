let sessionId = null;

const darkToggle = document.getElementById('darkModeToggle');
const htmlEl = document.documentElement;
darkToggle.addEventListener('change', () => {
  htmlEl.setAttribute('data-bs-theme', darkToggle.checked ? 'dark' : 'light');
});

const uploadForm = document.getElementById('uploadForm');
const fileInput = document.getElementById('fileInput');
const uploadInfo = document.getElementById('uploadInfo');
const uploadSpinner = document.getElementById('uploadSpinner');

uploadForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!fileInput.files.length) return;
  uploadSpinner.classList.remove('d-none');
  const formData = new FormData();
  formData.append('file', fileInput.files[0]);
  try {
    const res = await fetch('/api/upload', { method: 'POST', body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Upload failed');
    sessionId = data.session_id;
    uploadInfo.textContent = `Uploaded. Extracted ${data.chars} characters.`;
  } catch (err) {
    uploadInfo.textContent = `Error: ${err.message}`;
  } finally {
    uploadSpinner.classList.add('d-none');
  }
});

const summarizeBtn = document.getElementById('summarizeBtn');
const maxWordsInput = document.getElementById('maxWords');
const summaryEl = document.getElementById('summary');

summarizeBtn.addEventListener('click', async () => {
  if (!sessionId) {
    summaryEl.textContent = 'Upload a document first.';
    return;
  }
  summaryEl.innerHTML = '<div class="spinner-border text-primary" role="status"></div> Generating summary...';
  try {
    const res = await fetch('/api/summarize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId, max_words: Number(maxWordsInput.value || 160) })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Failed to summarize');
    summaryEl.textContent = data.summary;
  } catch (err) {
    summaryEl.textContent = `Error: ${err.message}`;
  }
});

const askForm = document.getElementById('askForm');
const questionInput = document.getElementById('questionInput');
const answersEl = document.getElementById('answers');
const askSpinner = document.getElementById('askSpinner');

askForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (!sessionId) return;
  const question = questionInput.value.trim();
  if (!question) return;
  askSpinner.classList.remove('d-none');
  try {
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId, question })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Failed to get answer');
    const div = document.createElement('div');
    div.className = 'answer';
    div.innerHTML = `<div class="text-secondary small">Q: ${question}</div><div>${data.answer}</div>`;
    answersEl.prepend(div);
    questionInput.value = '';
  } catch (err) {
    const div = document.createElement('div');
    div.className = 'answer';
    div.textContent = `Error: ${err.message}`;
    answersEl.prepend(div);
  } finally {
    askSpinner.classList.add('d-none');
  }
});


