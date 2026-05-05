<template>
  <div class="camera-overlay">
    <!-- 视频流预览 -->
    <video
      ref="videoRef"
      class="camera-video"
      autoplay
      playsinline
      muted
    ></video>

    <!-- 顶部控制：关闭按钮 -->
    <div class="camera-top">
      <button class="camera-close" @click="onClose" aria-label="关闭">
        <svg viewBox="0 0 24 24" class="w-6 h-6" fill="none" stroke="white" stroke-width="2.5">
          <path stroke-linecap="round" stroke-linejoin="round" d="M18 6L6 18M6 6l12 12" />
        </svg>
      </button>
    </div>

    <!-- 拍照状态：快门按钮 -->
    <div v-if="!photoUrl" class="camera-bottom">
      <button class="camera-shutter" @click="takePhoto" aria-label="拍照"></button>
    </div>

    <!-- 确认状态：取消 / 发送 -->
    <div v-else class="camera-confirm">
      <img :src="photoUrl" class="camera-photo" alt="preview" />
      <div class="camera-actions">
        <button class="btn-cancel" @click="retake">取消</button>
        <button class="btn-send" @click="onSend">发送</button>
      </div>
    </div>

    <!-- 隐式 canvas 用于截帧 -->
    <canvas ref="canvasRef" class="hidden"></canvas>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue';
import { toast } from '@/config/network';

const emit = defineEmits<{ (e: 'close'): void; (e: 'send', file: File): void }>();

const videoRef = ref<HTMLVideoElement>();
const canvasRef = ref<HTMLCanvasElement>();
const photoUrl = ref('');
let stream: MediaStream | null = null;

async function startCamera() {
  try {
    console.log('[Camera] 开始请求摄像头，约束:', JSON.stringify({
      video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false,
    }));
    stream = await navigator.mediaDevices.getUserMedia({
      video: {
        facingMode: { ideal: 'environment' },
        width: { ideal: 1280 },
        height: { ideal: 720 },
      },
      audio: false,
    });
    console.log('[Camera] 获取流成功，轨道数:', stream.getTracks().length);
    stream.getTracks().forEach(t => {
      console.log(`[Camera] 轨道: kind=${t.kind}, label=${t.label}, enabled=${t.enabled}, readyState=${t.readyState}`);
    });
    if (videoRef.value) {
      videoRef.value.srcObject = stream;
      console.log('[Camera] 已绑定 video.srcObject');
    }
  } catch (err: any) {
    const name = err?.name || 'UnknownError';
    const message = err?.message || '无详细信息';
    console.error(`[Camera] 启动失败: name=${name}, message=${message}`, err);

    if (name === 'NotAllowedError') {
      toast('相机权限被拒绝，请在系统设置中开启相机权限');
    } else if (name === 'NotFoundError') {
      toast('未找到摄像头设备');
    } else if (name === 'NotReadableError' || name === 'TrackStartError') {
      toast('摄像头被其他应用占用，请关闭其他相机应用后重试');
    } else if (name === 'OverconstrainedError') {
      toast('摄像头不支持请求的分辨率，请尝试降低画质');
    } else {
      toast(`无法启动相机: ${name}`);
    }
    emit('close');
  }
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach(t => t.stop());
    stream = null;
  }
  if (videoRef.value) {
    videoRef.value.srcObject = null;
  }
}

function takePhoto() {
  const video = videoRef.value;
  const canvas = canvasRef.value;
  if (!video || !canvas || video.readyState < 2) return;

  const w = video.videoWidth || 1280;
  const h = video.videoHeight || 720;
  canvas.width = w;
  canvas.height = h;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  ctx.drawImage(video, 0, 0, w, h);

  // 导出 base64 预览
  photoUrl.value = canvas.toDataURL('image/jpeg', 0.92);
}

function retake() {
  photoUrl.value = '';
}

function onClose() {
  stopCamera();
  emit('close');
}

function onSend() {
  if (!photoUrl.value) return;
  // base64 → Blob → File
  const byteString = atob(photoUrl.value.split(',')[1]);
  const mime = photoUrl.value.split(',')[0].match(/:(.*?);/)?.[1] || 'image/jpeg';
  const ab = new ArrayBuffer(byteString.length);
  const ia = new Uint8Array(ab);
  for (let i = 0; i < byteString.length; i++) {
    ia[i] = byteString.charCodeAt(i);
  }
  const blob = new Blob([ab], { type: mime });
  const file = new File([blob], `camera_${Date.now()}.jpg`, { type: mime });

  stopCamera();
  emit('send', file);
}

onMounted(() => {
  void startCamera();
});

onUnmounted(() => {
  stopCamera();
});
</script>

<style scoped>
.camera-overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  background: black;
  display: flex;
  flex-direction: column;
}

.camera-video {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.camera-top {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  display: flex;
  justify-content: flex-start;
  padding: calc(env(safe-area-inset-top) + 12px) 16px 12px;
  z-index: 10;
}

.camera-close {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0,0,0,0.35);
  border-radius: 50%;
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
}

.camera-bottom {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  display: flex;
  justify-content: center;
  align-items: center;
  padding-bottom: calc(env(safe-area-inset-bottom) + 32px);
  padding-top: 20px;
  z-index: 10;
}

.camera-shutter {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: white;
  border: 4px solid rgba(255,255,255,0.4);
  box-shadow: 0 0 0 2px white;
  transition: transform 0.1s ease;
}
.camera-shutter:active {
  transform: scale(0.92);
}

.camera-confirm {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  z-index: 20;
}

.camera-photo {
  flex: 1;
  width: 100%;
  object-fit: contain;
  background: black;
}

.camera-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px calc(env(safe-area-inset-bottom) + 16px);
  background: black;
  gap: 16px;
}

.btn-cancel {
  flex: 1;
  height: 48px;
  border-radius: 12px;
  background: #333;
  color: #ccc;
  font-size: 16px;
  font-weight: 500;
  display: flex;
  align-items: center;
  justify-content: center;
}
.btn-cancel:active {
  background: #444;
}

.btn-send {
  flex: 1;
  height: 48px;
  border-radius: 12px;
  background: #10b981;
  color: white;
  font-size: 16px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}
.btn-send:active {
  background: #059669;
}

.hidden {
  display: none;
}
</style>
