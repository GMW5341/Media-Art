document.addEventListener('DOMContentLoaded', () => {
  const promptInput = document.getElementById('prompt-input');
  const charCount = document.getElementById('char-count');
  const generateBtn = document.getElementById('generate-btn');
  const outputSection = document.getElementById('output-section');
  const statusBar = document.getElementById('status-bar');
  const statusDot = document.getElementById('status-dot');
  const statusText = document.getElementById('status-text');
  const videoContainer = document.getElementById('video-container');
  const videoPlayer = document.getElementById('video-player');
  const loadingVisual = document.getElementById('loading-visual');
  const errorMessage = document.getElementById('error-message');
  const generatedPrompt = document.getElementById('generated-prompt');
  const promptText = document.getElementById('prompt-text');
  const historyList = document.getElementById('history-list');

  let selectedModel = 'minimax-video';
  let selectedStyle = 'dreamlike-horror';
  let pollingInterval = null;
  let history = JSON.parse(localStorage.getItem('mediaart-history') || '[]');

  // Initialize
  renderHistory();

  // Character count
  promptInput.addEventListener('input', () => {
    charCount.textContent = `${promptInput.value.length}`;
  });

  // Style preset selection
  document.querySelectorAll('.preset-card').forEach(card => {
    card.addEventListener('click', () => {
      document.querySelectorAll('.preset-card').forEach(c => c.classList.remove('active'));
      card.classList.add('active');
      selectedStyle = card.dataset.style;
    });
  });

  // Model selection
  document.querySelectorAll('.model-option').forEach(option => {
    option.addEventListener('click', () => {
      document.querySelectorAll('.model-option').forEach(o => o.classList.remove('active'));
      option.classList.add('active');
      selectedModel = option.dataset.model;
    });
  });

  // Generate
  generateBtn.addEventListener('click', async () => {
    const prompt = promptInput.value.trim();
    if (!prompt) {
      showError('프롬프트를 입력해주세요.');
      return;
    }

    generateBtn.disabled = true;
    generateBtn.textContent = '생성 중...';
    showOutput();
    showLoading();
    hideError();
    hideVideo();
    hidePromptDisplay();

    try {
      const response = await fetch('/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt,
          model: selectedModel,
          style: selectedStyle,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        showError(data.error || '요청에 실패했습니다.');
        resetButton();
        return;
      }

      updateStatus('processing', '영상을 생성하고 있습니다...');
      startPolling(data.job_id, prompt);
    } catch (err) {
      showError('서버에 연결할 수 없습니다. 서버가 실행 중인지 확인하세요.');
      resetButton();
    }
  });

  function startPolling(jobId, originalPrompt) {
    if (pollingInterval) clearInterval(pollingInterval);

    pollingInterval = setInterval(async () => {
      try {
        const response = await fetch(`/status/${jobId}`);
        const data = await response.json();

        if (data.status === 'completed') {
          clearInterval(pollingInterval);
          pollingInterval = null;
          hideLoading();
          updateStatus('completed', '영상 생성 완료');
          showVideo(data.video_url);
          if (data.full_prompt) {
            showPromptDisplay(data.full_prompt);
          }
          addToHistory(originalPrompt, data.video_url, selectedModel, selectedStyle);
          resetButton();
        } else if (data.status === 'error') {
          clearInterval(pollingInterval);
          pollingInterval = null;
          hideLoading();
          updateStatus('error', '오류 발생');
          showError(data.error || '영상 생성 중 오류가 발생했습니다.');
          resetButton();
        } else if (data.status === 'processing') {
          updateStatus('processing', '모델이 영상을 생성하고 있습니다...');
        }
      } catch {
        // Network error during polling, keep trying
      }
    }, 3000);
  }

  function showOutput() {
    outputSection.classList.add('visible');
  }

  function showLoading() {
    loadingVisual.classList.add('visible');
  }

  function hideLoading() {
    loadingVisual.classList.remove('visible');
  }

  function showVideo(url) {
    videoPlayer.src = url;
    videoContainer.classList.add('visible');
  }

  function hideVideo() {
    videoContainer.classList.remove('visible');
    videoPlayer.src = '';
  }

  function showError(msg) {
    errorMessage.textContent = msg;
    errorMessage.classList.add('visible');
  }

  function hideError() {
    errorMessage.classList.remove('visible');
  }

  function showPromptDisplay(text) {
    promptText.textContent = text;
    generatedPrompt.classList.add('visible');
  }

  function hidePromptDisplay() {
    generatedPrompt.classList.remove('visible');
  }

  function updateStatus(state, text) {
    statusDot.className = `status-dot ${state}`;
    statusText.innerHTML = `<span class="label">STATUS</span>${text}`;
    statusBar.style.display = 'flex';
  }

  function resetButton() {
    generateBtn.disabled = false;
    generateBtn.textContent = '영상 생성하기';
  }

  function addToHistory(prompt, videoUrl, model, style) {
    history.unshift({
      prompt,
      videoUrl,
      model,
      style,
      timestamp: Date.now(),
    });
    if (history.length > 20) history = history.slice(0, 20);
    localStorage.setItem('mediaart-history', JSON.stringify(history));
    renderHistory();
  }

  function renderHistory() {
    if (history.length === 0) {
      historyList.innerHTML = '<p style="color: var(--text-muted); font-size: 0.8rem;">아직 생성된 영상이 없습니다.</p>';
      return;
    }

    historyList.innerHTML = history.map((item, i) => {
      const date = new Date(item.timestamp);
      const timeStr = `${date.getFullYear()}.${String(date.getMonth() + 1).padStart(2, '0')}.${String(date.getDate()).padStart(2, '0')} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
      return `
        <div class="history-item" data-index="${i}">
          <div class="history-thumb">
            <video src="${item.videoUrl}" muted preload="metadata"></video>
          </div>
          <div class="history-info">
            <div class="history-prompt">${escapeHtml(item.prompt)}</div>
            <div class="history-meta">${timeStr} / ${item.model}</div>
          </div>
        </div>
      `;
    }).join('');

    document.querySelectorAll('.history-item').forEach(item => {
      item.addEventListener('click', () => {
        const index = parseInt(item.dataset.index);
        const entry = history[index];
        if (entry && entry.videoUrl) {
          showOutput();
          hideLoading();
          hideError();
          updateStatus('completed', '이전 생성 영상');
          showVideo(entry.videoUrl);
        }
      });
    });
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  // Keyboard shortcut: Ctrl+Enter to generate
  promptInput.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
      e.preventDefault();
      generateBtn.click();
    }
  });
});
