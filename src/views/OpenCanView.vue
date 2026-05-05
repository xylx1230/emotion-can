<template>
  <div class="w-screen h-screen flex flex-col bg-gradient-to-b from-warmbg to-warmbg2 select-none relative">
    <Toast />

    <!-- 顶栏 -->
    <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 z-10">
      <button class="w-10 h-10 flex items-center justify-center text-neutral-600 active:scale-90 transition"
        @click="router.push('/')" aria-label="返回">
        <svg viewBox="0 0 24 24" class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 6l-6 6 6 6"/>
        </svg>
      </button>
      <span class="text-[16px] text-neutral-800">开罐</span>
      <button class="text-[14px] text-neutral-600 px-3 py-2 min-h-[40px] min-w-[44px] flex items-center justify-center"
        @click="showSettings = true">设置</button>
    </header>

    <!-- 中央大圆球 -->
    <section class="flex-1 flex items-center justify-center">
      <div
        ref="ballRef"
        class="w-44 h-44 rounded-full flex items-center justify-center text-white text-[22px] font-medium tracking-widest select-none touch-none"
        :class="[ballBgClass, isAnimating ? 'animate-can-spin-pulse' : '']"
        @touchstart="onTouchStart"
        @touchmove="onTouchMove"
        @touchend="onTouchEnd"
        @click="onBallClick"
        :style="ballStyle"
      >
        {{ ballText }}
      </div>
    </section>

    <!-- 底部提示文字 -->
    <section class="shrink-0 pb-10 px-6 text-center">
      <div v-if="store.openedToday" class="text-[13px] text-emerald-600 font-medium">今日已开罐 ✨</div>
      <div v-else-if="!canOpen" class="text-[12px] text-neutral-400">
        <span v-if="!timeReached">开罐时间 {{ store.settings.openTime }} · </span>
        <span v-if="!thresholdReached">记录 {{ store.messages.filter(m=>m.role==='user').length }}/{{ store.settings.threshold }}</span>
      </div>
      <div v-else class="text-[12px] text-neutral-400">长按拖拽，松手回弹</div>
    </section>

    <!-- 开罐记录 —— 右下角绝对定位 -->
    <button
      class="absolute right-6 bottom-8 text-[11px] text-neutral-500/80 px-2.5 py-1 rounded-full bg-white/50 backdrop-blur-sm shadow-sm active:scale-95 transition z-10"
      @click="router.push('/history')"
    >
      开罐记录
    </button>

    <!-- ========== 设置弹窗（父子级入口页）========== -->
    <transition name="slide-up">
      <div v-if="showSettings" class="fixed inset-0 z-50 flex flex-col bg-warmbg"
        @click.self="showSettings = false"
      >
        <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 bg-warmbg/90 backdrop-blur z-10 border-b border-neutral-100/60"
        >
          <div class="w-10 h-10"></div>
          <span class="text-[16px] text-neutral-800 font-medium">设置</span>
          <button class="w-10 h-10 flex items-center justify-center text-neutral-500 active:scale-90" @click="showSettings = false"
            aria-label="关闭"
          >
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M18 6L6 18M6 6l12 12"/>
            </svg>
          </button>
        </header>

        <main class="flex-1 overflow-y-auto no-scrollbar px-4 pt-4 pb-8">
          <div class="flex flex-col gap-3">
            <div class="bg-white/70 rounded-2xl p-4 shadow-sm active:scale-[0.98] transition"
              @click="showProfile = true"
            >
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-3">
                  <div class="w-10 h-10 rounded-full bg-amber-100 flex items-center justify-center text-amber-500 text-[16px]">
                    {{ store.profile.gender === '男' ? '♂' : store.profile.gender === '女' ? '♀' : '?' }}
                  </div>
                  <div>
                    <div class="text-[15px] text-neutral-800 font-medium">我的信息</div>
                    <div class="text-[12px] text-neutral-400 mt-0.5">
                      {{ store.profile.birthday ? `${calcAge(store.profile.birthday)}岁 · ` : '' }}
                      {{ store.profile.bio ? '已填写简介' : '未填写简介' }}
                    </div>
                  </div>
                </div>
                <svg viewBox="0 0 24 24" class="w-5 h-5 text-neutral-300" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 6l6 6-6 6"/>
                </svg>
              </div>
            </div>

            <div class="bg-white/70 rounded-2xl p-4 shadow-sm active:scale-[0.98] transition"
              @click="showSysSettings = true"
            >
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-3">
                  <div class="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center text-emerald-500">
                    <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2">
                      <circle cx="12" cy="12" r="3"/>
                      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>
                    </svg>
                  </div>
                  <div>
                    <div class="text-[15px] text-neutral-800 font-medium">系统设置</div>
                    <div class="text-[12px] text-neutral-400 mt-0.5">
                      开罐时间 {{ draftSettings.openTime }} · 阈值 {{ draftSettings.threshold }}条
                    </div>
                  </div>
                </div>
                <svg viewBox="0 0 24 24" class="w-5 h-5 text-neutral-300" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 6l6 6-6 6"/>
                </svg>
              </div>
            </div>

            <div class="bg-white/70 rounded-2xl p-4 shadow-sm active:scale-[0.98] transition"
              @click="testHealth"
            >
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-3">
                  <div class="w-10 h-10 rounded-full bg-sky-100 flex items-center justify-center text-sky-500">
                    <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                    </svg>
                  </div>
                  <div>
                    <div class="text-[15px] text-neutral-800 font-medium">测试罐罐连接</div>
                    <div class="text-[12px] text-neutral-400 mt-0.5">读取当前保存的大模型配置</div>
                  </div>
                </div>
                <svg viewBox="0 0 24 24" class="w-5 h-5 text-neutral-300" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 6l6 6-6 6"/>
                </svg>
              </div>
            </div>

            <div class="bg-white/70 rounded-2xl p-4 shadow-sm active:scale-[0.98] transition"
              @click="showLLMSettings = true"
            >
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-3">
                  <div class="w-10 h-10 rounded-full bg-violet-100 flex items-center justify-center text-violet-500">
                    <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M12 6v12"/>
                      <path stroke-linecap="round" stroke-linejoin="round" d="M6 12h12"/>
                      <path stroke-linecap="round" stroke-linejoin="round" d="M4 7.5A2.5 2.5 0 0 1 6.5 5h11A2.5 2.5 0 0 1 20 7.5v9A2.5 2.5 0 0 1 17.5 19h-11A2.5 2.5 0 0 1 4 16.5z"/>
                    </svg>
                  </div>
                  <div>
                    <div class="text-[15px] text-neutral-800 font-medium">大模型配置</div>
                    <div class="text-[12px] text-neutral-400 mt-0.5">{{ llmConfigSummary }}</div>
                  </div>
                </div>
                <svg viewBox="0 0 24 24" class="w-5 h-5 text-neutral-300" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 6l6 6-6 6"/>
                </svg>
              </div>
            </div>
          </div>
        </main>
      </div>
    </transition>

    <!-- ========== 子页面：大模型配置 ========== -->
    <transition name="slide-up">
      <div v-if="showLLMSettings" class="fixed inset-0 z-[60] flex flex-col bg-warmbg"
        @click.self="showLLMSettings = false"
      >
        <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 bg-warmbg/90 backdrop-blur z-10 border-b border-neutral-100/60"
        >
          <button class="text-[14px] text-emerald-600 font-medium px-3 py-2 min-h-[40px] min-w-[44px] flex items-center justify-center" @click="saveLLMSettings"
            :class="llmChanged ? 'opacity-100' : 'opacity-40'"
          >保存</button>
          <span class="text-[16px] text-neutral-800 font-medium">大模型配置</span>
          <button class="w-10 h-10 flex items-center justify-center text-neutral-500 active:scale-90" @click="showLLMSettings = false"
            aria-label="关闭"
          >
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M18 6L6 18M6 6l12 12"/>
            </svg>
          </button>
        </header>

        <main class="flex-1 overflow-y-auto no-scrollbar px-4 pt-4 pb-8">
          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">API Key</div>
            <div class="bg-white/70 rounded-2xl px-4 py-3 shadow-sm">
              <input
                v-model="draftLLMConfig.apiKey"
                type="password"
                placeholder="请输入 API Key"
                class="w-full bg-transparent text-[15px] text-neutral-700 placeholder:text-neutral-300 outline-none"
              />
            </div>
          </div>

          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">Base URL</div>
            <div class="bg-white/70 rounded-2xl px-4 py-3 shadow-sm">
              <input
                v-model="draftLLMConfig.baseUrl"
                type="text"
                placeholder="https://api.example.com/v1"
                class="w-full bg-transparent text-[15px] text-neutral-700 placeholder:text-neutral-300 outline-none"
              />
            </div>
          </div>

          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">API 协议</div>
            <div class="flex gap-3">
              <button
                class="flex-1 py-2.5 rounded-xl text-[14px] font-medium transition border"
                :class="draftLLMConfig.apiProtocol === 'anthropic'
                  ? 'bg-emerald-500 text-white border-emerald-500'
                  : 'bg-white/70 text-neutral-600 border-transparent'"
                @click="draftLLMConfig.apiProtocol = 'anthropic'"
              >Anthropic</button>
            </div>
          </div>

          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">模型名称</div>
            <div class="bg-white/70 rounded-2xl px-4 py-3 shadow-sm">
              <input
                v-model="draftLLMConfig.model"
                type="text"
                placeholder="kimi-k2.5"
                class="w-full bg-transparent text-[15px] text-neutral-700 placeholder:text-neutral-300 outline-none"
              />
            </div>
          </div>
        </main>
      </div>
    </transition>

    <!-- ========== 子页面：我的信息 ========== -->
    <transition name="slide-up">
      <div v-if="showProfile" class="fixed inset-0 z-[60] flex flex-col bg-warmbg"
        @click.self="showProfile = false"
      >
        <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 bg-warmbg/90 backdrop-blur z-10 border-b border-neutral-100/60"
        >
          <button class="text-[14px] text-emerald-600 font-medium px-3 py-2 min-h-[40px] min-w-[44px] flex items-center justify-center" @click="saveProfile"
            :class="profileChanged ? 'opacity-100' : 'opacity-40'"
          >保存</button>
          <span class="text-[16px] text-neutral-800 font-medium">我的信息</span>
          <button class="w-10 h-10 flex items-center justify-center text-neutral-500 active:scale-90" @click="showProfile = false"
            aria-label="关闭"
          >
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M18 6L6 18M6 6l12 12"/>
            </svg>
          </button>
        </header>

        <main class="flex-1 overflow-y-auto no-scrollbar px-4 pt-4 pb-8">
          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">生日</div>
            <div class="flex gap-2 bg-white/70 rounded-2xl p-3 shadow-sm">
              <WheelPicker :items="yearItems" :model-value="draftProfile.bYear" @update:model-value="v => draftProfile.bYear = v" />
              <WheelPicker :items="monthItems" :model-value="draftProfile.bMonth" @update:model-value="v => draftProfile.bMonth = v" />
              <WheelPicker :items="dayItems" :model-value="draftProfile.bDay" @update:model-value="v => draftProfile.bDay = v" />
            </div>
          </div>

          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">年龄</div>
            <div class="bg-white/70 rounded-2xl px-4 py-3 shadow-sm text-[15px] text-neutral-400">
              {{ profileAge > 0 ? profileAge + ' 岁' : '填写生日后自动计算' }}
            </div>
          </div>

          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">性别</div>
            <div class="flex gap-3">
              <button v-for="g in ['男', '女']" :key="g"
                class="flex-1 py-2.5 rounded-xl text-[14px] font-medium transition border"
                :class="draftProfile.gender === g
                  ? 'bg-emerald-500 text-white border-emerald-500'
                  : 'bg-white/70 text-neutral-600 border-transparent'"
                @click="draftProfile.gender = g as any"
              >{{ g }}</button>
            </div>
          </div>

          <div class="mb-5">
            <div class="text-[12px] text-neutral-500 mb-2">简介</div>
            <textarea v-model="draftProfile.bio" rows="4"
              class="w-full bg-white/70 rounded-2xl px-4 py-3 text-[14px] text-neutral-800 outline-none resize-none shadow-sm placeholder:text-neutral-300"
              placeholder="写点什么介绍一下你自己吧~"
            ></textarea>
          </div>
        </main>
      </div>
    </transition>

    <!-- ========== 子页面：系统设置 ========== -->
    <transition name="slide-up">
      <div v-if="showSysSettings" class="fixed inset-0 z-[60] flex flex-col bg-warmbg"
        @click.self="showSysSettings = false"
      >
        <header class="flex items-center justify-between px-3 min-h-[52px] pb-1 pt-[env(safe-area-inset-top)] shrink-0 bg-warmbg/90 backdrop-blur z-10 border-b border-neutral-100/60"
        >
          <button class="text-[14px] text-emerald-600 font-medium px-3 py-2 min-h-[40px] min-w-[44px] flex items-center justify-center" @click="saveSysSettings"
            :class="sysChanged ? 'opacity-100' : 'opacity-40'"
          >保存</button>
          <span class="text-[16px] text-neutral-800 font-medium">系统设置</span>
          <button class="w-10 h-10 flex items-center justify-center text-neutral-500 active:scale-90" @click="showSysSettings = false"
            aria-label="关闭"
          >
            <svg viewBox="0 0 24 24" class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M18 6L6 18M6 6l12 12"/>
            </svg>
          </button>
        </header>

        <main class="flex-1 overflow-y-auto no-scrollbar px-4 pt-4 pb-8">
          <div class="mb-6">
            <div class="text-[12px] text-neutral-500 mb-2">开罐时间</div>
            <div class="flex gap-2 bg-white/70 rounded-2xl p-3 shadow-sm">
              <WheelPicker :key="pickerRefreshKey" :items="hourItems" :model-value="draftSettings.h" @update:model-value="v => draftSettings.h = v" />
              <div class="flex items-center text-neutral-400 text-[14px] font-bold">:</div>
              <WheelPicker :key="pickerRefreshKey + 'm'" :items="minuteItems" :model-value="draftSettings.m" @update:model-value="v => draftSettings.m = v" />
            </div>
          </div>

          <div class="mb-6">
            <div class="text-[12px] text-neutral-500 mb-2">记录达标阈值</div>
            <div class="flex justify-center bg-white/70 rounded-2xl p-3 shadow-sm">
              <WheelPicker :key="pickerRefreshKey + 't'" :items="thresholdItems" :model-value="draftSettings.threshold" @update:model-value="v => draftSettings.threshold = v" />
            </div>
          </div>
        </main>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useRouter } from 'vue-router';
import { Preferences } from '@capacitor/preferences';
import { useEmotionStore } from '@/stores/emotion';
import { DEFAULT_LLM_CONFIG, LLM_CONFIG_KEY, loadLLMConfig, testLLMConnection } from '@/api';
import WheelPicker from '@/components/WheelPicker.vue';
import Toast from '@/components/Toast.vue';
import { toast } from '@/config/network';

const router = useRouter();
const store = useEmotionStore();

/* ========== 滚轮强制重载 key ========== */
const pickerRefreshKey = ref(0);

/* ========== AND 逻辑 ========== */
const timeReached = computed(() => {
  const [hh, mm] = store.settings.openTime.split(':').map(Number);
  const now = new Date();
  return now.getHours() > hh || (now.getHours() === hh && now.getMinutes() >= mm);
});
const thresholdReached = computed(() => store.messages.filter(m => m.role === 'user').length >= store.settings.threshold);
const canOpen = computed(() => !store.openedToday && timeReached.value && thresholdReached.value);

/* ========== 全向解压拖拽交互 ========== */
const ballRef = ref<HTMLElement | null>(null);
const translateX = ref(0);
const translateY = ref(0);
const isDragging = ref(false);
let startX = 0;
let startY = 0;

function onTouchStart(e: TouchEvent) {
  if (store.openedToday || isAnimating.value) return;
  isDragging.value = true;
  startX = e.touches[0].clientX;
  startY = e.touches[0].clientY;
}

function onTouchMove(e: TouchEvent) {
  if (!isDragging.value) return;
  const dx = e.touches[0].clientX - startX;
  const dy = e.touches[0].clientY - startY;

  // 极强阻尼感：移动距离缩小至 20%
  translateX.value = dx * 0.2;
  translateY.value = dy * 0.2;
}

function onTouchEnd() {
  if (!isDragging.value) return;
  isDragging.value = false;
  // 松手重置，触发 CSS Spring 回位
  translateX.value = 0;
  translateY.value = 0;
}

const ballText = computed(() => {
  if (store.openedToday) return '今日已开';
  return '开罐';
});

const ballBgClass = computed(() => {
  return canOpen.value ? 'btn-normal' : 'btn-disabled';
});

const ballStyle = computed(() => ({
  transform: `translate(${translateX.value}px, ${translateY.value}px) scale(${isDragging.value ? 0.95 : 1})`,
  transition: isDragging.value ? 'none' : 'transform 0.6s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.3s',
}));

/* ========== 开罐动效 + 跳转 ========== */


const isAnimating = ref(false);

async function onBallClick() {
  if (!canOpen.value) {
    if (!timeReached.value) toast('还没到开罐时间呢');
    else if (!thresholdReached.value) toast('再记录几条吧~');
    return;
  }
  if (store.openedToday) {
    router.push('/');
    return;
  }
  if (isAnimating.value) return;

  isAnimating.value = true;

  // 后台立刻开始请求大模型
  store.triggerOpenCan();

  // 2秒后强制跳转
  setTimeout(() => {
    router.replace('/');
    isAnimating.value = false;
  }, 2000);
}

/* ========== 设置弹窗（保持原有父子级逻辑，不修改） ========== */
const showSettings = ref(false);
const showProfile = ref(false);
const showSysSettings = ref(false);
const showLLMSettings = ref(false);

const draftLLMConfig = ref({ ...DEFAULT_LLM_CONFIG });
const llmChanged = ref(false);
const testingLLM = ref(false);
watch(draftLLMConfig, () => { llmChanged.value = true; }, { deep: true });

const draftProfile = ref({
  bYear: '2000',
  bMonth: '01',
  bDay: '01',
  gender: '' as '' | '男' | '女',
  bio: '',
});
const profileChanged = ref(false);
watch(draftProfile, () => { profileChanged.value = true; }, { deep: true });

function calcAge(birth: string): number {
  if (!birth) return 0;
  const [y, m, d] = birth.split('-').map(Number);
  const now = new Date();
  let age = now.getFullYear() - y;
  if (now.getMonth() + 1 < m || (now.getMonth() + 1 === m && now.getDate() < d)) age -= 1;
  return Math.max(0, age);
}
const profileAge = computed(() => calcAge(`${draftProfile.value.bYear}-${draftProfile.value.bMonth}-${draftProfile.value.bDay}`));

const draftSettings = ref({
  h: '20',
  m: '00',
  threshold: '8',
  openTime: '20:00',
});
const sysChanged = ref(false);
watch(draftSettings, () => {
  sysChanged.value = true;
  draftSettings.value.openTime = `${draftSettings.value.h}:${draftSettings.value.m}`;
}, { deep: true });

/** 从 store 同步数据到 draft —— 修复回显 */
async function syncLLMConfigDraft() {
  draftLLMConfig.value = await loadLLMConfig();
  llmChanged.value = false;
}

function syncDraftFromStore() {
  const [by, bm, bd] = (store.profile.birthday || '--').split('-');
  draftProfile.value = {
    bYear: by || '2000',
    bMonth: bm || '01',
    bDay: bd || '01',
    gender: store.profile.gender || '',
    bio: store.profile.bio || '',
  };
  const [sh, sm] = store.settings.openTime.split(':');
  draftSettings.value = {
    h: sh || '20',
    m: sm || '00',
    threshold: String(store.settings.threshold),
    openTime: store.settings.openTime,
  };
  profileChanged.value = false;
  sysChanged.value = false;
}

// 打开设置弹窗时同步数据 + 强制滚轮重载
watch(showSettings, (v) => { if (v) { syncDraftFromStore(); pickerRefreshKey.value++; } });
watch(showProfile, (v) => { if (v) { syncDraftFromStore(); pickerRefreshKey.value++; } });
watch(showSysSettings, (v) => { if (v) { syncDraftFromStore(); pickerRefreshKey.value++; } });
watch(showLLMSettings, (v) => { if (v) syncLLMConfigDraft(); });

const hasChanges = computed(() => profileChanged.value || sysChanged.value || llmChanged.value);
const llmConfigSummary = computed(() => `${draftLLMConfig.value.apiProtocol} · ${draftLLMConfig.value.model}`);

/* ========== 测试罐罐连接 ========== */
async function testHealth() {
  if (testingLLM.value) return;
  testingLLM.value = true;
  try {
    const llmConfig = await loadLLMConfig();
    draftLLMConfig.value = { ...llmConfig };
    console.log('[testHealth] 测试配置:', llmConfig.apiProtocol, llmConfig.model, llmConfig.baseUrl);
    await testLLMConnection(llmConfig);
    toast('罐罐连上啦');
  } catch (e: any) {
    toast(e?.message?.includes('400') ? '协议暂不支持' : '连接失败，请检查配置');
  } finally {
    testingLLM.value = false;
  }
}

function saveProfile() {
  store.saveProfile({
    birthday: `${draftProfile.value.bYear}-${draftProfile.value.bMonth}-${draftProfile.value.bDay}`,
    gender: draftProfile.value.gender,
    bio: draftProfile.value.bio,
  });
  profileChanged.value = false;
  toast('已保存');
  showProfile.value = false;
}
function saveSysSettings() {
  store.saveSettings({
    openTime: draftSettings.value.openTime,
    threshold: Number(draftSettings.value.threshold),
  });
  sysChanged.value = false;
  toast('已保存');
  showSysSettings.value = false;
}
async function saveLLMSettings() {
  await Preferences.set({
    key: LLM_CONFIG_KEY,
    value: JSON.stringify(draftLLMConfig.value),
  });
  llmChanged.value = false;
  toast('已保存');
  showLLMSettings.value = false;
}
function saveAllSettings() {
  if (profileChanged.value) saveProfile();
  if (sysChanged.value) saveSysSettings();
}

const yearItems = Array.from({ length: 80 }, (_, i) => String(2026 - i));
const monthItems = Array.from({ length: 12 }, (_, i) => String(i + 1).padStart(2, '0'));
const dayItems = Array.from({ length: 31 }, (_, i) => String(i + 1).padStart(2, '0'));
const hourItems = Array.from({ length: 24 }, (_, i) => String(i).padStart(2, '0'));
const minuteItems = Array.from({ length: 60 }, (_, i) => String(i).padStart(2, '0'));
const thresholdItems = ['3', '4', '5', '6', '7', '8', '9', '10'];
</script>

<style scoped>
/* 治愈系光影按钮 */
.btn-normal {
  background: linear-gradient(135deg, #ffd6a5 0%, #ffb482 100%);
  box-shadow:
    inset 0px 4px 8px rgba(255, 255, 255, 0.6),
    inset 0px -4px 8px rgba(230, 140, 80, 0.2),
    0px 12px 24px rgba(255, 180, 130, 0.4),
    0px 4px 8px rgba(0, 0, 0, 0.05);
  backdrop-filter: blur(10px);
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}
.btn-random {
  background: linear-gradient(135deg, #ffc3a0 0%, #ffafbd 100%);
  box-shadow:
    inset 0px 4px 8px rgba(255, 255, 255, 0.6),
    inset 0px -4px 8px rgba(230, 120, 140, 0.2),
    0px 12px 24px rgba(255, 175, 189, 0.4),
    0px 4px 8px rgba(0, 0, 0, 0.05);
  backdrop-filter: blur(10px);
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}
.btn-disabled {
  background: linear-gradient(135deg, #e5e5e5 0%, #d4d4d4 100%);
  box-shadow:
    inset 0px 2px 4px rgba(255, 255, 255, 0.4),
    0px 4px 8px rgba(0, 0, 0, 0.04);
  color: #a3a3a3;
  text-shadow: none;
}

/* 生命力呼吸动画 */
@keyframes gentle-breathe {
  0%, 100% {
    transform: scale(1);
    box-shadow:
      inset 0px 4px 8px rgba(255, 255, 255, 0.6),
      inset 0px -4px 8px rgba(230, 140, 80, 0.2),
      0px 12px 24px rgba(255, 180, 130, 0.4),
      0px 4px 8px rgba(0, 0, 0, 0.05);
  }
  50% {
    transform: scale(1.02);
    box-shadow:
      inset 0px 4px 8px rgba(255, 255, 255, 0.7),
      inset 0px -4px 8px rgba(230, 140, 80, 0.25),
      0px 16px 32px rgba(255, 180, 130, 0.55),
      0px 4px 8px rgba(0, 0, 0, 0.05);
  }
}
.btn-normal:not(.animate-can-spin-pulse):not(:active) {
  animation: gentle-breathe 4s ease-in-out infinite;
}
.btn-random:not(.animate-can-spin-pulse):not(:active) {
  animation: gentle-breathe 4s ease-in-out infinite;
}

/* 按下物理反馈 */
.btn-normal:active,
.btn-random:active {
  transform: scale(0.95) !important;
  box-shadow: inset 0px 6px 12px rgba(0, 0, 0, 0.1) !important;
  transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1) !important;
  animation: none !important;
}

/* 3秒开罐动画：旋转 + 呼吸放大 */
@keyframes can-spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
@keyframes can-pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.08); }
}
.animate-can-spin-pulse {
  animation: can-spin 1.5s linear infinite, can-pulse 1s ease-in-out infinite;
}

.slide-up-enter-active, .slide-up-leave-active {
  transition: transform 0.3s cubic-bezier(.2,.8,.2,1), opacity 0.25s ease;
}
.slide-up-enter-from, .slide-up-leave-to {
  transform: translateY(100%);
  opacity: 0;
}
</style>
