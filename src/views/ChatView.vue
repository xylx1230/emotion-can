<template>
  <div class="w-screen h-screen flex flex-col overflow-hidden bg-[#FAFAF9]">
    <Toast />

    <!-- 顶栏 -->
    <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 bg-warmbg/80 backdrop-blur z-20">
      <!-- 结束聊天按钮（仅在聊天模式显示） -->
      <button v-if="store.chatMode"
        class="text-[13px] text-emerald-600 font-medium px-3 py-2 min-h-[40px] min-w-[48px] active:scale-95 transition disabled:opacity-45 disabled:cursor-not-allowed disabled:active:scale-100"
        :disabled="store.typing || isEndingChat"
        @click="onEndChat">结束聊天</button>
      <div v-else class="w-8"></div>

      <button
        class="w-7 h-7 rounded-full border border-white/60 bg-[linear-gradient(135deg,#fff_0%,#e0e0e0_50%,#999_100%)] shadow-[0_4px_10px_rgba(0,0,0,0.05)] active:scale-95 transition"
        @click="router.push('/coin')"
        aria-label="抛硬币"
      ></button>
      <button class="w-10 h-10 flex items-center justify-center text-neutral-600 active:scale-90 transition"
        @click="router.push('/open')" aria-label="开罐">
        <svg viewBox="0 0 24 24" class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 6l6 6-6 6"/>
        </svg>
      </button>
    </header>

    <!-- 聊天区 -->
    <main ref="scrollRef"
      class="flex-1 overflow-y-auto no-scrollbar px-3 pb-3 relative scroll-smooth transition-all duration-1000 ease-in-out"
      :class="isExiting
        ? 'opacity-0 scale-95 blur-sm'
        : 'opacity-100 scale-100 blur-0'"
      :style="{ paddingBottom: (12 + kb) + 'px' }"
    >
      <transition name="fade-logo">
        <div v-if="showLogo" class="absolute inset-0 flex items-center justify-center pointer-events-none">
          <div class="text-[42px] font-art text-neutral-700/70 tracking-widest select-none">情绪罐头</div>
        </div>
      </transition>

      <div class="flex flex-col gap-3 py-3">
        <transition-group name="bubble">
          <div v-for="m in store.messages" :key="m.id"
            class="flex flex-col" :class="m.role === 'user' ? 'items-end' : 'items-start'"
          >
            
            <!-- 开罐总结卡片（特殊样式，置顶） -->
            <div v-if="m.role === 'can' && m.isNightSummary && m.content"
              class="w-full max-w-[92%] self-start px-4 py-3 rounded-2xl bg-gradient-to-br from-amber-50 to-orange-50 border border-amber-100 shadow-sm text-[14px] leading-relaxed text-neutral-800"
            >
              <div class="flex items-center gap-1.5 mb-1.5">
                <span class="text-[11px] font-medium text-amber-600 bg-amber-100 px-2 py-0.5 rounded-full">罐罐的开罐总结</span>
              </div>
              <span :class="{ 'typewriter-cursor': isStreaming && m.id === lastAiId }">{{ m.content }}</span>
            </div>

            <!-- 普通文字气泡 -->
            <div v-else-if="m.type === 'text'"
              class="max-w-[78%] px-3 py-2 rounded-2xl text-[15px] leading-snug break-words whitespace-pre-wrap shadow-sm"
              :class="m.role === 'user'
                ? 'bg-bubble text-neutral-900 rounded-tr-[6px]'
                : 'bg-white text-neutral-800 rounded-tl-[6px]'"
            >
              <!-- 状态消息：淡字提示 -->
              <span v-if="m.id.startsWith('status-')" class="text-neutral-400 italic">
                罐罐正在写<span class="typing-dots">...</span>
              </span>
              <span v-else :class="{ 'typewriter-cursor': isStreaming && m.role === 'can' && m.id === lastAiId }">
                {{ m.content }}
              </span>
            </div>
            <!-- 图片气泡 -->
            <img v-else :src="m.content" class="max-w-[64%] max-h-[260px] rounded-2xl object-cover shadow-sm" alt="img" />
            <!-- 消息状态：发送中 / 成功 / 失败 -->
            <div v-if="m.role === 'user'" class="mt-1 flex items-center gap-1 text-[11px]">
              <span v-if="m.status === 'sending'" class="text-neutral-400">封存中…</span>
              <span v-else-if="m.status === 'error'" class="text-red-500 font-medium">❌ 连接失败</span>
              <template v-else-if="m.status === 'success' || m.sealed">
                <span v-if="!store.chatMode" class="text-inkgray">已封存</span>
                <svg viewBox="0 0 24 24" class="w-3 h-3 text-inkgray" fill="none" stroke="currentColor" stroke-width="3">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M5 12l4 4L19 7"/>
                </svg>
                <span class="ml-1 text-inkgray">{{ fmtTime(m.time) }}</span>
              </template>
            </div>
          </div>
        </transition-group>
      </div>
    </main>

    <!-- 退场浮现：情绪罐头 -->
    <div v-if="isExiting" class="absolute inset-0 flex items-center justify-center z-50 pointer-events-none"
    >
      <span class="text-2xl font-serif tracking-[0.3em] text-neutral-400 opacity-0 transition-opacity duration-1000 delay-500"
            :class="isExiting ? 'opacity-100' : 'opacity-0'">
        情绪罐头
      </span>
    </div>

    <!-- 自定义相机 -->
    <CustomCamera v-if="showCamera" @close="showCamera = false" @send="onCameraSend" />

    <!-- 底部输入区 -->
    <footer
      class="shrink-0 bg-warmbg/95 backdrop-blur border-t border-black/5 pb-[env(safe-area-inset-bottom)]"
      :style="{ transform: `translateY(-${kb}px)`, transition: 'transform .22s cubic-bezier(.2,.8,.2,1)' }"
    >
      <div class="flex items-center gap-2 px-3 py-2">
        <!-- 相册图标 -->
        <button class="flex-shrink-0 w-9 h-9 flex items-center justify-center rounded-full bg-white shadow-sm active:scale-90 text-neutral-700 transition-all"
          @click="pickAlbum" aria-label="相册"
        >
          <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
            <circle cx="8.5" cy="8.5" r="1.5"/>
            <polyline points="21 15 16 10 5 21"/>
          </svg>
        </button>
        <input ref="albumRef" type="file" accept="image/*" multiple class="hidden" @change="onFile" />

        <div class="flex-1 relative">
          <textarea ref="inputRef" v-model="draft" rows="1"
            class="w-full resize-none max-h-[120px] min-h-[36px] px-3 py-2 rounded-2xl bg-white shadow-sm text-[15px] leading-snug outline-none transition-colors"
            :class="{ 'cursor-not-allowed text-gray-400 bg-gray-50': store.typing }"
            :placeholder="store.typing ? '等罐罐写完~' : '写点什么…'"
            :disabled="store.typing"
            @focus="onFocus" @input="autoGrow" />
        </div>

        <!-- 空态时显示相机按钮 -->
        <button v-if="!draft.trim()"
          @click="openCamera"
          class="flex-shrink-0 w-9 h-9 flex items-center justify-center rounded-full bg-white shadow-sm active:scale-90 text-neutral-700 transition-all"
          :disabled="store.typing"
          :class="{ 'opacity-50 cursor-not-allowed': store.typing }"
          aria-label="相机"
        >
          <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/>
            <circle cx="12" cy="13" r="4"/>
          </svg>
        </button>

        <!-- 有文字时显示发送按钮 -->
        <button v-else
          @click="store.typing ? toast('等罐罐写完~') : send()"
          class="flex-shrink-0 w-9 h-9 flex items-center justify-center rounded-full shadow-sm transition-all duration-300"
          :class="store.typing
            ? 'bg-gray-200 text-gray-400 cursor-not-allowed scale-100'
            : 'bg-emerald-500 text-white active:scale-90'"
          :disabled="store.typing"
          aria-label="发送"
        >
          <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M5 12h14M12 5l7 7-7 7"/>
          </svg>
        </button>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, onMounted, onUnmounted, watch } from 'vue';
import { useRouter } from 'vue-router';
import { useEmotionStore } from '@/stores/emotion';
import { onKeyboardChange } from '@/utils/keyboard';
import { compressImage } from '@/utils/image';
import { postChatText, postChatImage, extractMemory, clearToday, loadLLMConfig, apiSSE } from '@/api';
import { toast } from '@/config/network';
import Toast from '@/components/Toast.vue';
import CustomCamera from '@/components/CustomCamera.vue';


const router = useRouter();
const store = useEmotionStore();

const draft = ref('');
const scrollRef = ref<HTMLElement>();
const inputRef = ref<HTMLTextAreaElement>();
const albumRef = ref<HTMLInputElement>();
const kb = ref(0);
const showCamera = ref(false);
const isEndingChat = ref(false);
const isStreaming = computed(() => store.typing);

const off = onKeyboardChange(h => { kb.value = h; throttledScroll(); });
onUnmounted(() => off());

onMounted(() => {
  if (!store.chatMode) {
    store.loadHistory();
  }
  throttledScroll();
});

// ✨ 深度监听 messages 变动，自动持久化到本地
watch(() => store.messages, async (newVal) => {
  await store.saveHistory();
}, { deep: true });

const hasFirstUser = computed(() => store.messages.some(m => m.role === 'user'));
const showLogo = computed(() => !hasFirstUser.value);

const lastAiId = computed(() => {
  for (let i = store.messages.length - 1; i >= 0; i--) {
    if (store.messages[i].role === 'can') return store.messages[i].id;
  }
  return '';
});

function fmtTime(ts: number): string {
  const d = new Date(ts);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

// ===== 节流滚动（防抖跳动） =====
let scrollRaf = 0;
function throttledScroll() {
  if (scrollRaf) return;
  scrollRaf = requestAnimationFrame(() => {
    scrollRaf = 0;
    if (scrollRef.value) {
      scrollRef.value.scrollTop = scrollRef.value.scrollHeight;
    }
  });
}

function autoGrow() {
  const el = inputRef.value; if (!el) return;
  el.style.height = 'auto';
  el.style.height = Math.min(120, el.scrollHeight) + 'px';
}

function onFocus() {
  store.clearAIIfNextDay();
  throttledScroll();
}

// ===== 发送消息 =====
async function send() {
  if (store.typing) {
    toast('等罐罐写完~');
    return;
  }
  const t = draft.value.trim();
  if (!t) return;
  draft.value = '';
  nextTick(autoGrow);

  // 聊天模式下：流式对话
  if (store.chatMode) {
    store.addChatUser(t);
    // ✨ 拿到刚塞进去的用户消息引用，设置发送中状态
    const currentUserMsg = store.messages[store.messages.length - 1];
    currentUserMsg.status = 'sending';
    throttledScroll();
    store.startChatStream();
    // 【修复覆盖 Bug】先创建新的 AI 消息对象
    store.startChatAIMessage();
    try {
      // 【截断保护】只取最后 1500 字符的历史记录
      const rawLogs = store.messages
        .filter(m => m.role === 'user')
        .map(m => m.type === 'text' ? m.content : `[图片]`);
      let logsText = rawLogs.join('\n');
      if (logsText.length > 1500) {
        logsText = logsText.slice(-1500);
        console.log('[send] 历史记录已截断至最后 1500 字符');
      }
      const logs = logsText.split('\n').filter(Boolean);
      const llmConfig = await loadLLMConfig();
      console.log('[send] 发送给模型的消息数:', logs.length, '总字符:', logsText.length);
      console.log('[send] 当前模型配置:', llmConfig.apiProtocol, llmConfig.model, llmConfig.baseUrl);
      await apiSSE('/api/chat-stream', { user_msg: t, logs, llm_config: llmConfig }, {
        onMessage(ch: string) { store.appendChatChar(ch); throttledScroll(); },
        onError(e: Error) {
          console.error(e);
          store.removeStatusMessage();
          toast('罐罐走神了，再试一次吧');
          currentUserMsg.status = 'error'; // ✨ 流式报错
        },
        onDone() {
          store.finishChatStream();
          currentUserMsg.status = 'success'; // ✨ 流式完成
        },
      });
    } catch (e) {
      console.error('聊天流异常', e);
      store.removeStatusMessage();
      toast('无法连接罐罐，请检查网络');
      currentUserMsg.status = 'error';
    } finally {
      // ✨ 防死锁：无论成败，强制复位 typing 状态
      store.finishChatStream();
    }
    return;
  }

  // 普通模式：仅保存消息，不再驱动电量系统
  store.addUserText(t);
  const currentUserMsg = store.messages[store.messages.length - 1];
  currentUserMsg.status = 'sending';
  throttledScroll();
  try {
    await postChatText(t);
    currentUserMsg.status = 'success';
    console.log('[send] 普通模式发送成功，消息:', t.slice(0, 20));
  } catch (e) {
    console.error('[send] 发送失败', e);
    currentUserMsg.status = 'error'; // ✨ 保存失败
    toast('无法连接情绪罐头，请检查网络');
  } finally {
    // ✨ 无论成败，保证滚动和输入框状态正常
    throttledScroll();
    nextTick(autoGrow);
  }
}

function pickAlbum() { albumRef.value?.click(); }

async function onFile(e: Event) {
  const input = e.target as HTMLInputElement;
  const files = input.files;
  if (!files || files.length === 0) return;

  for (let i = 0; i < files.length; i++) {
    const f = files[i];
    try {
      const { dataUrl, blob } = await compressImage(f);
      store.addUserImage(dataUrl);
      throttledScroll();
      postChatImage(blob, f.name).catch(err => {
        console.error(err);
        toast(`图片 ${f.name} 发送失败`);
      });
    } catch (err) {
      console.error(err);
    }
  }
  input.value = '';
}

function openCamera() {
  showCamera.value = true;
}

async function onCameraSend(file: File) {
  showCamera.value = false;
  try {
    const { dataUrl, blob } = await compressImage(file as any);
    store.addUserImage(dataUrl);
    throttledScroll();
    await postChatImage(blob, file.name);
  } catch (err) {
    console.error(err);
    toast('图片发送失败');
  }
}



// ===== 结束聊天 =====
const isExiting = ref(false);

async function onEndChat() {
  if (isExiting.value || isEndingChat.value || store.typing) return;

  isEndingChat.value = true;
  store.typing = true;

  // 1. 收集日志快照
  const rawLogs = store.messages
    .filter(m => m.role === 'user')
    .map(m => m.type === 'text' ? m.content : `[图片]`);
  let logsText = rawLogs.join('\n');
  if (logsText.length > 1500) {
    logsText = logsText.slice(-1500);
  }
  const logs = logsText.split('\n').filter(Boolean);

  // 2. 先锁输入栏，等记忆提取结束后再进入退场动效
  try {
    const llmConfig = await loadLLMConfig();
    await extractMemory(logs, llmConfig, true).catch(() => {});
    await clearToday(logs, llmConfig, true).catch(() => {});
  } catch {
    await extractMemory(logs, undefined, true).catch(() => {});
    await clearToday(logs, undefined, true).catch(() => {});
  }

  // 3. 记忆提取结束后，开始 2 秒治愈退场
  isExiting.value = true;
  setTimeout(async () => {
    await store.endChat();
    isExiting.value = false;
    isEndingChat.value = false;
    router.replace('/');
  }, 2000);
}

watch(() => store.messages.length, throttledScroll);
watch(() => store.messages.map(m => m.content).join(''), throttledScroll);
nextTick(throttledScroll);
</script>

<style scoped>
.fade-logo-enter-active, .fade-logo-leave-active { transition: opacity .7s ease, transform .7s ease; }
.fade-logo-leave-to { opacity: 0; transform: translateY(-14px); }
.bubble-enter-active { transition: all .25s cubic-bezier(.2,.8,.3,1.2); }
.bubble-enter-from { opacity: 0; transform: translateY(8px) scale(.96); }

/* 打字动画 ... */
.typing-dots {
  display: inline-block;
  animation: blink 1.4s infinite both;
}
@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

/* 打字机光标 */
.typewriter-cursor::after {
  content: '|';
  animation: cursor-blink 0.8s infinite;
  color: #10b981;
}
@keyframes cursor-blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}
</style>
