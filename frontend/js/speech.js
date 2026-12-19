// speech.js —— 语音输入：Web Speech API（主）+ 音量条 + 自动重启；可选 MediaRecorder 后端 ASR 录音

export function getWebSpeechCtor() {
  if (typeof window === 'undefined') return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function isWebSpeechSupported() {
  return !!getWebSpeechCtor();
}

export function isSecureForMic() {
  if (typeof window === 'undefined') return false;
  if (window.isSecureContext) return true;
  const host = window.location.hostname;
  return host === 'localhost' || host === '127.0.0.1' || host === '[::1]';
}

export function isRecorderSupported() {
  return typeof window !== 'undefined'
    && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia)
    && typeof window.MediaRecorder !== 'undefined';
}

/** 把浏览器/自定义错误码翻译成中文指引 */
export function speechErrorMessage(code, detail = '') {
  const map = {
    unsupported: '当前浏览器不支持浏览器自带语音识别（Web Speech API）。请改用电脑或安卓版 Chrome / Edge；也可以直接键盘输入，或在“设置”里开启“后端 ASR 录音上传”（需后端配置）。',
    insecure: '麦克风只能在 https 或 localhost 下使用。请通过 http://127.0.0.1:8000 或 http://localhost:8000 访问本应用。',
    permission: '麦克风权限被拒绝。请点击地址栏左侧的站点设置，把“麦克风”改为“允许”，然后点“重试”；也可以直接用键盘输入。',
    'no-mic': '未检测到可用的麦克风。请检查耳机/麦克风是否插好，并在系统声音设置中启用输入设备后重试。',
    'audio-capture': '麦克风被占用或无法启动。请关闭占用麦克风的其它程序（会议软件、录音软件等）后重试。',
    network: '语音识别服务网络异常（Chrome/Edge 的语音识别需要连接网络）。请检查网络后重试，或直接键盘输入。',
    'no-speech': '没有听到声音，请靠近麦克风再说一遍。',
    'service-not-allowed': '浏览器禁止了语音识别服务。请检查浏览器权限设置，或换用 Chrome / Edge 桌面版重试。',
    busy: '语音识别正在启动，请稍候再试。',
    empty: '没有识别到有效内容，请再说一遍。',
    recorder: '录音启动失败：' + (detail || '无法访问麦克风'),
    'recorder-unsupported': '当前浏览器不支持录音上传（MediaRecorder）。请使用 Chrome / Edge，或直接键盘输入。',
    abort: '语音识别被中断，请重试。',
    language: '当前语言的语音识别不可用，请在设置里换用 zh-CN 或直接用键盘输入。',
  };
  return map[code] || `语音识别出错：${detail || code || '未知错误'}`;

}

function mapGetUserMediaError(err) {
  const name = err && err.name ? err.name : '';
  if (name === 'NotAllowedError' || name === 'PermissionDeniedError' || name === 'SecurityError') return 'permission';
  if (name === 'NotFoundError' || name === 'DevicesNotFoundError' || name === 'OverconstrainedError') return 'no-mic';
  if (name === 'NotReadableError' || name === 'TrackStartError' || name === 'AbortError') return 'audio-capture';
  return 'audio-capture';
}

function mapRecognitionError(code) {
  if (code === 'not-allowed' || code === 'service-not-allowed') return 'permission';
  if (code === 'audio-capture') return 'no-mic';
  if (code === 'network') return 'network';
  if (code === 'language-not-supported') return 'language';
  if (code === 'no-speech') return 'no-speech';
  if (code === 'aborted') return 'abort';
  return 'audio-capture';
}

// ---------------------------------------------------------------------------
// 音频电平表（AnalyserNode → 0..1）
// ---------------------------------------------------------------------------
class VolumeMeter {
  constructor(onVolume) {
    this.onVolume = onVolume;
    this.stream = null;
    this.ctx = null;
    this.source = null;
    this.analyser = null;
    this.raf = 0;
    this.data = null;
    this.stopped = false;
  }

  async start() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      const e = new Error('getUserMedia unavailable');
      e.name = 'NotFoundError';
      throw e;
    }
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) {
      try {
        this.ctx = new AC();
        if (this.ctx.state === 'suspended') { try { await this.ctx.resume(); } catch (e) { /* ignore */ } }
        this.source = this.ctx.createMediaStreamSource(this.stream);
        this.analyser = this.ctx.createAnalyser();
        this.analyser.fftSize = 256;
        this.analyser.smoothingTimeConstant = 0.55;
        this.source.connect(this.analyser);
        this.data = new Uint8Array(this.analyser.fftSize);
        this._loop();
      } catch (e) {
        console.warn('[speech] 音量条初始化失败（不影响识别）', e);
        this.analyser = null;
      }
    }
    return this.stream;
  }

  _loop() {
    if (this.stopped || !this.analyser) return;
    this.analyser.getByteTimeDomainData(this.data);
    let sum = 0;
    for (let i = 0; i < this.data.length; i++) {
      const v = (this.data[i] - 128) / 128;
      sum += v * v;
    }
    const rms = Math.sqrt(sum / this.data.length);
    // 语音 RMS 大致 0.01–0.25，映射到 0..1 并做平滑
    const level = Math.max(0, Math.min(1, rms * 5.5));
    if (typeof this.onVolume === 'function') this.onVolume(level);
    this.raf = requestAnimationFrame(() => this._loop());
  }

  stop() {
    this.stopped = true;
    if (this.raf) cancelAnimationFrame(this.raf);
    this.raf = 0;
    try { if (this.source) this.source.disconnect(); } catch (e) { /* ignore */ }
    try { if (this.stream) this.stream.getTracks().forEach((t) => t.stop()); } catch (e) { /* ignore */ }
    try { if (this.ctx && this.ctx.state !== 'closed') this.ctx.close(); } catch (e) { /* ignore */ }
    this.stream = null; this.ctx = null; this.source = null; this.analyser = null;
    if (typeof this.onVolume === 'function') this.onVolume(0);
  }
}

// ---------------------------------------------------------------------------
// Web Speech API 控制器
// 交互方式：点击开始 / 再点一次结束（点击式）；“按住说话”由 app.js 在按钮上监听 pointerdown/up 调用 start/stop。
// ---------------------------------------------------------------------------
export class SpeechController {
  /**
   * @param {object} opts {lang, onState, onUpdate, onInterim, onFinal, onError, onVolume}
   *   onState(state) state ∈ 'idle' | 'starting' | 'recording'
   *   onUpdate({finalText, interimText})
   *   onError({code, message})
   */
  constructor(opts = {}) {
    this.lang = opts.lang || 'zh-CN';
    this.onState = opts.onState || (() => {});
    this.onUpdate = opts.onUpdate || (() => {});
    this.onInterim = opts.onInterim || null;
    this.onFinal = opts.onFinal || null;
    this.onError = opts.onError || (() => {});
    this.onVolume = opts.onVolume || (() => {});

    this.state = 'idle'; // idle | starting | recording
    this.active = false;      // 用户期望处于录音中（包括自动重启间隙）
    this.starting = false;
    this.stopping = false;
    this.recognition = null;
    this.finalText = '';
    this.interimText = '';
    this.restartTimer = 0;
    this.safetyTimer = 0;
    this.meter = null;
    this.seq = 0;
  }

  setLang(lang) { this.lang = lang || 'zh-CN'; }

  isActive() { return this.active || this.starting; }

  _setState(s) {
    if (this.state === s) return;
    this.state = s;
    try { this.onState(s); } catch (e) { console.warn(e); }
  }

  _emitUpdate() {
    const payload = { finalText: this.finalText, interimText: this.interimText };
    try { this.onUpdate(payload); } catch (e) { console.warn(e); }
    if (this.onInterim) { try { this.onInterim(this.interimText, this.finalText); } catch (e) { /* ignore */ } }
  }

  _error(code, extra) {
    const message = typeof extra === 'string' && extra ? extra : speechErrorMessage(code);
    try { this.onError({ code, message }); } catch (e) { console.warn(e); }
  }

  /**
   * 开始识别。返回 Promise<boolean>：true 表示已经/正在监听；false 表示启动失败（已通过 onError 给出中文提示）。
   */
  async start() {
    if (this.active || this.starting) return true;
    if (!isSecureForMic()) { this._error('insecure'); return false; }
    const Ctor = getWebSpeechCtor();
    if (!Ctor) { this._error('unsupported'); return false; }

    const mySeq = ++this.seq;
    this.starting = true;
    this.active = true;
    this.stopping = false;
    this.finalText = '';
    this.interimText = '';
    this._setState('starting');

    // 先拿麦克风权限 + 启动音量条（权限失败可直接给出明确中文提示）
    this.meter = new VolumeMeter((v) => { try { this.onVolume(v); } catch (e) { /* ignore */ } });
    try {
      await this.meter.start();
    } catch (err) {
      if (mySeq !== this.seq) return false;
      const code = mapGetUserMediaError(err);
      this._cleanupMeter();
      this.active = false;
      this.starting = false;
      this._setState('idle');
      this._error(code);
      return false;
    }
    if (mySeq !== this.seq || !this.active || this.stopping) {
      // 在等待权限期间被取消
      this._cleanupMeter();
      return false;
    }
    this.starting = false;
    this._beginRecognition(mySeq);
    return true;
  }

  _beginRecognition(mySeq) {
    if (mySeq !== this.seq || !this.active || this.stopping) return;
    const Ctor = getWebSpeechCtor();
    if (!Ctor) { this._fatal('unsupported'); return; }
    let rec;
    try {
      rec = new Ctor();
    } catch (e) {
      this._fatal('unsupported');
      return;
    }
    this.recognition = rec;
    rec.continuous = true;
    rec.interimResults = true;
    rec.lang = this.lang;
    rec.maxAlternatives = 1;

    rec.onstart = () => {
      if (mySeq !== this.seq || !this.active) return;
      this._setState('recording');
    };

    rec.onresult = (event) => {
      if (mySeq !== this.seq) return;
      let interim = this.interimText;
      let finalChunk = '';
      try {
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const res = event.results[i];
          const transcript = res[0] ? res[0].transcript : '';
          if (!transcript) continue;
          if (res.isFinal) {
            finalChunk += transcript;
          } else {
            interim = transcript;
          }
        }
        if (finalChunk) {
          this.finalText += finalChunk;
          this.interimText = '';
          if (this.onFinal) { try { this.onFinal(finalChunk, this.finalText); } catch (e) { /* ignore */ } }
        } else {
          this.interimText = interim;
        }
        this._emitUpdate();
      } catch (e) {
        console.warn('[speech] 处理识别结果失败', e);
      }
    };

    rec.onerror = (event) => {
      if (mySeq !== this.seq) return;
      const raw = event && event.error ? event.error : 'unknown';
      if (raw === 'no-speech' || raw === 'aborted') {
        // 静音超时：交给 onend 自动重启（用户仍处于录音状态时）；主动停止时的 aborted 忽略
        return;
      }
      const code = mapRecognitionError(raw);
      this.active = false;
      this.starting = false;
      this.stopping = true;
      this._cleanupMeter();
      this._setState('idle');
      this._error(code, code === 'permission' && raw === 'service-not-allowed' ? speechErrorMessage('service-not-allowed') : '');
    };

    rec.onend = () => {
      if (mySeq !== this.seq) return;
      if (this.active && !this.stopping) {
        // Chrome 在静音一段时间后会自动结束识别：自动重启保持长时段连续识别
        clearTimeout(this.restartTimer);
        this.restartTimer = setTimeout(() => {
          if (mySeq === this.seq && this.active && !this.stopping) this._beginRecognition(mySeq);
        }, 260);
        return;
      }
      this._finishSession();
    };

    try {
      rec.start();
    } catch (e) {
      if (e && e.name === 'InvalidStateError') {
        // 上一次实例尚未完全释放，稍后重试一次
        clearTimeout(this.restartTimer);
        this.restartTimer = setTimeout(() => {
          if (mySeq === this.seq && this.active && !this.stopping) this._beginRecognition(mySeq);
        }, 350);
      } else {
        this._fatal('audio-capture', e && e.message ? e.message : '');
      }
    }
  }

  _fatal(code, detail = '') {
    this.active = false;
    this.starting = false;
    this.stopping = true;
    this.seq += 1;
    this._cleanupMeter();
    this._setState('idle');
    this._error(code, code === 'audio-capture' && detail ? speechErrorMessage(code) + '（' + detail + '）' : '');
  }

  _cleanupMeter() {
    if (this.meter) {
      try { this.meter.stop(); } catch (e) { /* ignore */ }
      this.meter = null;
    }
  }

  _finishSession() {
    clearTimeout(this.restartTimer);
    clearTimeout(this.safetyTimer);
    this._cleanupMeter();
    this.recognition = null;
    this._setState('idle');
  }

  /**
   * 结束识别并返回本次累计文本（finalText + 尚未 final 的 interimText）。
   * 返回 {text, finalText, interimText}
   */
  stop() {
    clearTimeout(this.restartTimer);
    clearTimeout(this.safetyTimer);
    const wasActive = this.active || this.starting;
    this.seq += 1; // 使所有旧回调失效
    this.active = false;
    this.starting = false;
    this.stopping = true;
    const rec = this.recognition;
    this.recognition = null;

    // 把最后一段未 final 的 interim 也并入结果，避免结尾丢字
    let tail = '';
    if (this.interimText) {
      tail = this.interimText;
      this.finalText += tail;
      this.interimText = '';
    }
    if (tail || this.finalText) this._emitUpdate();
    const result = { text: this.finalText, finalText: this.finalText, interimText: '' };

    if (rec) {
      try { rec.onresult = null; rec.onerror = null; rec.onstart = null; } catch (e) { /* ignore */ }
      try { rec.onend = null; } catch (e) { /* ignore */ }
      try { rec.stop(); } catch (e) { try { rec.abort(); } catch (e2) { /* ignore */ } }
    }
    this._finishSession();
    if (wasActive) this._setState('idle');
    return result;
  }

  /** 丢弃本次识别（不把 interim 并入） */
  cancel() {
    clearTimeout(this.restartTimer);
    clearTimeout(this.safetyTimer);
    this.seq += 1;
    this.active = false;
    this.starting = false;
    this.stopping = true;
    const rec = this.recognition;
    this.recognition = null;
    if (rec) {
      try { rec.onresult = null; rec.onerror = null; rec.onend = null; rec.onstart = null; } catch (e) { /* ignore */ }
      try { rec.abort(); } catch (e) { /* ignore */ }
    }
    this.finalText = '';
    this.interimText = '';
    this._finishSession();
    this._setState('idle');
  }
}

// ---------------------------------------------------------------------------
// 录音上传后端 ASR 的录音器（MediaRecorder → Blob webm）
// ---------------------------------------------------------------------------
export class BackendRecorder {
  constructor(opts = {}) {
    this.onVolume = opts.onVolume || (() => {});
    this.onState = opts.onState || (() => {});
    this.state = 'idle';
    this.recorder = null;
    this.stream = null;
    this.chunks = [];
    this.meter = null;
    this.mimeType = '';
  }

  isRecording() { return this.state === 'recording' || this.state === 'starting'; }

  _setState(s) { this.state = s; try { this.onState(s); } catch (e) { /* ignore */ } }

  async start() {
    if (this.isRecording()) return true;
    if (!isRecorderSupported()) {
      const err = new Error(speechErrorMessage('recorder-unsupported'));
      err.code = 'recorder-unsupported';
      throw err;
    }
    this._setState('starting');
    this.meter = new VolumeMeter(this.onVolume);
    try {
      this.stream = await this.meter.start();
    } catch (e) {
      this.meter = null;
      this._setState('idle');
      const err = new Error(speechErrorMessage(mapGetUserMediaError(e)));
      err.code = mapGetUserMediaError(e);
      throw err;
    }
    this.chunks = [];
    const candidates = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4'];
    let mime = '';
    if (typeof MediaRecorder.isTypeSupported === 'function') {
      mime = candidates.find((m) => MediaRecorder.isTypeSupported(m)) || '';
    }
    try {
      this.recorder = mime ? new MediaRecorder(this.stream, { mimeType: mime }) : new MediaRecorder(this.stream);
    } catch (e) {
      this.recorder = new MediaRecorder(this.stream);
    }
    this.mimeType = this.recorder.mimeType || mime || 'audio/webm';
    this.recorder.ondataavailable = (ev) => {
      if (ev.data && ev.data.size > 0) this.chunks.push(ev.data);
    };
    this.recorder.start(250);
    this._setState('recording');
    return true;
  }

  /** 停止并返回录音 Blob */
  stop() {
    return new Promise((resolve, reject) => {
      const rec = this.recorder;
      if (!rec || this.state !== 'recording') {
        this._cleanup();
        this._setState('idle');
        reject(new Error(speechErrorMessage('empty')));
        return;
      }
      const finish = () => {
        const type = this.mimeType || 'audio/webm';
        const blob = new Blob(this.chunks, { type });
        this.chunks = [];
        this.recorder = null;
        this._cleanup();
        this._setState('idle');
        if (!blob.size) reject(new Error(speechErrorMessage('empty')));
        else resolve(blob);
      };
      rec.onstop = finish;
      rec.onerror = () => {
        this.recorder = null;
        this._cleanup();
        this._setState('idle');
        reject(new Error('录音失败，请重试。'));
      };
      try { rec.stop(); } catch (e) { finish(); }
    });
  }

  cancel() {
    const rec = this.recorder;
    this.recorder = null;
    this.chunks = [];
    if (rec) {
      try { rec.onstop = null; rec.ondataavailable = null; rec.stop(); } catch (e) { /* ignore */ }
    }
    this._cleanup();
    this._setState('idle');
  }

  _cleanup() {
    if (this.meter) {
      try { this.meter.stop(); } catch (e) { /* ignore */ }
      this.meter = null;
    }
    if (this.stream) {
      try { this.stream.getTracks().forEach((t) => t.stop()); } catch (e) { /* ignore */ }
      this.stream = null;
    }
  }
}